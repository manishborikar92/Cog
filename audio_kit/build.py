r"""audio_kit.build: render an episode's SFX track, BGM and master mix (stage 5, Claude Code only).

    .venv\Scripts\python.exe -m audio_kit.build scaffold <episode_id>     # write 05_audio/cues.json from the storyboard
    .venv\Scripts\python.exe -m audio_kit.build render <episode_id> [--stand-in-voice] [--no-register]

Inputs (episode folder):
  04_script/storyboard.json      beats (start_s from the voice timeline, else cumulative duration_s)
  05_audio/cues.json             {"bgm": {"preset", "sections": "auto"|[...], "motif_at"}, "sfx": [cue, ...]}
                                 cue = {"name", "t" | ("beat", "offset"), "seed", "gain_db", "pan", "params"}
                                 For reveal_hit, t is the impact time (the swell starts 0.35 s before).
  05_audio/voice/voice.wav       assembled voice stem (elevenlabs_cli.py cast); absent for wordless pieces
Outputs:
  05_audio/sfx/sfx.wav, 05_audio/bgm/bgm.wav (+ bgm/stems/*.wav), 05_audio/mix/mix.wav, mix/mix_report.json
  --stand-in-voice writes 05_audio/voice/standin.wav (procedural babble on the beat timings) and mixes it
  as the voice: for animatics and tests only, never for delivery (the report marks it).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from audio_kit import bgm, sfx, standin  # noqa: E402
from audio_kit.dsp import Bus, read_wav, SR, write_wav  # noqa: E402
from audio_kit.mixer import mix  # noqa: E402

ARC_ENERGY = {"hook": 0.6, "stakes": 0.45, "obstacle": 0.35, "twist": 0.85, "payoff": 0.7, "loop": 0.5}
FAMILY_PRESET = {v["family"]: k for k, v in bgm.PRESETS.items()}
COG = [sys.executable, str(ROOT / "scripts" / "cog.py")]


def episode_folder(eid: str) -> Path:
    p = subprocess.run([*COG, "--json", "episode", "status", eid], capture_output=True, text=True, cwd=ROOT)
    if p.returncode:
        raise SystemExit(f"build: unknown episode {eid}: {p.stderr.strip()}")
    return ROOT / json.loads(p.stdout)["episode"]["folder_path"]


def beat_times(storyboard: dict) -> list[dict]:
    t = 0.0
    out = []
    for b in storyboard["beats"]:
        start = b.get("start_s")
        start = float(start) if start is not None else t
        out.append({**b, "start": start, "end": start + float(b["duration_s"])})
        t = start + float(b["duration_s"])
    return out


def scaffold(eid: str) -> Path:
    d = episode_folder(eid)
    sb = json.loads((d / "04_script" / "storyboard.json").read_text(encoding="utf-8"))
    beats = beat_times(sb)
    fam = next((b.get("family_hint") for b in beats if b.get("family_hint")), "illustrated-diorama")
    cues = {"bgm": {"preset": FAMILY_PRESET.get(fam, "diorama_night"), "sections": "auto", "motif_at": None},
            "sfx": []}
    for b in beats:
        if b.get("arc") == "twist" and not any(c["name"] == "reveal_hit" for c in cues["sfx"]):
            cues["sfx"].append({"name": "reveal_hit", "beat": b["id"], "offset": 0.0, "gain_db": -2,
                                "note": "gear-iris at the twist"})
        names = [s for s in b.get("sfx", [])
                 if not ("motif" in s.lower() or ("reveal" in s.lower() and b.get("arc") == "twist"))]
        for i, s in enumerate(names):                   # the BGM carries the motif; reveal_hit is added above
            known = s.strip() in sfx.REGISTRY           # a storyboard that already names a registry sound keeps it
            offset = round(i * float(b.get("duration_s", 0)) / max(len(names), 1), 2)  # spread a beat's cues
            cues["sfx"].append({"name": s.strip() if known else "TODO", "beat": b["id"], "offset": offset,
                                "gain_db": -6, "note": f"from storyboard: {s}"})
    p = d / "05_audio" / "cues.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cues, indent=1), encoding="utf-8", newline="\n")
    todo = sum(c["name"] == "TODO" for c in cues["sfx"])
    print(f"wrote {p.relative_to(ROOT)}: {len(cues['sfx'])} cue(s), {todo} TODO. Replace every TODO name with a "
          f"registry name (python -m audio_kit.listening list), tune offsets to the picture, then render")
    return p


def render(eid: str, stand_in: bool = False, register: bool = True) -> dict:
    d = episode_folder(eid)
    sb = json.loads((d / "04_script" / "storyboard.json").read_text(encoding="utf-8"))
    beats = beat_times(sb)
    vt = d / "05_audio" / "voice" / "voice_timeline.json"
    if vt.exists() and not stand_in:                    # the real voice clock wins over planned durations
        win = json.loads(vt.read_text(encoding="utf-8"))["beats"]
        beats = [{**b, "start": win[b["id"]]["start"], "end": win[b["id"]]["end"]} if b["id"] in win else b
                 for b in beats]
    by_id = {b["id"]: b for b in beats}
    cues = json.loads((d / "05_audio" / "cues.json").read_text(encoding="utf-8"))
    todo = [c for c in cues["sfx"] if c["name"] == "TODO"]
    if todo:
        raise SystemExit(f"build: {len(todo)} cue(s) still TODO in cues.json")
    voice = d / "05_audio" / "voice" / "voice.wav"
    duration = beats[-1]["end"]
    if voice.exists() and not stand_in:
        duration = max(duration, len(read_wav(voice)) / SR)
    # ---- SFX
    bus = Bus(duration)
    for k, c in enumerate(cues["sfx"]):
        t = float(c["t"]) if "t" in c else by_id[c["beat"]]["start"] + float(c.get("offset", 0))
        x = sfx.render(c["name"], seed=int(c.get("seed", k)), **c.get("params", {}))
        if c["name"] == "reveal_hit":
            t -= 0.35
        bus.add(x, t, float(c.get("gain_db", -6)), pan=float(c.get("pan", 0)))
    write_wav(d / "05_audio" / "sfx" / "sfx.wav", bus.x)
    # ---- BGM
    bc = cues["bgm"]
    sections = bc.get("sections", "auto")
    if sections == "auto":
        sections = [{"start": b["start"], "energy": ARC_ENERGY.get(b.get("arc"), 0.5)} for b in beats]
    stems = bgm.render(bc["preset"], duration, sections, seed=int(bc.get("seed", 0)),
                       motif=bc.get("motif", True), motif_at=bc.get("motif_at"))
    write_wav(d / "05_audio" / "bgm" / "bgm.wav", stems["mix"])
    for name in ("pad", "bass", "pulse", "perc", "motif"):
        write_wav(d / "05_audio" / "bgm" / "stems" / f"{name}.wav", stems[name])
    # ---- voice
    vpath = None
    if stand_in:
        lines = [(b["start"] + 0.05, b["end"] - 0.15) for b in beats if b.get("speaker") not in (None, "NONE")
                 and b.get("text")]
        vpath = d / "05_audio" / "voice" / "standin.wav"
        write_wav(vpath, standin.babble(lines, seed=1, total=duration))
    elif voice.exists():
        vpath = voice
    # ---- mix
    report = mix(d / "05_audio" / "mix" / "mix.wav", d / "05_audio" / "bgm" / "bgm.wav", vpath,
                 d / "05_audio" / "sfx" / "sfx.wav", report=d / "05_audio" / "mix" / "mix_report.json")
    report["stand_in_voice"] = stand_in
    report["bgm"] = stems["meta"] | {"sections": sections}
    (d / "05_audio" / "mix" / "mix_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8",
                                                            newline="\n")
    if register and not stand_in:
        for rel, kind in (("05_audio/sfx/sfx.wav", "sfx"), ("05_audio/bgm/bgm.wav", "bgm"),
                          ("05_audio/mix/mix.wav", "mix")):
            subprocess.run([*COG, "asset", "add", str((d / rel).relative_to(ROOT)), "--episode", eid, "--kind", kind,
                            "--origin", "code", "--licence", "original procedural audio (audio_kit)"],
                           cwd=ROOT, check=True)
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scaffold")
    s.add_argument("episode")
    r = sub.add_parser("render")
    r.add_argument("episode")
    r.add_argument("--stand-in-voice", action="store_true")
    r.add_argument("--no-register", action="store_true")
    a = ap.parse_args()
    if a.cmd == "scaffold":
        scaffold(a.episode)
        return 0
    rep = render(a.episode, a.stand_in_voice, not a.no_register)
    m = rep["master"]["final"]
    print(json.dumps({"I": m["I"], "TP": m["TP"], "pass": rep["master"]["pass"],
                      "ducking": rep.get("ducking"), "stand_in_voice": rep["stand_in_voice"]}, indent=1))
    return 0 if rep["master"]["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
