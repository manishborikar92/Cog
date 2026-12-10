r"""cogandcode.audio.bgm: procedural background-music engine, driven by a per-episode score spec.

    from cogandcode.audio.bgm import render, EXAMPLES
    score = {"key": "D", "mode": "dorian", "tempo": 96, "progression": ["i", "IV", "i", "VII"],
             "instruments": {"pad": "saw", "bass": "eighths", "pulse": "ticks", "drums": "tight"},
             "colour": {"brightness": 0.55, "reverb": 1.5}}
    stems = render(score, duration=44.0,
                   sections=[{"start": 0, "energy": 0.6}, {"start": 11.5, "energy": 0.8}, ...])
    stems["mix"]  # stereo float; also "pad", "bass", "pulse", "perc", "motif", and "meta"

Every episode designs its own score from its creative direction (04_script/direction.md) and writes it to
05_audio/cues.json as "bgm". There is no default: the engine only renders what the spec asks for.
EXAMPLES holds five worked scores (the channel's first moods) to learn from and audition, never to pick
as a house sound. Sections (from the storyboard beats) drive an energy curve 0..1 that opens filters and
brings layers in and out, so music changes land on story beats. Everything is synthesized here: no
samples, no AI.

    .venv\Scripts\python.exe -m cogandcode.audio.bgm options              # what each spec field accepts
    .venv\Scripts\python.exe -m cogandcode.audio.bgm example <name>       # print a worked example spec
    .venv\Scripts\python.exe -m cogandcode.audio.bgm check <cues.json>    # validate a score, show its chords
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

from .dsp import SR, Bus, db, env_adsr, env_exp, fade, hp, ks_pluck, lp, lp_sweep, mtof, reverb, rng, saw_detuned, sub_pulse, tt
from . import identity, sfx

# ---------------------------------------------------------------- the score spec vocabulary
NOTE_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
PC_NAME = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")
MODES: dict[str, tuple[int, ...]] = {
    "major": (0, 2, 4, 5, 7, 9, 11), "minor": (0, 2, 3, 5, 7, 8, 10),
    "dorian": (0, 2, 3, 5, 7, 9, 10), "phrygian": (0, 1, 3, 5, 7, 8, 10),
    "lydian": (0, 2, 4, 6, 7, 9, 11), "mixolydian": (0, 2, 4, 5, 7, 9, 10),
    "harmonic_minor": (0, 2, 3, 5, 7, 8, 11),
}
QUALITIES: dict[str, tuple[int, ...]] = {
    "": (0, 4, 7), "m": (0, 3, 7), "dim": (0, 3, 6), "aug": (0, 4, 8), "sus2": (0, 2, 7), "sus4": (0, 5, 7),
    "7": (0, 4, 7, 10), "maj7": (0, 4, 7, 11), "m7": (0, 3, 7, 10), "m7b5": (0, 3, 6, 10), "dim7": (0, 3, 6, 9),
}
INSTRUMENTS: dict[str, dict[str, str]] = {
    "pad": {"saw": "detuned-saw chord pad; energy opens its low-pass", "none": "no pad"},
    "bass": {"roots": "chord roots on beats 1 and 3", "eighths": "driving eighth notes (drops out below energy 0.2)",
             "bounce": "syncopated 1, 2.5, 3, 4.5 (drops out below energy 0.2)", "none": "no bass"},
    "pulse": {"arp": "plucked chord arpeggio in eighths", "ticks": "escapement clock ticks plus a pluck every bar",
              "pizz": "low pizzicato plucks on quarters", "bloops": "pitched UI pops on quarters",
              "blips": "soft sine blips in eighths", "none": "no pulse layer"},
    "drums": {"soft": "round kick and airy shaker", "tight": "short kick and tight shaker",
              "knock": "wood knocks on the off-beats", "none": "no percussion"},
}
FIELDS = ("key", "mode", "tempo", "progression", "instruments", "colour", "sections", "motif_at", "motif", "seed",
          "brief", "note")
REQUIRED = ("key", "mode", "tempo", "progression", "instruments", "colour")
TEMPO_RANGE = (50, 180)
REVERB_RANGE = (0.3, 4.0)

_KEY = re.compile(r"^([A-G])([#b]?)(-?\d)?$")
_CHORD = re.compile(r"^([A-G])([#b]?)(maj7|m7b5|m7|dim7|dim|aug|sus2|sus4|m|7)?$")
_ROMAN = re.compile(r"^([b#]?)(VII|VI|IV|V|III|II|I|vii|vi|iv|v|iii|ii|i)(maj7|m7b5|sus2|sus4|dim7|dim|aug|ø|°|\+|7)?$")
_ROMAN_DEG = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7}

# Worked examples: the five moods the channel started with. Reference material for designing a score
# (and for the listening pack), never a menu of house sounds.
EXAMPLES: dict[str, dict] = {
    "diorama_night": {
        "brief": "warm, curious, storybook night",
        "key": "A", "mode": "minor", "tempo": 84, "progression": ["Am", "F", "C", "G"],
        "instruments": {"pad": "saw", "bass": "roots", "pulse": "arp", "drums": "soft"},
        "colour": {"brightness": 0.45, "reverb": 2.2},
    },
    "blueprint_pulse": {
        "brief": "precise, driving, engineered",
        "key": "D", "mode": "minor", "tempo": 100, "progression": ["i", "VI", "III", "VII"],
        "instruments": {"pad": "saw", "bass": "eighths", "pulse": "ticks", "drums": "tight"},
        "colour": {"brightness": 0.6, "reverb": 1.4},
    },
    "editorial_tick": {
        "brief": "wry, clockwork, documentary",
        "key": "C", "mode": "major", "tempo": 92,
        "progression": ["C", "Am", {"chord": "F", "octave": -1}, "G"],
        "instruments": {"pad": "saw", "bass": "roots", "pulse": "pizz", "drums": "knock"},
        "colour": {"brightness": 0.35, "reverb": 1.6},
    },
    "microworld_bounce": {
        "brief": "playful, bouncy, alive",
        "key": "G", "mode": "major", "tempo": 108,
        "progression": ["I", "vi", {"chord": "IV", "octave": -1}, "V"],
        "instruments": {"pad": "saw", "bass": "bounce", "pulse": "bloops", "drums": "soft"},
        "colour": {"brightness": 0.5, "reverb": 1.2},
    },
    "interface_glide": {
        "brief": "smooth, digital, confident",
        "key": "E", "mode": "minor", "tempo": 96,
        "progression": ["Em", "C", {"chord": "G", "octave": -1}, "D"],
        "instruments": {"pad": "saw", "bass": "roots", "pulse": "blips", "drums": "tight"},
        "colour": {"brightness": 0.55, "reverb": 1.8},
    },
}


class SpecError(ValueError):
    """The score spec is incomplete or invalid. The message lists every problem found."""


def find_todos(obj, path: str = "bgm") -> list[str]:
    """Paths of every string inside `obj` that still contains TODO."""
    if isinstance(obj, str):
        return [path] if "TODO" in obj else []
    if isinstance(obj, dict):
        return [p for k, v in obj.items() for p in find_todos(v, f"{path}.{k}")]
    if isinstance(obj, list):
        return [p for i, v in enumerate(obj) for p in find_todos(v, f"{path}[{i}]")]
    return []


def _parse_chord(token: str, key_pc: int, scale: tuple[int, ...]) -> tuple[int, tuple[int, ...]] | None:
    """(semitones of the chord root above the key, chord intervals), or None if the token is not a chord.
    Chord names are absolute (F#m7). Numerals count degrees of the spec's mode (in A minor, VI is F);
    a b or # prefix shifts that degree by a semitone; upper case is major, lower case minor."""
    m = _CHORD.match(token)
    if m:
        pc = (NOTE_PC[m[1]] + {"#": 1, "b": -1}.get(m[2], 0)) % 12
        return (pc - key_pc) % 12, QUALITIES[m[3] or ""]
    m = _ROMAN.match(token)
    if not m:
        return None
    upper = m[2].isupper()
    r = (scale[_ROMAN_DEG[m[2].lower()] - 1] + {"#": 1, "b": -1}.get(m[1], 0)) % 12
    suf = m[3] or ""
    q = {"°": "dim", "+": "aug", "ø": "m7b5"}.get(suf, suf)
    if q == "":
        q = "" if upper else "m"
    elif q == "7" and not upper:
        q = "m7"
    return r, QUALITIES[q]


def _chord_name(root_pc: int, ivs: tuple[int, ...]) -> str:
    q = next(k for k, v in QUALITIES.items() if v == ivs)
    return PC_NAME[root_pc % 12] + q


def resolve(spec: dict) -> dict:
    """Validate a score spec and resolve it to what the engine plays. Raises SpecError listing all problems."""
    if not isinstance(spec, dict):
        raise SpecError(f"bgm score must be a dict, got {type(spec).__name__}")
    errs: list[str] = []
    todos = find_todos(spec)
    if todos:
        errs.append("still TODO: " + ", ".join(todos))
    for k in spec:
        if k not in FIELDS:
            errs.append(f"unknown field '{k}' (fields: {', '.join(FIELDS)})")
    for k in REQUIRED:
        if k not in spec:
            errs.append(f"missing '{k}'")
    if errs and (todos or any(k not in spec for k in REQUIRED)):
        raise SpecError("; ".join(errs))

    root, key_pc = 0, 0
    m = _KEY.match(str(spec["key"]).strip())
    if not m:
        errs.append(f"key '{spec['key']}' is not a note name like A, F#, Bb or Eb3")
    else:
        key_pc = (NOTE_PC[m[1]] + {"#": 1, "b": -1}.get(m[2], 0)) % 12
        root = (int(m[3]) + 1) * 12 + key_pc if m[3] else 50 + (key_pc - 50) % 12     # D3..C#4 by default
    mode = str(spec["mode"]).strip().lower().replace(" ", "_")
    if mode not in MODES:
        errs.append(f"mode '{spec['mode']}' unknown (modes: {', '.join(MODES)})")
    scale = MODES.get(mode, MODES["major"])
    tempo = spec["tempo"]
    if not isinstance(tempo, (int, float)) or isinstance(tempo, bool) or not TEMPO_RANGE[0] <= tempo <= TEMPO_RANGE[1]:
        errs.append(f"tempo {tempo!r} must be a number of BPM in {TEMPO_RANGE[0]}..{TEMPO_RANGE[1]}")

    chords: list[tuple[list[int], int]] = []
    names: list[str] = []
    prog = spec["progression"]
    if not isinstance(prog, list) or not prog:
        errs.append("progression must be a non-empty list of chords, one per bar")
        prog = []
    for i, item in enumerate(prog):
        tok, octave, bars = (item, 0, 1) if isinstance(item, str) else (
            (item.get("chord"), item.get("octave", 0), item.get("bars", 1)) if isinstance(item, dict) else (None, 0, 1))
        parsed = _parse_chord(str(tok).strip(), key_pc, scale) if tok is not None else None
        if parsed is None:
            errs.append(f"progression[{i}] '{tok}': use a chord name (Am, F#m7, Bbmaj7) or a numeral (i, VI, bVII, V7)")
            continue
        if not isinstance(octave, int) or not isinstance(bars, int) or bars < 1:
            errs.append(f"progression[{i}]: 'octave' must be an integer and 'bars' a positive integer")
            continue
        r, ivs = parsed
        off = (r - 12 if r > 6 else r) + 12 * octave     # voice the chord close to the key root
        chords += [([off + iv for iv in ivs], off)] * bars
        names += [_chord_name(key_pc + r, ivs)] * bars

    inst = spec["instruments"] if isinstance(spec["instruments"], dict) else {}
    if not isinstance(spec["instruments"], dict):
        errs.append("instruments must be a dict with pad, bass, pulse and drums")
    for layer, opts in INSTRUMENTS.items():
        v = inst.get(layer)
        if v not in opts:
            errs.append(f"instruments.{layer} {v!r} must be one of: {', '.join(opts)}")
    for k in inst:
        if k not in INSTRUMENTS:
            errs.append(f"instruments.{k}: unknown layer (layers: {', '.join(INSTRUMENTS)})")

    col = spec["colour"] if isinstance(spec["colour"], dict) else {}
    bright, verb = col.get("brightness"), col.get("reverb")
    if not isinstance(bright, (int, float)) or not 0 <= bright <= 1:
        errs.append(f"colour.brightness {bright!r} must be a number in 0..1 (how far energy opens the pad)")
    if not isinstance(verb, (int, float)) or not REVERB_RANGE[0] <= verb <= REVERB_RANGE[1]:
        errs.append(f"colour.reverb {verb!r} must be a decay in seconds, {REVERB_RANGE[0]}..{REVERB_RANGE[1]}")

    sec = spec.get("sections", "auto")
    if sec != "auto" and not (isinstance(sec, list) and all(isinstance(s, dict) and "start" in s and "energy" in s for s in sec)):
        errs.append('sections must be "auto" or a list of {"start": s, "energy": 0..1}')
    ma = spec.get("motif_at")
    if ma is not None and not isinstance(ma, (int, float)):
        errs.append("motif_at must be seconds or null (null = 0.9 s before the end)")
    if errs:
        raise SpecError("; ".join(errs))
    return {
        "root": root, "key": f"{PC_NAME[key_pc]} {mode}", "bpm": float(tempo), "chords": chords, "chord_names": names,
        "pad": inst["pad"], "bass": inst["bass"], "pulse": inst["pulse"], "drums": inst["drums"],
        "pad_bright": float(bright), "reverb": float(verb),
    }


# ---------------------------------------------------------------- the engine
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


def render(spec: dict, duration: float, sections: list[dict] | None = None, seed: int | None = None,
           motif: bool | None = None, motif_at: float | None = None) -> dict[str, np.ndarray]:
    """Render a score spec. `sections` (a resolved energy list) overrides the spec's; seed, motif and
    motif_at default to the spec's values (0, True, 0.9 s before the end)."""
    if isinstance(spec, str):
        raise TypeError(f"bgm.render takes a score spec dict, not a preset name; worked examples are in "
                        f"bgm.EXAMPLES ({', '.join(EXAMPLES)})")
    p = resolve(spec)
    seed = int(spec.get("seed", 0)) if seed is None else seed
    motif = bool(spec.get("motif", True)) if motif is None else motif
    motif_at = spec.get("motif_at") if motif_at is None else motif_at
    if sections is None and isinstance(spec.get("sections"), list):
        sections = spec["sections"]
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
    if p["pad"] == "saw":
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
    style = p["bass"]
    hits = {"roots": [0, 2], "eighths": [i * 0.5 for i in range(8)], "bounce": [0, 1.5, 2, 3.5], "none": []}[style]
    for b in range(nbars):
        t0 = b * bar
        _, br = _chord_at(p, b)
        f = mtof(root - 24 + br)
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
    while kind != "none" and t < duration:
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
            pulse.add(sfx.ui_pop(seed=seed + k, pitch=mtof(note) / 600, intensity=0.6), t, -12 + 6 * e, pan=0.4 * np.cos(k))
        elif kind == "blips" and e > 0.3:
            pulse.add(lp(np.sin(2 * np.pi * mtof(note + 12) * tt(0.12)) * env_exp(int(0.12 * SR), 0.035), 6000), t, -16 + 8 * e, pan=0.5 * np.sin(k * 0.7))
        k += 1
        t += step

    # ---- percussion
    drums = p["drums"]
    nb = int(duration / beat) + 1
    for i in range(nb if drums != "none" else 0):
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
    at = None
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
    out["meta"] = {
        "key": p["key"], "tempo": p["bpm"], "root_midi": root, "chords": p["chord_names"],
        "instruments": {k: p[k] for k in INSTRUMENTS}, "colour": {"brightness": p["pad_bright"], "reverb": p["reverb"]},
        "seed": seed, "motif_at": at, "beat_s": beat, "bar_s": bar,
    }
    return out


def fade_st(x, fin=0.02, fout=0.08):
    x = np.array(x)
    for c in range(x.shape[1]):
        x[:, c] = fade(x[:, c], fin, fout)
    return x


# ---------------------------------------------------------------- CLI
def _options() -> str:
    lines = ["key          note name: A, F#, Bb (tonic placed D3..C#4), or with octave: Eb3",
             f"mode         {', '.join(MODES)}",
             f"tempo        BPM, {TEMPO_RANGE[0]}..{TEMPO_RANGE[1]}",
             "progression  one chord per bar, looped: chord names (Am, F#m7, Bbmaj7, Dsus4) or numerals of the",
             "             mode (i, iv, VI, bVII, V7, viidim); {\"chord\": \"F\", \"octave\": -1, \"bars\": 2} to revoice or hold",
             f"             qualities: {', '.join(q or 'major' for q in QUALITIES)}"]
    for layer, opts in INSTRUMENTS.items():
        lines.append(f"instruments.{layer}")
        lines += [f"  {k:<8} {v}" for k, v in opts.items()]
    lines += [f"colour       brightness 0..1 (how far energy opens the pad), reverb {REVERB_RANGE[0]}..{REVERB_RANGE[1]} s",
              'sections     "auto" (energy per beat from its arc) or [{"start": s, "energy": 0..1}, ...]',
              "motif_at     seconds for the channel motif, or null (0.9 s before the end); motif: false drops it",
              "seed, brief, note   optional: variation seed; free text on what the score should feel like"]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("options")
    sub.add_parser("examples")
    e = sub.add_parser("example")
    e.add_argument("name", choices=list(EXAMPLES))
    c = sub.add_parser("check")
    c.add_argument("cues", help="05_audio/cues.json (or a JSON file holding just the score)")
    a = ap.parse_args()
    if a.cmd == "options":
        print(_options())
    elif a.cmd == "examples":
        for name, s in EXAMPLES.items():
            print(f"{name:<18} {s['key']} {s['mode']}, {s['tempo']} BPM: {s['brief']}")
    elif a.cmd == "example":
        print(json.dumps(EXAMPLES[a.name], indent=1))
    else:
        data = json.loads(Path(a.cues).read_text(encoding="utf-8"))
        spec = data.get("bgm", data)
        try:
            p = resolve(spec)
        except SpecError as err:
            print(f"bgm: {err}", file=sys.stderr)
            return 1
        print(f"{p['key']}, {p['bpm']:g} BPM: {' | '.join(p['chord_names'])}; "
              + ", ".join(f"{k} {p[k]}" for k in INSTRUMENTS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
