"""cogandcode.audio.bgm: procedural background-music engine with mood presets.

    from cogandcode.audio.bgm import render, PRESETS
    stems = render("blueprint_pulse", duration=44.0,
                   sections=[{"start": 0, "energy": 0.6}, {"start": 11.5, "energy": 0.8}, ...])
    stems["mix"]  # stereo float; also "pad", "bass", "pulse", "perc", "motif"

A preset fixes key, mode, tempo, chord progression, instruments and colour. Sections (from the storyboard
beats) drive an energy curve 0..1 that opens filters and brings layers in and out, so music changes land
on story beats. Each style family maps to a preset (style_families.bgm_preset in the database).
Everything is synthesized here: no samples, no AI.
"""
from __future__ import annotations

import numpy as np

from .dsp import SR, Bus, db, env_adsr, env_exp, fade, hp, ks_pluck, lp, lp_sweep, mtof, norm, reverb, rng, saw_detuned, sub_pulse, tt
from . import identity, sfx

# Chords are semitone offsets from the preset root; "bass" is the chord root offset.
PRESETS: dict[str, dict] = {
    "diorama_night": {
        "family": "illustrated-diorama", "mood": "warm, curious, storybook night",
        "root": 57, "bpm": 84, "pulse": "arp", "drums": "soft", "pad_bright": 0.45, "reverb": 2.2,
        "chords": [([0, 3, 7], 0), ([-4, 0, 3], -4), ([3, 7, 10], 3), ([-2, 2, 5], -2)],          # Am F C G
    },
    "blueprint_pulse": {
        "family": "blueprint-cutaway", "mood": "precise, driving, engineered",
        "root": 50, "bpm": 100, "pulse": "ticks", "drums": "tight", "pad_bright": 0.6, "reverb": 1.4,
        "chords": [([0, 3, 7], 0), ([-4, 0, 3], -4), ([3, 7, 10], 3), ([-2, 2, 5], -2)],          # Dm Bb F C
        "bass_style": "eighths",
    },
    "editorial_tick": {
        "family": "editorial-paper", "mood": "wry, clockwork, documentary",
        "root": 60, "bpm": 92, "pulse": "pizz", "drums": "knock", "pad_bright": 0.35, "reverb": 1.6,
        "chords": [([0, 4, 7], 0), ([-3, 0, 4], -3), ([-7, -3, 0], -7), ([-5, -1, 2], -5)],       # C Am F G
    },
    "microworld_bounce": {
        "family": "micro-world", "mood": "playful, bouncy, alive",
        "root": 55, "bpm": 108, "pulse": "bloops", "drums": "soft", "pad_bright": 0.5, "reverb": 1.2,
        "chords": [([0, 4, 7], 0), ([-3, 0, 4], -3), ([-7, -3, 0], -7), ([-5, -1, 2], -5)],       # G Em C D
        "bass_style": "bounce",
    },
    "interface_glide": {
        "family": "live-interface", "mood": "smooth, digital, confident",
        "root": 52, "bpm": 96, "pulse": "blips", "drums": "tight", "pad_bright": 0.55, "reverb": 1.8,
        "chords": [([0, 3, 7], 0), ([-4, 0, 3], -4), ([-9, -5, -2], -9), ([-2, 2, 5], -2)],       # Em C G D
    },
}


def energy_curve(duration: float, sections: list[dict] | None, smooth: float = 0.6) -> np.ndarray:
    n = int(round(duration * SR))
    e = np.full(n, 0.5)
    if sections:
        secs = sorted(sections, key=lambda s: s["start"])
        for k, s in enumerate(secs):
            a = int(s["start"] * SR)
            b = int(secs[k + 1]["start"] * SR) if k + 1 < len(secs) else n
            e[a:b] = float(s["energy"])
    k = max(int(smooth * SR), 1)
    padded = np.pad(e, (k, k), mode="edge")
    c = np.concatenate([[0.0], np.cumsum(padded)])
    ma = (c[k:] - c[:-k]) / k                      # O(n) moving average
    return np.clip(ma[k // 2: k // 2 + n], 0, 1)    # centred window


def _chord_at(p, bar):
    return p["chords"][bar % len(p["chords"])]


def render(preset: str, duration: float, sections: list[dict] | None = None, seed: int = 0,
           motif: bool = True, motif_at: float | None = None) -> dict[str, np.ndarray]:
    if preset not in PRESETS:
        raise KeyError(f"unknown preset '{preset}'. Known: {', '.join(PRESETS)}")
    p = PRESETS[preset]
    r = rng(seed)
    beat = 60.0 / p["bpm"]
    bar = beat * 4
    nbars = int(np.ceil(duration / bar)) + 1
    E = energy_curve(duration, sections)

    def e_at(t):
        return float(E[min(int(t * SR), len(E) - 1)])

    pad, bass, pulse, perc = (Bus(duration) for _ in range(4))
    root = p["root"]

    # ---- pad: detuned saws per bar, then an energy-driven low-pass sweep
    raw = Bus(duration)
    for b in range(nbars):
        t0 = b * bar
        if t0 >= duration:
            break
        notes, _ = _chord_at(p, b)
        d = bar + 0.6
        for k, iv in enumerate(notes):
            v = saw_detuned(mtof(root + iv), d, voices=3, spread=0.007, seed=seed + b * 7 + k)
            raw.add(v * env_adsr(d, 0.35, 0.3, 0.8, 0.6), t0, -6, pan=(k - 1) * 0.35)
    cutoff = 300 + (900 + 4500 * p["pad_bright"]) * E ** 1.3
    for c in range(2):
        pad.x[:, c] = lp_sweep(raw.x[:, c], cutoff)

    # ---- bass: chord roots two octaves down
    style = p.get("bass_style", "roots")
    for b in range(nbars):
        t0 = b * bar
        _, br = _chord_at(p, b)
        f = mtof(root - 24 + br)
        hits = {"roots": [0, 2], "eighths": [i * 0.5 for i in range(8)], "bounce": [0, 1.5, 2, 3.5]}[style]
        for h in hits:
            t = t0 + h * beat
            if t >= duration:
                continue
            e = e_at(t)
            if e < 0.2 and style != "roots":
                continue
            dur = beat * (0.45 if style == "eighths" else 0.9)
            tone = sub_pulse(f, dur) + 0.35 * lp(saw_detuned(f, dur, 2, 0.004, seed + b), 400 + 900 * e) * env_adsr(dur, 0.005, 0.1, 0.6, 0.1)
            bass.add(tone, t, -4 + 6 * (e - 0.5))

    # ---- pulse layer
    kind = p["pulse"]
    step = beat / 2
    k = 0
    t = 0.0
    while t < duration:
        e = e_at(t)
        b = int(t // bar)
        notes, br = _chord_at(p, b)
        tone_set = [root + 12 + n for n in notes] + [root + 24 + notes[0]]
        note = tone_set[k % len(tone_set)]
        if kind == "arp" and e > 0.3:
            pulse.add(ks_pluck(mtof(note), 0.9, decay=0.995, bright=0.3 + 0.5 * e, seed=seed + k), t, -8 + 8 * (e - 0.5), pan=0.3 * np.sin(k))
        elif kind == "ticks" and e > 0.25:
            sub_steps = 2 if e > 0.65 else 1
            for s in range(sub_steps):
                pulse.add(sfx.clock_tick(seed=seed + k * 3 + s, pitch=1.0 + 0.15 * (k % 2), intensity=0.4 + 0.4 * e), t + s * step / 2, -14 + 6 * e, pan=0.25 * (1 if k % 2 else -1))
            if k % 4 == 0:
                pulse.add(ks_pluck(mtof(note), 0.5, decay=0.99, bright=0.8, seed=seed + k), t, -12 + 6 * e)
        elif kind == "pizz" and e > 0.25 and k % 2 == 0:
            pulse.add(ks_pluck(mtof(note - 12), 0.35, decay=0.985, bright=0.6, seed=seed + k), t, -8 + 6 * (e - 0.5), pan=0.4 * np.sin(k * 1.3))
        elif kind == "bloops" and e > 0.3 and k % 2 == 0:
            pulse.add(sfx.ui_pop(seed=seed + k, pitch=mtof(note) / 600, intensity=0.6) , t, -12 + 6 * e, pan=0.4 * np.cos(k))
        elif kind == "blips" and e > 0.3:
            pulse.add(lp(np.sin(2 * np.pi * mtof(note + 12) * tt(0.12)) * env_exp(int(0.12 * SR), 0.035), 6000), t, -16 + 8 * e, pan=0.5 * np.sin(k * 0.7))
        k += 1
        t += step

    # ---- percussion
    drums = p.get("drums")
    nb = int(duration / beat) + 1
    for i in range(nb):
        t = i * beat
        e = e_at(t)
        if drums in ("soft", "tight") and e > 0.55 and i % 2 == 0:
            tk = tt(0.45)
            body = np.sin(2 * np.pi * np.cumsum(48 + 90 * np.exp(-tk / 0.035)) / SR) * env_exp(len(tk), 0.16 if drums == "soft" else 0.1)
            perc.add(body, t, -6 + 6 * (e - 0.6))
        if drums in ("soft", "tight") and e > 0.5:
            for half in (0.0, 0.5):
                n = int(0.09 * SR)
                sh = hp(r.uniform(-1, 1, n), 6500) * np.concatenate([np.linspace(0, 1, int(0.012 * SR)), env_exp(n - int(0.012 * SR), 0.02 if drums == "tight" else 0.03)])
                perc.add(sh, t + half * beat, -20 + 8 * e, pan=0.3)
        if drums == "knock" and e > 0.45 and i % 2 == 1:
            perc.add(sfx.wood_knock(seed=seed + i, pitch=0.9, intensity=0.5), t, -12 + 6 * e, pan=-0.2)

    # ---- space and stem levels
    stems = {
        "pad": reverb(pad.x, decay=p["reverb"], mix=0.35) * db(-10),
        "bass": bass.x * db(-6),
        "pulse": reverb(pulse.x, decay=p["reverb"] * 0.8, mix=0.25) * db(-9),
        "perc": reverb(perc.x, decay=0.8, mix=0.12) * db(-9),
    }
    mot = np.zeros((int(round(duration * SR)), 2))
    if motif:
        at = motif_at if motif_at is not None else max(duration - 0.9, 0)
        m = identity.cog_motif(root_midi=root + 12, seed=seed)
        mb = Bus(duration)
        mb.add(m, at, -4)
        mot = mb.x
    stems["motif"] = mot
    mix = sum(stems.values())
    pk = float(np.max(np.abs(mix))) or 1.0
    g = db(-3) / pk
    out = {k: fade_st(v * g) for k, v in stems.items()}
    out["mix"] = fade_st(mix * g)
    out["meta"] = {"preset": preset, "bpm": p["bpm"], "root_midi": root, "beat_s": beat, "bar_s": bar}
    return out


def fade_st(x, fin=0.02, fout=0.08):
    x = np.array(x)
    for c in range(x.shape[1]):
        x[:, c] = fade(x[:, c], fin, fout)
    return x
