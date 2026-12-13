"""Full sound for a director-engine render, from the procedural kit (cogandcode.audio): one music bed, ambience per
stretch with J-cuts, one SFX per visible action, and the mixer's master (-14 LUFS, <= -1 dBTP, the bed ducked under
the voice). Free and local; the licensed libraries replace the procedural beds in phase 1c.

    .venv\\Scripts\\python.exe render\\v5\\director\\tools\\full_sound.py <episode_dir> --name pilot_v5_r1 [--project DIR]

Reads 04_script/scene_plan.json (its "sound" section, set pieces and acting), the word clock the plan names, the
stand-in voice (04b_animatic/standin/standin.wav) and the acting log of the same name (04b_animatic/acting_log_<name>.jsonl,
written by `direct.mjs log --name <name>`), which gives every footfall and every acting accent.

Writes 04b_animatic/sound_<name>/: sfx.wav (ambience + SFX bed), bgm.wav, mix.wav, stems/, cues.json (every placed
sound, for review) and mix_report.json (the mixer's report plus the per-word masking check against the word clock).
With --project it also copies mix.wav to <project>/assets/temp_mix.wav, the file the built page plays.
"""
import argparse
import json
import shutil
from pathlib import Path

import numpy as np
import soundfile as sf

from cogandcode.audio import bgm, library, masking, sfx
from cogandcode.audio.dsp import SR
from cogandcode.audio.mixer import mix

ap = argparse.ArgumentParser()
ap.add_argument("episode")
ap.add_argument("--name", required=True)
ap.add_argument("--project")
ap.add_argument("--library", default="assets/audio", help="licensed library root (its index.json); procedural fallback where it has no match")
ap.add_argument("--track", help="library path of the music track (default: the nearest tempo to the plan's temp_score)")
ap.add_argument("--reveal", type=float, help="film time of the reveal (a downbeat); default: the plan's swell event")
a = ap.parse_args()
ep = Path(a.episode)
plan = json.loads((ep / "04_script/scene_plan.json").read_text(encoding="utf-8"))
words = json.loads((ep / plan["words"]).read_text(encoding="utf-8"))
SND, DUR = plan.get("sound", {}), plan["duration_s"]
N = int(DUR * SR)
out = ep / "04b_animatic" / f"sound_{a.name}"
(out / "stems").mkdir(parents=True, exist_ok=True)
db = lambda g: 10 ** (g / 20)
R = np.random.default_rng(11)
cues = []
INDEX = library.load_index(Path(a.library))
LIB = Path(a.library)


def load_clip(rel):
    x, sr_ = sf.read(LIB / rel, always_2d=True)
    x = x.mean(1) if x.shape[1] > 1 else x[:, 0]
    if sr_ != SR:
        x = np.interp(np.linspace(0, len(x) - 1, int(len(x) * SR / sr_)), np.arange(len(x)), x)
    return x / max(1e-6, np.abs(x).max())


def place(bus, x, t, gain_db=0.0, pan=0.0, what=""):
    x = np.stack([x, x], 1) if x.ndim == 1 else x
    x = x * db(gain_db) * np.array([min(1, 1 - pan), min(1, 1 + pan)])
    i = int(t * SR)
    if i >= N or i + len(x) <= 0:
        return
    if i < 0:
        x, i = x[-i:], 0
    n = min(len(x), N - i)
    bus[i:i + n] += x[:n]
    if what:
        cues.append({"t": round(t, 3), "what": what, "gain_db": gain_db})


def env(n, a_s=0.8, r_s=0.8):
    e = np.ones(n); fa, fr = min(n // 2, int(a_s * SR)), min(n // 2, int(r_s * SR))
    e[:fa] = np.linspace(0, 1, fa); e[n - fr:] = np.linspace(1, 0, fr)
    return e


# ---------------------------------------------------------------- ambience: procedural beds, each leading its picture by 0.5 s (J-cut)
def birds(dur, seed):
    r = np.random.default_rng(seed); x = np.zeros(int(dur * SR))
    t = r.uniform(0, 0.6)
    while t < dur - 0.4:
        f0, n, d = r.uniform(2600, 4200), r.integers(2, 6), r.uniform(0.05, 0.11)
        for k in range(n):                                       # a phrase of chirps, each a quick FM sweep
            s = int((t + k * d * 1.4) * SR); m = int(d * SR)
            if s + m >= len(x): break
            tt = np.arange(m) / SR
            f = f0 * (1 + 0.35 * np.sin(np.pi * tt / d)) * r.uniform(0.9, 1.1)
            x[s:s + m] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / d) ** 2 * r.uniform(0.3, 1)
        t += r.uniform(0.7, 2.2)
    return x


def crickets(dur, seed):
    r = np.random.default_rng(seed); n = int(dur * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for v in range(3):                                           # three insects, each a 4-5 kHz tone pulsed in trills
        f, rate, ph = r.uniform(4200, 5200), r.uniform(14, 19), r.uniform(0, 1)
        gate = (np.sin(2 * np.pi * rate * tt) > 0.2).astype(float)
        trill = ((tt * r.uniform(0.6, 0.9) + ph) % 1.0 < 0.55).astype(float)
        x += np.sin(2 * np.pi * f * tt) * gate * trill * r.uniform(0.4, 0.8)
    return x


AMB = {  # kind -> list of (generator, gain dB)
    "dawn birds": [(lambda d, s: sfx.render("wind_bed", seed=s, pitch=1.15, intensity=0.25, dur=d), -24), (birds, -27)],
    "day breeze": [(lambda d, s: sfx.render("wind_bed", seed=s, pitch=1.0, intensity=0.35, dur=d), -22), (birds, -33)],
    "night crickets": [(lambda d, s: sfx.render("wind_bed", seed=s, pitch=0.7, intensity=0.3, dur=d), -26), (crickets, -31)],
    "evening breeze": [(lambda d, s: sfx.render("wind_bed", seed=s, pitch=0.9, intensity=0.3, dur=d), -23), (birds, -36)],
}
bed = np.zeros((N, 2))
for i, am in enumerate(library.ambience_cues(SND.get("ambience", []), DUR, INDEX, lead=0.5)):   # every change is a J-cut
    t0, d = am["t_start"], am["t_end"] - am["t_start"] + (0.0 if am["t_end"] >= DUR else 0.0)
    if am["file"]:                                           # a licensed bed, looped to length, one layer
        x = load_clip(am["file"]); x = np.tile(x, int(d * SR / max(1, len(x))) + 1)[:int(d * SR)]
        layers = [(x, -24, 0.0)]
    else:                                                    # the procedural beds
        layers = []
        for j, (gen, g) in enumerate(AMB.get(am["kind"], AMB["day breeze"])):
            x = gen(d, 40 + 7 * i + j); layers.append((x / max(1e-6, np.abs(x).max()), g, -0.25 if j else 0.0))
    for j, (x, g, pan) in enumerate(layers):
        x = x * env(len(x), am["fade_in"], am["fade_out"])
        place(bed, x, t0, g, pan=pan, what=f"ambience {am['kind']}" + (f" [{am['file']}]" if am["file"] else "") if j == 0 else "")

# ---------------------------------------------------------------- footfalls and acting accents, from the acting log
log = ep / "04b_animatic" / f"acting_log_{a.name}.jsonl"
MAIN = {"randall", "rival"}
prev, prevp = {}, {}
GESTURE = {"pick_up": ("rustle", -22), "fist_shake": ("rustle", -21), "point": ("rustle", -26), "cross_arms": ("rustle", -24),
           "slump": ("rustle", -24), "idea": ("rustle", -26), "lantern_up": ("latch_click", -24), "clap": ("wood_knock", -18),
           "gasp": ("rustle", -27), "shrug": ("rustle", -26), "hammer": None, "double_take": ("rustle", -20)}
for line in log.read_text(encoding="utf-8").splitlines():
    L = json.loads(line); who, t = L["id"], L["t"]
    for side in ("L", "R"):
        c = L["feet"][side]["contact"]; k = (who, side)
        if L.get("walking") and k in prev and c and not prev[k]:  # heel strike
            pan = 0.15 if side == "R" else -0.15
            g = -21 if who in MAIN else -27
            place(bed, sfx.render("thud", seed=int(R.integers(9999)), pitch=float(R.uniform(1.5, 1.8)), intensity=0.45, dur=0.16), t, g, pan)
            place(bed, sfx.render("rustle", seed=int(R.integers(9999)), pitch=1.4, intensity=0.3, dur=0.12), t, g - 6, pan)
        prev[k] = c
    now = {pr if isinstance(pr, str) else pr.get("name") or pr.get("preset") for pr in L.get("presets", [])}
    for name in now - prevp.get(who, set()):                 # a gesture's onset, once (a held preset makes no new sound)
        if GESTURE.get(name):
            s_, g = GESTURE[name]
            place(bed, sfx.render(s_, seed=int(R.integers(9999)), intensity=0.6, **({"dur": 0.5} if s_ == "rustle" else {})), t, g, what=f"{who} {name}")
    prevp[who] = now

# ---------------------------------------------------------------- set actions and the plan's sound events
for p in plan.get("set", {}).get("pieces", []):
    if p["type"] == "stake_line":
        for i, it in enumerate(p["items"]):
            if it.get("drop") is not None:
                place(bed, sfx.render("wood_knock", seed=60 + i, pitch=0.8, intensity=0.6), it["drop"] + 0.2, -16 if it.get("near", True) else -24, 0.2, "stake drops")
    for e in p.get("events", []):
        if p["type"] == "house_victorian" and e["how"] == "unbuild":
            place(bed, sfx.render("whoosh_fall", seed=5, pitch=0.7, intensity=0.6, dur=e["t1"] - e["t0"] + 0.3), e["t0"], -17, 0, "the house rewinds")
        if p["type"] == "lantern_post" and e["do"] == "enter":
            for k in range(len(p["items"])):
                place(bed, sfx.render("latch_click", seed=90 + k, pitch=0.9, intensity=0.5), e["t0"] + 0.07 * k, -24, -0.5 + k / 3, "lanterns lit" if k == 0 else "")
        if p["type"] == "road" and e["how"] == "grow":
            place(bed, sfx.render("rustle", seed=31, pitch=0.6, intensity=0.5, dur=e["t1"] - e["t0"]), e["t0"], -26, 0, f"road {p['id']} paves")
PROC = {"hit": ("thud", dict(pitch=0.7, intensity=0.9)), "thud": ("thud", dict(pitch=0.85, intensity=0.7)),
        "pop": ("rustle", dict(pitch=1.1, intensity=0.6, dur=0.4)), "hammer": ("wood_knock", dict(pitch=1.1, intensity=0.7)),
        "rewind": ("whoosh_fall", dict(pitch=0.7, intensity=0.6, dur=1.2))}
events = [e for e in SND.get("events", []) if e["kind"] != "steps"]   # footfalls come from the acting log; "swell" is the bed's energy
for k, c in enumerate(library.place_events(events, INDEX)):          # one cue per plan event, library file first, procedural fallback
    if c["file"]:
        place(bed, load_clip(c["file"]), c["t"], c["gain_db"], c["pan"], f"{c['what']} [{c['file']}]")
    else:
        name, kw = PROC[c["kind"]]
        place(bed, sfx.render(name, seed=71 + k, **kw), c["t"], c["gain_db"], c["pan"], c["what"] if c["kind"] != "hammer" else "")

sf.write(out / "sfx.wav", bed.astype(np.float32), SR, subtype="FLOAT")

# ---------------------------------------------------------------- the music bed (energy by section), no motif: the film loops
score = {"key": "D", "mode": "major", "tempo": 92, "progression": ["D", "G", "Bm", "A"],
         "instruments": {"pad": "saw", "bass": "roots", "pulse": "pizz", "drums": "soft"},
         "colour": {"brightness": 0.5, "reverb": 1.8}, "seed": 7, **SND.get("temp_score", {})}
sections = SND.get("sections") or [{"start": s["t0"], "energy": 0.5} for s in plan["scenes"]]
stems = bgm.render(score, DUR, sections, motif=False)
music = stems["mix"]
tracks = library.find(INDEX, [["music"]], music=True)
if tracks:                                                   # a licensed human-made track, cut on bar lines, the reveal on a downbeat
    reveal = a.reveal or next((e["t"] for e in SND.get("events", []) if e["kind"] == "swell"), DUR * 0.7)
    want = float(score["tempo"])
    tr = next((t for t in tracks if t["path"] == a.track), None) or min(tracks, key=lambda t: min(abs(t.get("bpm", 0) - want * m) for m in (0.5, 1, 2)))
    x, tsr = sf.read(LIB / tr["path"], always_2d=True)
    x = x if x.shape[1] == 2 else np.repeat(x[:, :1], 2, 1)
    bpm = tr.get("bpm") or library.estimate_bpm(x, tsr)
    plan_m = library.bar_cut_plan(bpm, DUR, reveal, len(x) / tsr, first_downbeat=tr.get("first_downbeat", 0.0))
    bar_n = int(round(4 * 60 / bpm * tsr)); x = x[int(plan_m["track_in_s"] * tsr):]
    x = np.concatenate([x[:max(1, (len(x) // bar_n)) * bar_n]] * plan_m["loops"])         # loop by whole bars
    idx_ = np.linspace(0, len(x) - 1, int(len(x) / plan_m["stretch"] * SR / tsr))          # speed change within +-4 %
    x = np.stack([np.interp(idx_, np.arange(len(x)), x[:, c]) for c in range(2)], 1)
    music = np.zeros((N, 2)); seg = x[:int((plan_m["t_out"] - plan_m["t_in"]) * SR)]
    seg = seg * env(len(seg), 0.0 if plan_m["t_in"] == 0 else 0.05, 0.4)[:, None]
    i0 = int(plan_m["t_in"] * SR); music[i0:i0 + len(seg)] = seg[:N - i0]
    stems["meta"] = {"track": tr["path"], "licence": tr["licence"], "bar_cut": plan_m}
sf.write(out / "bgm.wav", music.astype(np.float32), SR, subtype="FLOAT")

# ---------------------------------------------------------------- the stand-in voice, padded to the film, then the master
v, vsr = sf.read(ep / "04b_animatic/standin/standin.wav", always_2d=True)
assert vsr in (SR, 22050, 44100, 16000), vsr
if vsr != SR:
    idx = np.linspace(0, len(v) - 1, int(len(v) * SR / vsr))
    v = np.stack([np.interp(idx, np.arange(len(v)), v[:, c]) for c in range(v.shape[1])], 1)
voice = np.zeros((N, 2)); voice[:min(N, len(v))] = (v if v.shape[1] == 2 else np.repeat(v, 2, 1))[:N]
sf.write(out / "voice.wav", voice.astype(np.float32), SR, subtype="FLOAT")
rep = mix(out / "mix.wav", out / "bgm.wav", out / "voice.wav", out / "sfx.wav", report=out / "mix_report.json", stems_dir=out / "stems")
wl = [{"start": w["s"], "end": w["e"], "word": w["w"], "beat": w.get("beat")} for w in words]
rep["masking"] = masking.summarise(masking.word_masking(sf.read(out / "stems" / "voice.wav", always_2d=True)[0],
                                                        sf.read(out / "stems" / "sfx.wav", always_2d=True)[0], wl), len(wl))
rep["score"] = stems["meta"] | {"sections": sections, "motif": False}
rep["stand_in_voice"] = "04b_animatic/standin/standin.wav (Windows speech, never published)"
(out / "mix_report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8", newline="\n")
(out / "cues.json").write_text(json.dumps(sorted(cues, key=lambda c: c["t"]), indent=1), encoding="utf-8", newline="\n")
if a.project:
    shutil.copyfile(out / "mix.wav", Path(a.project) / "assets" / "temp_mix.wav")
m = rep["master"]
print(f"sound -> {out}: {m['final']['I']} LUFS, TP {m['final']['TP']} dBTP, master pass {m['pass']}, "
      f"duck {rep.get('ducking', {}).get('median_db', rep.get('ducking'))}, masking pass {rep['masking'].get('pass')}, aac pass {rep['stereo']['pass']}, {len(cues)} cues")
