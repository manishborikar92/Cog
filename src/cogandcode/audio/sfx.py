"""cogandcode.audio.sfx: procedural sound-effect generators, by family, behind one registry.

    from cogandcode.audio.sfx import render, REGISTRY
    x = render("latch_click", seed=3, pitch=1.0, intensity=0.8)

Every generator takes (seed, pitch, intensity, dur) where it makes sense and returns mono float at SR.
`pitch` is a frequency multiplier, `intensity` 0..1 scales brightness/energy, `dur` overrides length.
Families: mechanical, ui, transition, impact, nature, digital. No samples, no AI (asset policy).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np

from .dsp import (SR, bp, env_adsr, env_exp, fade, fm_bell, glide_phase, hp, lp, norm, rng, tt)


# ================================================================ mechanical
def metal_click(seed=0, pitch=1.0, intensity=0.8, dur=0.9):
    """Brass latch: inharmonic partials, a noise transient, a low thump."""
    t = tt(dur)
    r = rng(seed)
    f0 = 1850 * pitch
    partials = [(1.0, 1.0, 0.09), (2.76, 0.6, 0.06), (5.40, 0.45, 0.04), (8.93, 0.3, 0.025), (13.3, 0.18, 0.015)]
    ring = sum(a * np.sin(2 * np.pi * f0 * k * t + r.random() * 6.28) * env_exp(len(t), tau)
               for k, a, tau in partials)
    trans = hp(r.uniform(-1, 1, len(t)), 1800) * env_exp(len(t), 0.0025)
    thump = np.sin(glide_phase(80 * (1 + 0.6 * np.exp(-t / 0.02)))) * env_exp(len(t), 0.07)
    return ring * 0.55 * (0.5 + intensity) + trans * 0.9 + thump * 0.9


def latch_click(seed=0, pitch=1.0, intensity=0.8, dur=0.6):
    """Two-part latch: a small pre-click then the main snap 25 ms later."""
    a = metal_click(seed, pitch * 1.4, intensity * 0.5, dur) * 0.35
    b = metal_click(seed + 1, pitch, intensity, dur)
    out = np.zeros(len(b) + int(0.025 * SR))
    out[: len(a)] += a
    out[int(0.025 * SR):] += b
    return out


def gear_ratchet(seed=0, pitch=1.0, intensity=0.7, dur=0.8, teeth=14):
    """Pawl clicking over gear teeth, slowing slightly."""
    r = rng(seed)
    out = np.zeros(int(round(dur * SR)))
    pos = 0.0
    for k in range(teeth):
        i = int(pos * SR)
        c = fade(metal_click(seed + k, pitch * r.uniform(1.6, 1.8), intensity * 0.6, 0.12), 0, 0.02) * r.uniform(0.6, 1)
        out[i:i + len(c)] += c[: len(out) - i]
        pos += (dur * 0.9 / teeth) * (1 + 0.6 * k / teeth)
        if pos >= dur:
            break
    return out


def spring_snap(seed=0, pitch=1.0, intensity=0.9, dur=0.7):
    """Coil spring release: a fast metallic 'boing' glide plus a snap."""
    t = tt(dur)
    f = 420 * pitch * (1 + 1.6 * np.exp(-t / 0.05))
    boing = np.sin(glide_phase(f)) * env_exp(len(t), 0.18) * (1 + 0.5 * np.sin(2 * np.pi * 31 * t))
    snap = hp(rng(seed).uniform(-1, 1, len(t)), 2500) * env_exp(len(t), 0.003)
    return bp(boing, 200, 4000) * 0.6 + snap * intensity


def latch_slide(seed=0, pitch=1.0, intensity=0.6, dur=0.35):
    """A pin sliding out of a bore: rising friction scrape ending in a tick."""
    t = tt(dur)
    r = rng(seed)
    scrape = bp(r.uniform(-1, 1, len(t)), 1500 * pitch, 6000 * pitch) * (t / dur) ** 1.5
    end = metal_click(seed + 5, pitch * 1.6, 0.4, 0.15) * 0.4
    out = scrape * 0.5 * intensity
    out[-len(end):] += end[: len(out)]
    return out


def motor_whir(seed=0, pitch=1.0, intensity=0.6, dur=1.5):
    """Small electric motor spinning up and settling."""
    t = tt(dur)
    r = rng(seed)
    f = 90 * pitch * (1 + 1.5 * (1 - np.exp(-t / (dur * 0.25))))
    ph = glide_phase(f)
    tone = sum(np.sin(k * ph) / k for k in (1, 2, 3, 5, 8))
    brush = bp(r.uniform(-1, 1, len(t)), 2000, 7000) * 0.15
    return (tone * 0.4 + brush * intensity) * env_adsr(dur, 0.05, 0.1, 0.9, 0.2)


def creak(seed=0, pitch=1.0, intensity=0.7, dur=1.2):
    """Stick-slip friction through a resonant body, tension rising."""
    t = tt(dur)
    r = rng(seed)
    out = np.zeros_like(t)
    pos = 0.0
    while pos < dur:
        u = pos / dur
        i = int(pos * SR)
        if i < len(out):
            out[i] += r.uniform(0.5, 1.0)
        pos += (1 / (9 + 21 * u ** 1.5)) * r.uniform(0.7, 1.3)
    body = bp(out, 220 * pitch, 420 * pitch) * 3 + bp(out, 900 * pitch, 1300 * pitch)
    return body * (0.2 + (t / dur) ** 1.4) * intensity


def clock_tick(seed=0, pitch=1.0, intensity=0.6, dur=0.05):
    t = tt(dur)
    r = rng(seed)
    f = 2400 * pitch * r.uniform(0.95, 1.05)
    tone = np.sin(2 * np.pi * f * t) * env_exp(len(t), 0.006)
    nz = bp(r.uniform(-1, 1, len(t)), f * 0.7, f * 1.6) * env_exp(len(t), 0.003)
    return tone * 0.5 + nz * intensity * 1.5


def valve_hiss(seed=0, pitch=1.0, intensity=0.6, dur=1.0):
    """Pressurised gas through a valve: band noise with a soft start and cut."""
    t = tt(dur)
    nz = bp(rng(seed).uniform(-1, 1, len(t)), 2500 * pitch, 9000)
    return nz * env_adsr(dur, 0.04, 0.1, 0.8, 0.12) * (0.5 + 0.5 * intensity)


def piston_thunk(seed=0, pitch=1.0, intensity=0.8, dur=0.45):
    t = tt(dur)
    r = rng(seed)
    body = np.sin(glide_phase(110 * pitch * (1 + 0.8 * np.exp(-t / 0.015)))) * env_exp(len(t), 0.06)
    clank = bp(r.uniform(-1, 1, len(t)), 700, 3000) * env_exp(len(t), 0.02)
    return body + clank * 0.5 * intensity


# ================================================================ ui
def ui_pop(seed=0, pitch=1.0, intensity=0.7, dur=0.12):
    t = tt(dur)
    f = 600 * pitch * (1 + 1.2 * np.exp(-t / 0.012))
    return np.sin(glide_phase(f)) * env_exp(len(t), 0.03) * (0.6 + 0.4 * intensity)


def ui_click(seed=0, pitch=1.0, intensity=0.6, dur=0.08):
    t = tt(dur)
    r = rng(seed)
    body = bp(r.uniform(-1, 1, len(t)), 1800 * pitch, 6000) * env_exp(len(t), 0.004)
    tone = np.sin(2 * np.pi * 1400 * pitch * t) * env_exp(len(t), 0.01) * 0.4
    return body * intensity + tone


def ui_toggle(seed=0, pitch=1.0, intensity=0.6, dur=0.22):
    a = ui_pop(seed, pitch, intensity, 0.1)
    b = ui_pop(seed + 1, pitch * 1.5, intensity, 0.12)
    out = np.zeros(int(round(dur * SR)))
    out[: len(a)] += a
    out[int(0.07 * SR): int(0.07 * SR) + len(b)] += b[: len(out) - int(0.07 * SR)]
    return out


def ui_swipe(seed=0, pitch=1.0, intensity=0.5, dur=0.25):
    t = tt(dur)
    nz = rng(seed).uniform(-1, 1, len(t))
    centre = 1500 * pitch * (4 ** (t / dur))
    out = sum(bp(nz, c * 0.7, c * 1.4) * np.clip(1 - np.abs(np.log(centre / c)) / 0.5, 0, 1)
              for c in np.geomspace(1500 * pitch, 6000 * pitch, 4))
    return out * env_adsr(dur, 0.03, 0.05, 0.7, dur * 0.5) * intensity


def notify_chime(seed=0, pitch=1.0, intensity=0.6, dur=0.9):
    a = fm_bell(988 * pitch, dur, ratio=2.0, index=1.2, tau=0.35, seed=seed)
    b = fm_bell(1318 * pitch, dur - 0.09, ratio=2.0, index=1.2, tau=0.35, seed=seed + 1)
    out = a.copy()
    out[int(0.09 * SR):] += b[: len(out) - int(0.09 * SR)]
    return out * (0.5 + 0.5 * intensity)


def typing(seed=0, pitch=1.0, intensity=0.6, dur=1.2, rate=11):
    r = rng(seed)
    out = np.zeros(int(round(dur * SR)))
    pos = 0.0
    while pos < dur - 0.06:
        c = ui_click(seed + int(pos * 1000), pitch * r.uniform(0.85, 1.15), intensity)
        i = int(pos * SR)
        c = c[: len(out) - i]   # a click near the end is longer than the time left; trim it to fit
        out[i:i + len(c)] += c * r.uniform(0.5, 1)
        pos += r.exponential(1 / rate) + 0.02
    return out


# ================================================================ transitions
def whoosh(seed=0, pitch=1.0, intensity=0.7, dur=0.8, rising=True):
    """Band-passed noise sweeping in centre frequency; power-shaped amplitude."""
    t = tt(dur)
    nz = rng(seed).uniform(-1, 1, len(t))
    u = t / dur
    f0, f1 = 300 * pitch, 5000 * pitch
    centre = f0 * (f1 / f0) ** (u if rising else 1 - u)
    bands = np.geomspace(f0, f1, 5)
    idx = np.interp(np.log(centre), np.log(bands), np.arange(5))
    out = sum(bp(nz, b * 0.6, b * 1.6) * np.clip(1 - np.abs(idx - i), 0, 1) for i, b in enumerate(bands))
    shape = np.sin(np.pi * u) ** 1.5
    return out * (0.05 + shape) * (0.5 + intensity)


def whoosh_fall(seed=0, pitch=1.0, intensity=0.7, dur=0.8):
    return whoosh(seed, pitch, intensity, dur, rising=False)


def riser(seed=0, pitch=1.0, intensity=0.7, dur=2.0):
    t = tt(dur)
    u = t / dur
    f = 180 * pitch * (4.5 ** u)
    tone = np.sin(glide_phase(f)) * 0.4 + np.sin(glide_phase(f * 1.5)) * 0.2
    return tone * u ** 2 + whoosh(seed, pitch, intensity, dur) * 0.6 * u


def swell(seed=0, pitch=1.0, intensity=0.6, dur=1.2):
    """Reverse-cymbal-like swell into a hit: noise with an accelerating envelope, cut at the end."""
    t = tt(dur)
    nz = hp(rng(seed).uniform(-1, 1, len(t)), 3000 * pitch)
    return nz * (t / dur) ** 3 * intensity


def downer(seed=0, pitch=1.0, intensity=0.6, dur=1.0):
    t = tt(dur)
    f = 600 * pitch * (0.15 ** (t / dur))
    return np.sin(glide_phase(f)) * env_adsr(dur, 0.01, 0.1, 0.8, 0.3) * intensity


# ================================================================ impacts
def thud(seed=0, pitch=1.0, intensity=0.8, dur=0.4):
    t = tt(dur)
    r = rng(seed)
    body = np.sin(glide_phase(70 * pitch * (1 + 0.5 * np.exp(-t / 0.03)))) * env_exp(len(t), 0.08)
    paper = bp(r.uniform(-1, 1, len(t)), 300, 2500) * env_exp(len(t), 0.01) * 0.5
    return body + paper * intensity


def boom_soft(seed=0, pitch=1.0, intensity=0.8, dur=1.6):
    t = tt(dur)
    r = rng(seed)
    body = np.sin(glide_phase(45 * pitch * (1 + 1.2 * np.exp(-t / 0.04)))) * env_exp(len(t), 0.45)
    rumble = lp(r.uniform(-1, 1, len(t)), 180) * env_exp(len(t), 0.5) * 2
    return body + rumble * intensity


def glass_tink(seed=0, pitch=1.0, intensity=0.6, dur=0.8):
    return fm_bell(2600 * pitch, dur, ratio=2.76, index=1.5, tau=0.25, seed=seed) * (0.5 + 0.5 * intensity)


def wood_knock(seed=0, pitch=1.0, intensity=0.7, dur=0.25):
    t = tt(dur)
    r = rng(seed)
    tone = np.sin(2 * np.pi * 520 * pitch * t) * env_exp(len(t), 0.03) + \
        0.5 * np.sin(2 * np.pi * 1310 * pitch * t) * env_exp(len(t), 0.015)
    return tone + bp(r.uniform(-1, 1, len(t)), 800, 3000) * env_exp(len(t), 0.005) * intensity


# ================================================================ nature and ambience
def liquid_rush(seed=0, pitch=1.0, intensity=0.6, dur=2.0, bubbles=14.0):
    t = tt(dur)
    r = rng(seed)
    bed = bp(r.uniform(-1, 1, len(t)), 250 * pitch, 1400 * pitch)
    out = bed * (1 + 0.25 * np.sin(2 * np.pi * 3.1 * t) + 0.15 * np.sin(2 * np.pi * 7.3 * t + 1))
    for _ in range(int(bubbles * dur * intensity)):
        bd = r.uniform(0.02, 0.06)
        bt = tt(bd)
        ch = np.sin(glide_phase(r.uniform(300, 900) * pitch * (1 + 2.5 * bt / bd))) * env_exp(len(bt), bd / 3)
        i = int(r.uniform(0, dur - 0.07) * SR)
        out[i:i + len(ch)] += ch * r.uniform(0.15, 0.4)
    return out


def gurgle_fill(seed=0, pitch=1.0, intensity=0.6, dur=2.0, rise=1.6):
    """Container filling: bubbles whose pitch rises as the air space shrinks."""
    t = tt(dur)
    r = rng(seed)
    out = bp(r.uniform(-1, 1, len(t)), 150, 700) * 0.4
    pos = 0.0
    while pos < dur - 0.1:
        bd = r.uniform(0.03, 0.09)
        bt = tt(bd)
        f = r.uniform(140, 320) * pitch * (1 + (rise - 1) * pos / dur)
        ch = np.sin(glide_phase(f * (1 + 1.8 * bt / bd))) * env_exp(len(bt), bd / 2.5)
        i = int(pos * SR)
        out[i:i + len(ch)] += ch * r.uniform(0.3, 0.7) * intensity
        pos += r.uniform(0.04, 0.14)
    return out


def drip(seed=0, pitch=1.0, intensity=0.6, dur=0.3):
    t = tt(dur)
    f = 900 * pitch * (1 + 1.5 * t / 0.05)
    plink = np.sin(glide_phase(np.minimum(f, 2600 * pitch))) * env_exp(len(t), 0.04)
    return plink * (0.5 + 0.5 * intensity)


def wind_bed(seed=0, pitch=1.0, intensity=0.5, dur=4.0):
    t = tt(dur)
    r = rng(seed)
    nz = r.uniform(-1, 1, len(t))
    gust = 0.6 + 0.4 * np.abs(lp(r.standard_normal(len(t)), 0.5)) * 8
    return fade(lp(nz, 900 * pitch, 2) * np.clip(gust, 0, 2) * intensity, 0.4, 0.6)


def rain_bed(seed=0, pitch=1.0, intensity=0.5, dur=4.0):
    t = tt(dur)
    r = rng(seed)
    bed = bp(r.uniform(-1, 1, len(t)), 1500, 9000) * 0.3
    for _ in range(int(dur * 120 * intensity)):
        i = int(r.uniform(0, dur - 0.01) * SR)
        g = hp(r.uniform(-1, 1, int(0.006 * SR)), 3000) * env_exp(int(0.006 * SR), 0.0015)
        bed[i:i + len(g)] += g * r.uniform(0.1, 0.5)
    return fade(bed, 0.4, 0.6)


def rustle(seed=0, pitch=1.0, intensity=0.6, dur=0.8):
    t = tt(dur)
    r = rng(seed)
    x = bp(r.uniform(-1, 1, len(t)), 1200 * pitch, 7000)
    grains = np.abs(lp(r.standard_normal(len(t)), 30)) * 6
    return x * grains * env_adsr(dur, 0.02, dur * 0.3, 0.5, dur * 0.5) * intensity


def room_tone(seed=0, pitch=1.0, intensity=0.4, dur=4.0, base=60):
    t = tt(dur)
    r = rng(seed)
    x = sum(np.sin(2 * np.pi * base * pitch * k * t + r.random() * 6.28) / k ** 1.3 for k in (1, 2, 3, 4, 6))
    return fade((x * 0.3 + lp(r.uniform(-1, 1, len(t)), 400) * 0.6) * intensity, 0.3, 0.3)


# ================================================================ digital
def data_blip(seed=0, pitch=1.0, intensity=0.6, dur=0.1):
    t = tt(dur)
    r = rng(seed)
    f0 = r.choice([880, 1175, 1320, 1760]) * pitch
    sq = np.sign(np.sin(2 * np.pi * f0 * t))
    return lp(sq, 5000) * env_exp(len(t), 0.03) * (0.3 + 0.3 * intensity)


def data_stream(seed=0, pitch=1.0, intensity=0.6, dur=1.0, rate=18):
    r = rng(seed)
    out = np.zeros(int(round(dur * SR)))
    pos = 0.0
    k = 0
    while pos < dur - 0.1:
        b = data_blip(seed + k, pitch, intensity)
        i = int(pos * SR)
        out[i:i + len(b)] += b * r.uniform(0.5, 1)
        pos += 1 / rate
        k += 1
    return out


def scan_sweep(seed=0, pitch=1.0, intensity=0.6, dur=0.9):
    t = tt(dur)
    f = 300 * pitch * (12 ** (t / dur))
    tone = np.sin(glide_phase(f)) * 0.5 + 0.25 * np.sin(glide_phase(f * 2.01))
    return tone * env_adsr(dur, 0.02, 0.05, 0.8, 0.15) * intensity


def glitch(seed=0, pitch=1.0, intensity=0.7, dur=0.4):
    r = rng(seed)
    out = np.zeros(int(round(dur * SR)))
    pos = 0
    while pos < len(out):
        seg = int(r.uniform(0.008, 0.04) * SR)
        kind = r.integers(0, 3)
        tseg = np.arange(seg) / SR
        if kind == 0:
            s = np.sign(np.sin(2 * np.pi * r.uniform(200, 3000) * pitch * tseg))
        elif kind == 1:
            s = r.uniform(-1, 1, seg)
        else:
            s = np.zeros(seg)
        out[pos:pos + seg] = s[: len(out) - pos] * r.uniform(0.3, 1)
        pos += seg
    return lp(out, 9000) * intensity


def confirm_beep(seed=0, pitch=1.0, intensity=0.6, dur=0.3):
    a = fm_bell(1046 * pitch, 0.14, ratio=1.0, index=0.3, tau=0.08, seed=seed)
    b = fm_bell(1568 * pitch, 0.16, ratio=1.0, index=0.3, tau=0.1, seed=seed + 1)
    out = np.zeros(int(round(dur * SR)))
    out[: len(a)] += a
    out[int(0.12 * SR): int(0.12 * SR) + len(b)] += b
    return out * (0.5 + 0.5 * intensity)


def error_buzz(seed=0, pitch=1.0, intensity=0.6, dur=0.35):
    t = tt(dur)
    saw = 2 * ((t * 140 * pitch) % 1) - 1
    return lp(saw, 2500) * env_adsr(dur, 0.005, 0.05, 0.8, 0.05) * (1 + 0.5 * np.sin(2 * np.pi * 30 * t)) * intensity * 0.5


# ================================================================ registry
@dataclass(frozen=True)
class Sfx:
    name: str
    family: str
    fn: Callable
    note: str


_F = {
    "mechanical": [("metal_click", metal_click, "brass latch with thump"), ("latch_click", latch_click, "two-stage latch"),
                   ("gear_ratchet", gear_ratchet, "pawl over teeth"), ("spring_snap", spring_snap, "coil spring release"),
                   ("latch_slide", latch_slide, "pin sliding out"), ("motor_whir", motor_whir, "small motor spin-up"),
                   ("creak", creak, "friction creak"), ("clock_tick", clock_tick, "escapement tick"),
                   ("valve_hiss", valve_hiss, "gas through a valve"), ("piston_thunk", piston_thunk, "piston bottoming out")],
    "ui": [("ui_pop", ui_pop, "soft pop"), ("ui_click", ui_click, "tap"), ("ui_toggle", ui_toggle, "two-note toggle"),
           ("ui_swipe", ui_swipe, "swipe"), ("notify_chime", notify_chime, "notification"), ("typing", typing, "keystrokes")],
    "transition": [("whoosh", whoosh, "rising whoosh"), ("whoosh_fall", whoosh_fall, "falling whoosh"),
                   ("riser", riser, "tension riser"), ("swell", swell, "reverse swell into a hit"),
                   ("downer", downer, "pitch drop")],
    "impact": [("thud", thud, "soft body hit"), ("boom_soft", boom_soft, "deep cinematic boom"),
               ("glass_tink", glass_tink, "glass tap"), ("wood_knock", wood_knock, "wood knock")],
    "nature": [("liquid_rush", liquid_rush, "rushing fluid"), ("gurgle_fill", gurgle_fill, "container filling"),
               ("drip", drip, "single drip"), ("wind_bed", wind_bed, "wind ambience"), ("rain_bed", rain_bed, "rain ambience"),
               ("rustle", rustle, "leaves or paper"), ("room_tone", room_tone, "quiet room hum")],
    "digital": [("data_blip", data_blip, "single data blip"), ("data_stream", data_stream, "stream of blips"),
                ("scan_sweep", scan_sweep, "scanner sweep"), ("glitch", glitch, "digital glitch"),
                ("confirm_beep", confirm_beep, "success beep"), ("error_buzz", error_buzz, "error buzz")],
}
REGISTRY: dict[str, Sfx] = {n: Sfx(n, fam, fn, note) for fam, items in _F.items() for n, fn, note in items}


def render(name: str, seed: int = 0, gain_peak: float = 0.9, **params) -> np.ndarray:
    """Render a registered SFX, peak-normalised to gain_peak (the mixer sets the final level)."""
    if name == "reveal_hit" or name == "cog_motif":
        from . import identity
        return identity.render(name, seed=seed, **params)
    if name not in REGISTRY:
        raise KeyError(f"unknown sfx '{name}'. Known: {', '.join(sorted(REGISTRY))}, reveal_hit, cog_motif")
    x = REGISTRY[name].fn(seed=seed, **params)
    return norm(fade(np.nan_to_num(x), 0.001, 0.01), gain_peak)
