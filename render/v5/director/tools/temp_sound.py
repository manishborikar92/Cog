"""Temp sound for an animatic: the stand-in voice, a procedural music bed, ambience per scene and the plan's key SFX,
all local and free. The plan drives it (episodes/<id>/04_script/scene_plan.json, its "sound" section and set pieces).
Temp only: the real mix is stage 5.

    .venv\\Scripts\\python.exe render\\v5\\director\\tools\\temp_sound.py <episode_dir> <project_dir>

Writes <project_dir>/assets/temp_mix.wav. The stand-in voice is 04b_animatic/standin/standin.wav; when it is missing it
is joined from the beat files (B01.wav ...), each placed at its beat's start plus "lead_s" (beats.json, default 0.15 s).
"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

from cogandcode.audio import bgm, sfx
from cogandcode.audio.dsp import SR

ep, project = Path(sys.argv[1]), Path(sys.argv[2])
plan = json.loads((ep / "04_script/scene_plan.json").read_text(encoding="utf-8"))
words = json.loads((ep / plan["words"]).read_text(encoding="utf-8"))
SND = plan.get("sound", {})
DUR = plan["duration_s"]
N = int(DUR * SR)
db = lambda g: 10 ** (g / 20)


def stereo(x):
    return np.stack([x, x], 1) if x.ndim == 1 else x


def resample(x, sr):
    if sr == SR:
        return x
    idx = np.linspace(0, len(x) - 1, int(len(x) * SR / sr))
    return np.stack([np.interp(idx, np.arange(len(x)), x[:, c]) for c in range(x.shape[1])], 1)


def place(bus, x, t, gain_db=0.0, pan=0.0):
    x = stereo(x) * db(gain_db)
    x = x * np.array([min(1, 1 - pan), min(1, 1 + pan)])
    i = int(t * SR)
    if i >= N or i + len(x) <= 0:
        return
    if i < 0:
        x, i = x[-i:], 0
    n = min(len(x), N - i)
    bus[i:i + n] += x[:n]


# ---------------------------------------------------------------- the stand-in voice
sd = ep / "04b_animatic/standin"
joined = sd / "standin.wav"
if not joined.exists():
    beats = json.loads((sd / "beats.json").read_text(encoding="utf-8"))
    track, t = np.zeros((N, 2)), 0.0
    for b in beats:
        x, sr = sf.read(sd / f"{b['id']}.wav", always_2d=True)
        place(track, resample(stereo(x[:, 0]) if x.shape[1] == 1 else x, sr), t + b.get("lead_s", 0.15))
        t += b["dur"]
    sf.write(joined, track.astype(np.float32), SR, subtype="PCM_16")
v, vsr = sf.read(joined, always_2d=True)
v = resample(v, vsr)
voice = np.zeros((N, 2))
voice[:min(N, len(v))] = stereo(v[:N, 0] if v.shape[1] == 1 else v[:N])
voice *= 0.8 / max(1e-6, np.abs(voice).max())

# ---------------------------------------------------------------- the music bed, energy by section, ducked 8 dB under the voice
score = {"key": "D", "mode": "major", "tempo": 92, "progression": ["D", "G", "Bm", "A"],
         "instruments": {"pad": "saw", "bass": "roots", "pulse": "pizz", "drums": "soft"},
         "colour": {"brightness": 0.5, "reverb": 1.8}, "seed": 7, **SND.get("temp_score", {})}
sections = SND.get("sections") or [{"start": s["t0"], "energy": 0.5} for s in plan["scenes"]]
music = stereo(bgm.render({**score, "sections": sections}, DUR)["mix"])[:N]
music = np.pad(music, ((0, N - len(music)), (0, 0)))
music *= 0.5 / max(1e-6, np.abs(music).max())
act = np.zeros(N)
for w in words:
    act[int(max(0, w["s"] - 0.05) * SR):int(min(DUR, w["e"] + 0.1) * SR)] = 1
k = np.ones(int(0.3 * SR)) / int(0.3 * SR)
duck = 1 - (1 - db(-8)) * np.clip(np.convolve(act, k, "same") * 1.6, 0, 1)
music *= duck[:, None]

# ---------------------------------------------------------------- ambience per stretch, each leading its picture by 0.5 s (a J-cut)
amb = np.zeros((N, 2))
AMB = {"dawn birds": (1.15, 0.3), "day breeze": (1.0, 0.35), "night crickets": (0.7, 0.35), "evening breeze": (0.9, 0.3),
       "rain": (1.3, 0.5), "wind": (0.85, 0.45)}
for i, a in enumerate(SND.get("ambience", [])):
    pitch, inten = AMB.get(a["kind"], (1.0, 0.3))
    seg = stereo(sfx.render("wind_bed", seed=40 + i, pitch=pitch, intensity=inten, dur=a["t1"] - a["t0"] + 1.0))
    fade = np.ones(len(seg)); f = int(0.8 * SR); fade[:f] = np.linspace(0, 1, f); fade[-f:] = np.linspace(1, 0, f)
    place(amb, seg * fade[:, None], max(0, a["t0"] - 0.5), -20)

# ---------------------------------------------------------------- key SFX: from the set's events and the plan's sound events
fx = np.zeros((N, 2))
for p in plan.get("set", {}).get("pieces", []):
    if p["type"] == "stake_line":
        for i, it in enumerate(p["items"]):
            if it.get("drop") is not None:
                near = it.get("near", True)
                place(fx, sfx.render("wood_knock", seed=60 + i, pitch=0.8, intensity=0.6), it["drop"] + 0.2, -16 if near else -24, pan=0.2)
R = np.random.default_rng(5)
for e in SND.get("events", []):
    t, kind = e["t"], e["kind"]
    if kind == "hit":
        place(fx, sfx.render("thud", seed=71, pitch=0.7, intensity=0.9), t, -8)
    elif kind == "thud":
        place(fx, sfx.render("thud", seed=73, pitch=0.9, intensity=0.6), t, -14)
    elif kind == "pop":
        place(fx, sfx.render("ui_pop", seed=72, pitch=0.8), t, -10)
    elif kind == "hammer":                                  # fast, scattered knocks (a time-lapse of work)
        tt = t
        while tt < e["until"]:
            place(fx, sfx.render("wood_knock", seed=int(R.integers(1000)), pitch=float(R.uniform(0.9, 1.4)), intensity=0.7), tt, -14, pan=float(R.uniform(-0.6, 0.6)))
            tt += float(R.uniform(0.09, 0.2))
    elif kind == "steps":                                   # footsteps (they bridge a cut on an action)
        tt, j = t, 0
        while tt < e["until"]:
            place(fx, sfx.render("thud", seed=80 + j, pitch=1.6, intensity=0.5, dur=0.18), tt, -18, pan=-0.15 if j % 2 else 0.15)
            tt += 0.4; j += 1
    elif kind == "swell":
        pass                                                # the bed swells instead (sections); never a riser SFX

mix = voice + music + amb + fx
mix *= 0.89 / max(1e-6, np.abs(mix).max())
out = project / "assets/temp_mix.wav"
out.parent.mkdir(parents=True, exist_ok=True)
sf.write(out, mix.astype(np.float32), SR, subtype="PCM_16")
print("temp sound:", out, f"{len(mix) / SR:.2f} s")
