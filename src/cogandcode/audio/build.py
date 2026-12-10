r"""cogandcode.audio.build: render an episode's SFX track, BGM and master mix (stage 5, Claude Code only).

    .venv\Scripts\python.exe -m cogandcode.audio.build scaffold <episode_id> [--force]
    .venv\Scripts\python.exe -m cogandcode.audio.build render <episode_id> [--stand-in-voice] [--no-register]

Inputs (episode folder):
  04_script/storyboard.json      beats (start_s from the voice timeline, else cumulative duration_s)
  05_audio/cues.json             {"bgm": score, "sfx": [cue, ...]}
                                 score = the episode's own BGM spec, designed from 04_script/direction.md:
                                 {"key", "mode", "tempo", "progression", "instruments", "colour",
                                  "sections": "auto"|[...], "motif_at"} (see cogandcode.audio.bgm; no default)
                                 cue = {"name", "t" | ("beat", "offset"), "seed", "gain_db", "pan", "params"}
                                 For reveal_hit, t is the impact time (the swell starts 0.35 s before).
  05_audio/voice/voice.wav       assembled voice stem (cog-voice cast); absent for wordless pieces
Outputs:
  05_audio/sfx/sfx.wav, 05_audio/bgm/bgm.wav (+ bgm/stems/*.wav), 05_audio/mix/mix.wav, mix/mix_report.json,
  05_audio/mix/stems/{voice,sfx}.wav (the mix-level stems the per-word masking check reads)
Checks (in mix_report.json; render exits non-zero if any fails): the master (-14 LUFS, <= -1 dBTP), the stereo
width / AAC probe (>= 340 kbps at 384k), and per-word masking (no SFX masks a spoken word; cogandcode.audio.masking,
the same check QA runs at stage 8).
  --stand-in-voice writes 05_audio/voice/standin.wav (procedural babble on the beat timings) and mixes it
  as the voice: for animatics and tests only, never for delivery (the report marks it).
"""
from __future__ import annotations

import argparse
import copy
import json
import subprocess
import sys
from pathlib import Path

from cogandcode.audio import bgm, masking, sfx, standin
from cogandcode.audio.dsp import Bus, SR, read_wav, write_wav
from cogandcode.audio.mixer import mix
from cogandcode.core.episodes import cog_cmd, episode_dir
from cogandcode.core.paths import repo_root

ARC_ENERGY = {"hook": 0.6, "stakes": 0.45, "obstacle": 0.35, "twist": 0.85, "payoff": 0.7, "loop": 0.5}
BGM_SKELETON = {
    "brief": "TODO: one line on what this episode's music should feel like, from 04_script/direction.md",
    "key": "TODO: tonic, e.g. F#",
    "mode": "TODO: major | minor | dorian | phrygian | lydian | mixolydian | harmonic_minor",
    "tempo": "TODO: BPM 50..180",
    "progression": ["TODO: one chord per bar, e.g. i, VI, III, VII or Am, F, C, G"],
    "instruments": {
        "pad": "TODO: saw | none",
        "bass": "TODO: roots | eighths | bounce | none",
        "pulse": "TODO: arp | ticks | pizz | bloops | blips | none",
        "drums": "TODO: soft | tight | knock | none",
    },
    "colour": {"brightness": "TODO: 0..1", "reverb": "TODO: decay s, 0.3..4"},
    "sections": "auto",
    "motif_at": None,
    "seed": 0,
}


def beat_times(storyboard: dict) -> list[dict]:
    t = 0.0
    out = []
    for b in storyboard["beats"]:
        start = b.get("start_s")
        start = float(start) if start is not None else t
        out.append({**b, "start": start, "end": start + float(b["duration_s"])})
        t = start + float(b["duration_s"])
    return out


def scaffold(eid: str, force: bool = False) -> Path:
    root = repo_root()
    d = episode_dir(eid, root=root)
    p = d / "05_audio" / "cues.json"
    if p.exists() and not force:
        raise SystemExit(f"build: {p.relative_to(root)} exists (it may hold a designed score); pass --force to overwrite")
    sb = json.loads((d / "04_script" / "storyboard.json").read_text(encoding="utf-8"))
    beats = beat_times(sb)
    cues = {"bgm": copy.deepcopy(BGM_SKELETON), "sfx": []}
    for b in beats:
        if b.get("arc") == "twist" and not any(c["name"] == "reveal_hit" for c in cues["sfx"]):
            cues["sfx"].append(
                {"name": "reveal_hit", "beat": b["id"], "offset": 0.0, "gain_db": -2, "note": "gear-iris at the twist"}
            )
        names = [
            s
            for s in b.get("sfx", [])
            if not ("motif" in s.lower() or ("reveal" in s.lower() and b.get("arc") == "twist"))
        ]
        for i, s in enumerate(names):
            known = s.strip() in sfx.REGISTRY
            offset = round(i * float(b.get("duration_s", 0)) / max(len(names), 1), 2)
            cues["sfx"].append(
                {
                    "name": s.strip() if known else "TODO",
                    "beat": b["id"],
                    "offset": offset,
                    "gain_db": -6,
                    "note": f"from storyboard: {s}",
                }
            )
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cues, indent=1), encoding="utf-8", newline="\n")
    todo = sum(c["name"] == "TODO" for c in cues["sfx"])
    print(
        f"wrote {p.relative_to(root)}: a BGM score skeleton and {len(cues['sfx'])} SFX cue(s), {todo} TODO.\n"
        f"  score: design it from 04_script/direction.md and fill every TODO "
        f"(.venv\\Scripts\\python.exe -m cogandcode.audio.bgm options; worked examples: ... bgm examples)\n"
        f"  sfx: replace every TODO name with a registry name "
        f"(.venv\\Scripts\\python.exe -m cogandcode.audio.listening list) and tune offsets to the picture; then render"
    )
    return p


def check_cues(cues: dict) -> dict:
    """Refuse an unfinished cue sheet: TODO SFX names, a TODO or invalid score, or a legacy preset name.
    Returns the BGM score."""
    problems = []
    todo = [c for c in cues.get("sfx", []) if c["name"] == "TODO"]
    if todo:
        problems.append(f"{len(todo)} SFX cue(s) still TODO")
    bc = cues.get("bgm")
    if not isinstance(bc, dict):
        problems.append('no "bgm" score')
    elif "preset" in bc:
        problems.append(
            f"\"bgm\" names the preset '{bc['preset']}'; presets are only worked examples now: design this "
            f"episode's own score (to study one: .venv\\Scripts\\python.exe -m cogandcode.audio.bgm example <name>)"
        )
    else:
        try:
            bgm.resolve(bc)
        except bgm.SpecError as e:
            problems.append(f"bgm score: {e}")
    if problems:
        raise SystemExit("build: cues.json is not ready: " + "; ".join(problems))
    return bc


def render(eid: str, stand_in: bool = False, register: bool = True) -> dict:
    root = repo_root()
    d = episode_dir(eid, root=root)
    sb = json.loads((d / "04_script" / "storyboard.json").read_text(encoding="utf-8"))
    beats = beat_times(sb)
    vt = d / "05_audio" / "voice" / "voice_timeline.json"
    if vt.exists() and not stand_in:
        win = json.loads(vt.read_text(encoding="utf-8"))["beats"]
        beats = [{**b, "start": win[b["id"]]["start"], "end": win[b["id"]]["end"]} if b["id"] in win else b for b in beats]
    by_id = {b["id"]: b for b in beats}
    cues = json.loads((d / "05_audio" / "cues.json").read_text(encoding="utf-8"))
    bc = check_cues(cues)
    voice = d / "05_audio" / "voice" / "voice.wav"
    duration = beats[-1]["end"]
    if voice.exists() and not stand_in:
        duration = max(duration, len(read_wav(voice)) / SR)

    bus = Bus(duration)
    for k, c in enumerate(cues["sfx"]):
        t = float(c["t"]) if "t" in c else by_id[c["beat"]]["start"] + float(c.get("offset", 0))
        x = sfx.render(c["name"], seed=int(c.get("seed", k)), **c.get("params", {}))
        if c["name"] == "reveal_hit":
            t -= 0.35
        bus.add(x, t, float(c.get("gain_db", -6)), pan=float(c.get("pan", 0)))
    write_wav(d / "05_audio" / "sfx" / "sfx.wav", bus.x)

    sections = bc.get("sections", "auto")
    if sections == "auto":
        sections = [{"start": b["start"], "energy": ARC_ENERGY.get(b.get("arc"), 0.5)} for b in beats]
    stems = bgm.render(bc, duration, sections)
    write_wav(d / "05_audio" / "bgm" / "bgm.wav", stems["mix"])
    for name in ("pad", "bass", "pulse", "perc", "motif"):
        write_wav(d / "05_audio" / "bgm" / "stems" / f"{name}.wav", stems[name])

    vpath = None
    if stand_in:
        lines = [
            (b["start"] + 0.05, b["end"] - 0.15)
            for b in beats
            if b.get("speaker") not in (None, "NONE") and b.get("text")
        ]
        vpath = d / "05_audio" / "voice" / "standin.wav"
        write_wav(vpath, standin.babble(lines, seed=1, total=duration))
    elif voice.exists():
        vpath = voice

    report = mix(
        d / "05_audio" / "mix" / "mix.wav",
        d / "05_audio" / "bgm" / "bgm.wav",
        vpath,
        d / "05_audio" / "sfx" / "sfx.wav",
        report=d / "05_audio" / "mix" / "mix_report.json",
        stems_dir=d / "05_audio" / "mix" / "stems",
    )
    report["stand_in_voice"] = stand_in
    report["bgm"] = stems["meta"] | {"sections": sections}
    if stand_in or vpath is None or not vt.exists():
        report["masking"] = {"skipped": "stand-in voice" if stand_in else "no voice timeline (wordless?)", "pass": True}
    else:
        report["masking"] = masking.check_files(
            d / "05_audio" / "mix" / "stems" / "voice.wav", d / "05_audio" / "mix" / "stems" / "sfx.wav", vt
        )
    (d / "05_audio" / "mix" / "mix_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8", newline="\n")
    if register and not stand_in:
        cog = cog_cmd()
        for rel, kind in (("05_audio/sfx/sfx.wav", "sfx"), ("05_audio/bgm/bgm.wav", "bgm"), ("05_audio/mix/mix.wav", "mix")):
            subprocess.run(
                [
                    *cog,
                    "asset",
                    "add",
                    str((d / rel).relative_to(root)),
                    "--episode",
                    eid,
                    "--kind",
                    kind,
                    "--origin",
                    "code",
                    "--licence",
                    "original procedural audio (cogandcode.audio)",
                ],
                cwd=root,
                check=True,
            )
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scaffold")
    s.add_argument("episode")
    s.add_argument("--force", action="store_true", help="overwrite an existing cues.json")
    r = sub.add_parser("render")
    r.add_argument("episode")
    r.add_argument("--stand-in-voice", action="store_true")
    r.add_argument("--no-register", action="store_true")
    a = ap.parse_args()
    if a.cmd == "scaffold":
        scaffold(a.episode, a.force)
        return 0
    rep = render(a.episode, a.stand_in_voice, not a.no_register)
    m, st, mk = rep["master"]["final"], rep["stereo"], rep["masking"]
    ok = rep["master"]["pass"] and st["pass"] and mk["pass"]
    print(
        json.dumps(
            {
                "I": m["I"],
                "TP": m["TP"],
                "master_pass": rep["master"]["pass"],
                "ducking": rep.get("ducking"),
                "stereo": {k: st[k] for k in ("master", "aac_probe_kbps", "aac_floor_kbps", "pass")},
                "masking": {k: mk.get(k) for k in ("words_with_sfx", "min_speech_snr_db", "skipped", "pass") if k in mk},
                "stand_in_voice": rep["stand_in_voice"],
                "pass": ok,
            },
            indent=1,
        )
    )
    for r in mk.get("masked", []):
        print(f"MASKED  {r['beat']} {r['start']:.2f}-{r['end']:.2f} s '{r['word']}': speech-band SNR "
              f"{r['speech_snr_db']} dB, consonants {r['consonant_snr_db']} dB; move, trim or pan the SFX under it")
    for r in mk.get("crowded", []):
        print(f"crowded {r['beat']} {r['start']:.2f}-{r['end']:.2f} s '{r['word']}': speech-band SNR {r['speech_snr_db']} dB")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
