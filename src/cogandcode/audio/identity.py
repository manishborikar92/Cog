"""cogandcode.audio.identity: the channel's sonic identity (docs/creative/brand-core.md#sonic-identity).

* channel motif (cog_motif): four notes (root, fifth, octave, ninth; short-short-short-long) in a brass-and-cyan timbre:
  a metallic FM pluck (brass) doubled an octave up by a soft detuned sine shimmer (cyan). It lands on
  the loop beat. Only the key may change (it follows the episode's BGM key).
* Reveal hit: a short swell, a low body, a brass ring and an airy tail. An option, not an obligation
  (plan revision 3, I-3): use it where the episode's direction.md calls for it, often with the gear-iris.

Both are deterministic: same arguments, same samples.
"""
from __future__ import annotations

import numpy as np

from .dsp import (SR, bp, env_adsr, env_exp, fade, fm_bell, glide_phase, hp, norm, reverb, rng, tt,
                  mtof)

MOTIF_INTERVALS = (0, 7, 12, 14)          # root, fifth, octave, ninth
MOTIF_RHYTHM = (0.0, 0.11, 0.22, 0.36)    # onsets in seconds; the last note rings
DEFAULT_ROOT = 69                          # A4; the episode BGM preset passes its own key


def _brass(freq, dur, seed):
    body = fm_bell(freq, dur, ratio=1.0, index=2.4, tau=0.55, seed=seed)       # warm brassy FM
    edge = fm_bell(freq * 2, dur, ratio=3.5, index=1.2, tau=0.18, seed=seed + 1) * 0.25
    return body + edge


def _cyan(freq, dur):
    t = tt(dur)
    shimmer = (np.sin(2 * np.pi * freq * 2 * t) + np.sin(2 * np.pi * freq * 2 * 1.004 * t)) * 0.5
    return hp(shimmer, 1500) * env_adsr(dur, 0.03, 0.2, 0.4, dur * 0.6) * 0.35


def cog_motif(root_midi: int = DEFAULT_ROOT, seed: int = 0, length: float = 1.6) -> np.ndarray:
    """Stereo motif, about 1.6 s including the ring-out. Place its first note on the loop beat."""
    out = np.zeros(int(length * SR))
    for k, (iv, on) in enumerate(zip(MOTIF_INTERVALS, MOTIF_RHYTHM)):
        f = mtof(root_midi + iv)
        dur = length - on if k == len(MOTIF_INTERVALS) - 1 else 0.35
        note = _brass(f, dur, seed + k) + _cyan(f, dur)
        note *= 1.0 if k == len(MOTIF_INTERVALS) - 1 else 0.8
        i = int(on * SR)
        out[i:i + len(note)] += note[: len(out) - i]
    st = reverb(fade(out, 0.002, 0.2), decay=1.4, mix=0.3, bright=7000)
    return norm(st, 0.9)


def reveal_hit(seed: int = 0, length: float = 2.2, pre: float = 0.35) -> np.ndarray:
    """Stereo reveal hit. The impact is at `pre` seconds into the returned buffer (so place it at
    impact_time - pre). Includes a short swell before the impact."""
    n = int(length * SR)
    t = tt(length)
    r = rng(1234)                                   # fixed: the hit must sound identical everywhere
    out = np.zeros(n)
    ip = int(pre * SR)
    # swell into the impact
    sw = hp(r.uniform(-1, 1, ip), 2500) * (np.arange(ip) / ip) ** 3 * 0.5
    out[:ip] += sw
    ti = t[: n - ip]
    body = np.sin(glide_phase(55 * (1 + 1.4 * np.exp(-ti / 0.03)))) * env_exp(len(ti), 0.35)
    ring = _brass(mtof(57), len(ti) / SR, 77) * 0.45                         # A3 brass ring
    air = bp(r.uniform(-1, 1, len(ti)), 3000, 12000) * env_exp(len(ti), 0.5) * 0.18
    click = hp(r.uniform(-1, 1, len(ti)), 3000) * env_exp(len(ti), 0.002) * 0.6
    out[ip:] += body * 1.1 + ring + air + click
    st = reverb(out, decay=2.0, mix=0.28, bright=6500, seed=11)
    return norm(st, 0.95)


def render(name: str, seed: int = 0, **params) -> np.ndarray:
    if name == "cog_motif":
        return cog_motif(root_midi=int(params.get("root_midi", DEFAULT_ROOT)), seed=seed)
    if name == "reveal_hit":
        return reveal_hit()
    raise KeyError(name)
