"""cogandcode.audio.dsp: shared DSP primitives (numpy/scipy only, seeded, no samples, no AI).

Every generator returns a mono float array at SR; placement,
panning and summing happen in Bus. Claude Code only (docs/standards/asset-policy.md).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

SR = 48_000


def rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def tt(dur: float) -> np.ndarray:
    return np.arange(int(round(dur * SR))) / SR


def db(x: float) -> float:
    return 10 ** (x / 20)


# ---------------------------------------------------------------- filters
def lp(x, hz, order=2):
    return sosfilt(butter(order, min(hz, SR * 0.45), "low", fs=SR, output="sos"), x)


def hp(x, hz, order=2):
    return sosfilt(butter(order, hz, "high", fs=SR, output="sos"), x)


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [max(lo, 10), min(hi, SR * 0.45)], "band", fs=SR, output="sos"), x)


def lp_sweep(x, cutoff_curve, bands=(12000, 6000, 3000, 1500, 800, 400, 200)):
    """Time-varying low-pass by crossfading fixed low-passed copies. cutoff_curve: Hz per sample."""
    bands = np.array(bands, dtype=float)
    copies = [x if b >= 12000 else lp(x, b, 2) for b in bands]
    lc = np.log(np.clip(cutoff_curve, bands.min(), bands.max()))
    lb = np.log(bands)
    out = np.zeros_like(x)
    for i in range(len(bands) - 1):
        hi_, lo_ = lb[i], lb[i + 1]
        m = (lc <= hi_) & (lc >= lo_)
        w = (hi_ - lc[m]) / (hi_ - lo_)
        out[m] = copies[i][m] * (1 - w) + copies[i + 1][m] * w
    out[lc >= lb[0]] = copies[0][lc >= lb[0]]
    return out


# ---------------------------------------------------------------- envelopes and helpers
def env_exp(n, tau):
    return np.exp(-np.arange(n) / (max(tau, 1e-4) * SR))


def env_adsr(dur, a, d, s, r):
    n = int(round(dur * SR))                       # same rounding as tt()
    na, nd, nr = int(a * SR), int(d * SR), int(r * SR)
    ns = max(n - na - nd - nr, 0)
    e = np.concatenate([
        np.linspace(0, 1, na, endpoint=False) if na else [],
        np.linspace(1, s, nd, endpoint=False) if nd else [],
        np.full(ns, s),
        np.linspace(s, 0, nr) if nr else [],
    ])[:n]
    return np.pad(e, (0, n - len(e)))


def fade(x, fin=0.005, fout=0.005):
    x = np.array(x, dtype=float)
    a, b = min(int(fin * SR), len(x)), min(int(fout * SR), len(x))
    if a:
        x[:a] *= np.linspace(0, 1, a)
    if b:
        x[-b:] *= np.linspace(1, 0, b)
    return x


def norm(x, peak=1.0):
    m = float(np.max(np.abs(x))) if len(x) else 0.0
    return x / (m or 1.0) * peak


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def glide_phase(f):
    """Phase for a per-sample frequency curve."""
    return 2 * np.pi * np.cumsum(f) / SR


# ---------------------------------------------------------------- tonal sources
def saw_detuned(freq, dur, voices=3, spread=0.006, seed=0):
    r = rng(seed)
    t = tt(dur)
    out = np.zeros_like(t)
    for v in range(voices):
        f = freq * (1 + spread * (v - (voices - 1) / 2))
        out += 2 * ((t * f + r.random()) % 1.0) - 1
    return out / voices


def ks_pluck(freq, dur, decay=0.996, bright=0.5, seed=0):
    """Karplus-Strong as a linear IIR filter."""
    n = int(round(dur * SR))
    N = max(int(SR / freq), 2)
    r = rng(seed)
    exc = np.zeros(n)
    exc[:N] = lp(r.uniform(-1, 1, N), 1500 + 6000 * bright, 1)
    a = np.zeros(N + 2)
    a[0] = 1.0
    a[N] = -decay * 0.5
    a[N + 1] = -decay * 0.5
    return fade(lfilter([1.0], a, exc) * env_exp(n, dur * 0.45), 0.001, 0.02)


def fm_bell(freq, dur, ratio=3.5, index=2.0, tau=0.6, seed=0):
    """Two-operator FM bell/metal tone."""
    t = tt(dur)
    r = rng(seed)
    ie = index * env_exp(len(t), tau * 0.5)
    mod = np.sin(2 * np.pi * freq * ratio * t + r.random() * 6.28) * ie
    return np.sin(2 * np.pi * freq * t + mod) * env_exp(len(t), tau)


def sub_pulse(freq, dur=0.5):
    return np.sin(2 * np.pi * freq * tt(dur)) * env_adsr(dur, 0.01, 0.15, 0.4, 0.25)


# ---------------------------------------------------------------- space
_IR_CACHE: dict = {}


def reverb(x, decay=1.6, mix=0.25, predelay=0.012, bright=6000, seed=7):
    """Procedural convolution reverb: an exponentially decaying, low-passed noise impulse response
    (generated in code, no recorded IR). Works on mono or (n, 2) stereo."""
    key = (decay, predelay, bright, seed)
    if key not in _IR_CACHE:
        r = rng(seed)
        n = int(decay * SR)
        irs = []
        for ch in range(2):
            nz = r.standard_normal(n) * env_exp(n, decay / 6.9)
            nz = lp(nz, bright, 1)
            nz = np.concatenate([np.zeros(int(predelay * SR)), nz])
            irs.append(nz / np.sqrt(np.sum(nz ** 2)))
        _IR_CACHE[key] = irs
    irs = _IR_CACHE[key]
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
    wet = np.stack([fftconvolve(x[:, c], irs[c])[: len(x)] for c in range(2)], axis=1)
    return x * (1 - mix) + wet * mix * 1.4


# ---------------------------------------------------------------- bus and files
class Bus:
    """Stereo accumulation buffer."""

    def __init__(self, dur):
        self.n = int(round(dur * SR))
        self.x = np.zeros((self.n, 2))

    def add(self, sig, at, gain_db=0.0, pan=0.0):
        sig = np.asarray(sig, dtype=float) * db(gain_db)
        i = int(round(at * SR))
        if i >= self.n or i < -len(sig):
            return
        if sig.ndim == 2:
            j = min(self.n, i + len(sig))
            self.x[max(i, 0):j] += sig[max(-i, 0): j - i]
            return
        j = min(self.n, i + len(sig))
        s = sig[max(-i, 0): j - i]
        lg, rg = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        self.x[max(i, 0):j, 0] += s * lg * np.sqrt(2)
        self.x[max(i, 0):j, 1] += s * rg * np.sqrt(2)


def write_wav(path, x, peak_dbfs: float | None = None, bits=24):
    """Write mono or stereo float audio. peak_dbfs normalises the peak first (None keeps the level)."""
    x = np.asarray(x, dtype=float)
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
    if peak_dbfs is not None:
        x = norm(x, db(peak_dbfs))
    x = np.clip(x, -1.0, 1.0)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    if bits == 16:
        wavfile.write(str(path), SR, (x * 32767).astype(np.int16))
    else:  # 24-bit packed as int32 (scipy writes 32-bit PCM; ffmpeg reads it fine)
        wavfile.write(str(path), SR, (x * 2147483647).astype(np.int32))


def read_wav(path) -> np.ndarray:
    sr, x = wavfile.read(str(path))
    if sr != SR:
        raise ValueError(f"{path}: {sr} Hz, expected {SR}")
    if x.dtype == np.int16:
        x = x / 32768.0
    elif x.dtype == np.int32:
        x = x / 2147483648.0
    x = np.asarray(x, dtype=float)
    return np.stack([x, x], axis=1) if x.ndim == 1 else x
