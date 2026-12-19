"""cog-audio (cogandcode.audio.build): scaffold and render an episode's SFX, ambience, BGM and master mix.

    cog-audio scaffold <episode_id> [--force]
    cog-audio render <episode_id> [--no-register]

Inputs (episode folder):
  story/storyboard.json            beats (reconciled against audio/voice/words.json when present)
  audio/cues.json                  {"bgm": score_or_library_spec, "sfx": [cue, ...], "ambience": [bed, ...]}
                                   procedural score = {"key", "mode", "tempo", "progression", "instruments", "colour",
                                                       "sections": "auto"|[...], "motif_at"}
                                   library music = {"file": "ytal/...", "bpm": 96, "reveal_t": ...} (sidecar required)
                                   cue = {"name"|"file", "t" | ("beat", "offset"), "seed", "gain_db", "pan", "params"}
  audio/voice/voice.wav            single narrator voice stem (cog-voice generate); absent for wordless pieces
Outputs:
  audio/sfx/sfx.wav, audio/bgm/bgm.wav (+ bgm/stems/*.wav), audio/mix/mix.wav, mix/mix_report.json,
  audio/mix/stems/{voice,sfx}.wav
"""
from __future__ import annotations

import argparse
import copy
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

from cogandcode.audio import bgm, library, masking, sfx
from cogandcode.audio.dsp import Bus, SR, fade, hp, lp, read_wav, rng, write_wav
from cogandcode.audio.mixer import mix
from cogandcode.core.episodes import STAGES, cog_cmd, episode_dir
from cogandcode.core.paths import repo_root

ARC_ENERGY = {"hook": 0.65, "stakes": 0.45, "obstacle": 0.35, "twist": 0.85, "payoff": 0.72, "loop": 0.5}
BGM_SKELETON = {
    "brief": "TODO: one line on what this episode's music should feel like, from story/direction.md",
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
        dur = float(b.get("duration_s", 0.5))
        out.append({**b, "start": start, "end": start + dur})
        t = start + dur
    return out


def _audio_dir(ep_dir: Path) -> Path:
    return ep_dir / STAGES[3]


def _script_dir(ep_dir: Path) -> Path:
    return ep_dir / STAGES[2]


def _load_audio_clip(path: Path, sr: int = SR) -> np.ndarray:
    """Load any licensed WAV/OGG/MP3/FLAC clip as stereo float64 resampled cleanly to SR."""
    data, in_sr = sf.read(str(path), dtype="float64", always_2d=True)
    if data.shape[1] == 1:
        data = np.repeat(data, 2, axis=1)
    elif data.shape[1] > 2:
        data = data[:, :2]
    if in_sr != sr and len(data) > 1:
        n_out = max(1, round(len(data) * sr / in_sr))
        t_in = np.linspace(0.0, 1.0, len(data), endpoint=False)
        t_out = np.linspace(0.0, 1.0, n_out, endpoint=False)
        data = np.column_stack([np.interp(t_out, t_in, data[:, 0]), np.interp(t_out, t_in, data[:, 1])])
    return data


def _procedural_ambience(kind: str, dur: float, seed: int) -> np.ndarray:
    n = max(1, int(round(dur * SR)))
    r = rng(seed)
    noise = r.standard_normal(n)
    k = kind.lower()
    if "cricket" in k or "night" in k:
        bed = hp(lp(noise, 4800), 1200) * 0.015
    elif "bird" in k or "dawn" in k:
        bed = hp(lp(noise, 3200), 400) * 0.018
    else:
        bed = hp(lp(noise, 1400), 140) * 0.025
    return fade(np.column_stack([bed, bed * 0.98]), 0.15, 0.25)


def scaffold(eid: str, force: bool = False) -> Path:
    root = repo_root()
    d = episode_dir(eid, root=root)
    p = _audio_dir(d) / "cues.json"
    if p.exists() and not force:
        raise SystemExit(f"build: {p.relative_to(root)} exists (it may hold a designed score); pass --force to overwrite")
    sb = json.loads((_script_dir(d) / "storyboard.json").read_text(encoding="utf-8"))
    beats = beat_times(sb)
    cues: dict = {"bgm": copy.deepcopy(BGM_SKELETON), "sfx": [], "ambience": []}
    for b in beats:
        if b.get("arc") == "twist" and not any(c.get("name") == "reveal_hit" for c in cues["sfx"]):
            cues["sfx"].append(
                {"name": "reveal_hit", "beat": b["id"], "offset": 0.0, "gain_db": -2, "note": "reveal punctuation"}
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
    todo = sum(c.get("name") == "TODO" for c in cues["sfx"])
    print(
        f"wrote {p.relative_to(root)}: a BGM score skeleton and {len(cues['sfx'])} SFX cue(s), {todo} TODO.\n"
        f"  score: design it from story/direction.md and fill every TODO "
        f"(.venv\\Scripts\\python.exe -m cogandcode.audio.bgm options; worked examples: ... bgm examples)\n"
        f"  sfx: replace every TODO name with a registry name or licensed library file; then cog-audio render {eid}"
    )
    return p


def check_cues(cues: dict, audio_lib_index: dict | None = None) -> dict:
    """Refuse an unfinished cue sheet: TODO SFX names, un-sidecared files, or invalid procedural score."""
    problems = []
    lib_files = {f["path"] for f in (audio_lib_index or {}).get("files", [])}
    for idx, c in enumerate(cues.get("sfx", []), 1):
        if c.get("file"):
            if audio_lib_index is not None and c["file"] not in lib_files:
                problems.append(f"sfx#{idx}: library file '{c['file']}' lacks a valid sidecar in assets/audio/index.json")
        elif c.get("name") == "TODO" or not c.get("name"):
            problems.append(f"sfx#{idx}: SFX cue still TODO")
        elif c["name"] not in sfx.REGISTRY and c["name"] not in ("reveal_hit", "cog_motif"):
            problems.append(f"sfx#{idx}: unknown SFX name '{c['name']}' (check cogandcode.audio.listening list)")

    for idx, a in enumerate(cues.get("ambience") or [], 1):
        if a.get("file") and audio_lib_index is not None and a["file"] not in lib_files:
            problems.append(f"ambience#{idx}: library file '{a['file']}' lacks a valid sidecar in assets/audio/index.json")

    bc = cues.get("bgm")
    if not isinstance(bc, dict):
        problems.append('no "bgm" score')
    elif "file" in bc:
        if audio_lib_index is not None and bc["file"] not in lib_files:
            problems.append(f"bgm library file '{bc['file']}' lacks a valid sidecar in assets/audio/index.json")
    elif "preset" in bc:
        problems.append(
            f"\"bgm\" names the preset '{bc['preset']}'; presets are only worked examples: design this "
            f"episode's own score (.venv\\Scripts\\python.exe -m cogandcode.audio.bgm example <name>)"
        )
    else:
        try:
            bgm.resolve(bc)
        except bgm.SpecError as e:
            problems.append(f"bgm score: {e}")

    if problems:
        raise SystemExit("build: cues.json is not ready: " + "; ".join(problems))
    return bc


def _load_voice_windows(audio_dir: Path) -> tuple[dict[str, dict], Path | None]:
    for cand in (audio_dir / "voice" / "words.json", audio_dir / "voice" / "voice_timeline.json"):
        if not cand.exists():
            continue
        doc = json.loads(cand.read_text(encoding="utf-8"))
        beats_val = doc.get("beats")
        if isinstance(beats_val, dict):
            return {k: v for k, v in beats_val.items()}, cand
        if isinstance(beats_val, list):
            return {str(b["id"]): b for b in beats_val if "id" in b}, cand
        if isinstance(doc.get("segments"), list):
            return (
                {
                    str(s.get("beat") or s.get("id")): {"start": s["start"], "end": s["end"]}
                    for s in doc["segments"]
                    if (s.get("beat") or s.get("id"))
                },
                cand,
            )
        return {}, cand
    return {}, None


def render(eid: str, register: bool = True) -> dict:
    root = repo_root()
    d = episode_dir(eid, root=root)
    audio_dir = _audio_dir(d)
    lib_root = root / "assets" / "audio"
    idx = library.load_index(lib_root) if (lib_root / "index.json").exists() else {"files": [], "unlicensed": []}
    lib_by_path = {f["path"]: f for f in idx.get("files", [])}

    sb = json.loads((_script_dir(d) / "storyboard.json").read_text(encoding="utf-8"))
    beats = beat_times(sb)
    win, timeline_path = _load_voice_windows(audio_dir)
    if win:
        beats = [{**b, "start": float(win[b["id"]]["start"]), "end": float(win[b["id"]]["end"])} if b["id"] in win else b
                 for b in beats]
    by_id = {b["id"]: b for b in beats}

    cues = json.loads((audio_dir / "cues.json").read_text(encoding="utf-8"))
    needs_idx = bool(
        cues.get("bgm", {}).get("file")
        or any(c.get("file") for c in cues.get("sfx", []))
        or any(a.get("file") for a in cues.get("ambience", []))
    )
    bc = check_cues(cues, idx if needs_idx else None)

    voice = audio_dir / "voice" / "voice.wav"
    duration = beats[-1]["end"]
    if voice.exists():
        duration = max(duration, len(read_wav(voice)) / SR)

    used_library_files: list[dict] = []

    bus = Bus(duration)
    for k, c in enumerate(cues.get("sfx", [])):
        t = float(c["t"]) if "t" in c else by_id[c["beat"]]["start"] + float(c.get("offset", 0))
        if c.get("file"):
            rel_lib = c["file"]
            clip = _load_audio_clip(lib_root / rel_lib, SR)
            bus.add(clip, t, float(c.get("gain_db", -6)), pan=float(c.get("pan", 0)))
            if rel_lib in lib_by_path:
                used_library_files.append(lib_by_path[rel_lib])
        else:
            x = sfx.render(c["name"], seed=int(c.get("seed", k)), **c.get("params", {}))
            if c["name"] == "reveal_hit":
                t -= 0.35
            bus.add(x, t, float(c.get("gain_db", -6)), pan=float(c.get("pan", 0)))

    # Optional ambience beds with automatic J-cuts (start 0.5 s early, fade across transitions)
    amb_spec = cues.get("ambience") or []
    if amb_spec:
        amb_plan = library.ambience_cues(amb_spec, duration, idx)
        for j, a_cue in enumerate(amb_plan):
            seg_dur = max(0.2, a_cue["t_end"] - a_cue["t_start"])
            if a_cue["file"] and (lib_root / a_cue["file"]).exists():
                raw = _load_audio_clip(lib_root / a_cue["file"], SR)
                need = int(round(seg_dur * SR))
                reps = max(1, (need // max(len(raw), 1)) + 1)
                bed = np.tile(raw, (reps, 1))[:need]
                if a_cue["file"] in lib_by_path:
                    used_library_files.append(lib_by_path[a_cue["file"]])
            else:
                bed = _procedural_ambience(a_cue["kind"], seg_dur, seed=100 + j)
            bed = fade(bed, a_cue["fade_in"], a_cue["fade_out"])
            src_spec = amb_spec[j] if j < len(amb_spec) else {}
            bus.add(bed, a_cue["t_start"], float(src_spec.get("gain_db", -24)))

    write_wav(audio_dir / "sfx" / "sfx.wav", bus.x)

    sections = bc.get("sections", "auto")
    if sections == "auto":
        sections = [{"start": b["start"], "energy": ARC_ENERGY.get(b.get("arc"), 0.5)} for b in beats]

    if "file" in bc:
        rel_bgm = bc["file"]
        track = _load_audio_clip(lib_root / rel_bgm, SR)
        track_dur = len(track) / SR
        bpm = float(bc.get("bpm") or library.estimate_bpm(track, SR))
        twist = next((b["start"] for b in beats if b.get("arc") == "twist"), duration * 0.5)
        reveal_t = float(bc.get("reveal_t", twist))
        plan = library.bar_cut_plan(bpm, duration, reveal_t, track_dur)
        bgm_bus = Bus(duration)
        seg = track[int(plan["track_in_s"] * SR):]
        stretch = float(plan.get("stretch", 1.0) or 1.0)
        if abs(stretch - 1.0) > 1e-3 and len(seg) > 1:
            # Pitch-preserving tempo stretch via FFmpeg atempo (<= +-4%) so the track hits reveal_t on a downbeat.
            import shutil as _shutil
            import tempfile as _tempfile
            ff = _shutil.which("ffmpeg")
            if ff:
                with _tempfile.TemporaryDirectory() as td:
                    src_p, dst_p = Path(td) / "in.wav", Path(td) / "out.wav"
                    write_wav(src_p, seg)
                    subprocess.run(
                        [ff, "-y", "-v", "error", "-i", str(src_p), "-filter:a", f"atempo={stretch:.5f}", str(dst_p)],
                        check=True,
                    )
                    seg = read_wav(dst_p)
            else:
                new_len = max(1, round(len(seg) / stretch))
                old_x = np.linspace(0.0, 1.0, len(seg))
                new_x = np.linspace(0.0, 1.0, new_len)
                seg = (
                    np.column_stack([np.interp(new_x, old_x, seg[:, ch]) for ch in range(seg.shape[1])]).astype(np.float32)
                    if seg.ndim == 2
                    else np.interp(new_x, old_x, seg).astype(np.float32)
                )
        tiled = np.tile(seg, (plan["loops"], 1))[:max(1, int((plan["t_out"] - plan["t_in"]) * SR))]
        bgm_bus.add(fade(tiled, 0.08, 0.25), plan["t_in"], float(bc.get("gain_db", -16)))
        write_wav(audio_dir / "bgm" / "bgm.wav", bgm_bus.x)
        bgm_meta = {"source": "library", "file": rel_bgm, "plan": plan, "sections": sections}
        if rel_bgm in lib_by_path:
            used_library_files.append(lib_by_path[rel_bgm])
    else:
        stems = bgm.render(bc, duration, sections)
        write_wav(audio_dir / "bgm" / "bgm.wav", stems["mix"])
        for name in ("pad", "bass", "pulse", "perc", "motif"):
            write_wav(audio_dir / "bgm" / "stems" / f"{name}.wav", stems[name])
        bgm_meta = stems["meta"] | {"sections": sections}

    vpath = voice if voice.exists() else None
    report = mix(
        audio_dir / "mix" / "mix.wav",
        audio_dir / "bgm" / "bgm.wav",
        vpath,
        audio_dir / "sfx" / "sfx.wav",
        report=audio_dir / "mix" / "mix_report.json",
        stems_dir=audio_dir / "mix" / "stems",
    )
    report["bgm"] = bgm_meta
    if vpath is None or timeline_path is None:
        report["masking"] = {"skipped": "no voice timeline (wordless?)", "pass": True}
    else:
        report["masking"] = masking.check_files(
            audio_dir / "mix" / "stems" / "voice.wav",
            audio_dir / "mix" / "stems" / "sfx.wav",
            timeline_path,
        )
    report["library_assets"] = sorted({f["path"] for f in used_library_files})
    (audio_dir / "mix" / "mix_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8", newline="\n")

    if register:
        cog = cog_cmd()
        bgm_entry = lib_by_path.get(bc["file"]) if "file" in bc else None
        sfx_uses_lib = any(c.get("file") for c in cues.get("sfx", [])) or any(a.get("file") for a in (cues.get("ambience") or []))
        asset_specs = [
            (
                f"{STAGES[3]}/sfx/sfx.wav",
                "sfx",
                "royalty_free_library" if (sfx_uses_lib and not any(not c.get("file") for c in cues.get("sfx", []))) else "code",
                "mixed procedural + licensed library SFX (see library_assets)" if sfx_uses_lib else "original procedural audio (cogandcode.audio)",
            ),
            (
                f"{STAGES[3]}/bgm/bgm.wav",
                "bgm",
                bgm_entry["origin"] if bgm_entry else "code",
                bgm_entry["licence"] if bgm_entry else "original procedural audio (cogandcode.audio)",
            ),
            (
                f"{STAGES[3]}/mix/mix.wav",
                "mix",
                "code",
                "mastered mix (procedural + licensed library assets; see mix_report.json)" if used_library_files else "original procedural audio (cogandcode.audio)",
            ),
        ]
        for rel, kind, origin, licence in asset_specs:
            subprocess.run(
                [
                    *cog, "asset", "add", str((d / rel).relative_to(root)),
                    "--episode", eid, "--kind", kind,
                    "--origin", origin, "--licence", licence,
                ],
                cwd=root,
                check=True,
            )
        seen_paths: set[str] = set()
        for entry in used_library_files:
            rel_asset = Path("assets/audio") / entry["path"]
            if str(rel_asset) in seen_paths or not (root / rel_asset).exists():
                continue
            seen_paths.add(str(rel_asset))
            subprocess.run(
                [
                    *cog, "asset", "add", str(rel_asset),
                    "--episode", eid, "--kind", "music" if "music" in entry.get("tags", []) else "sfx",
                    "--origin", entry["origin"], "--licence", entry["licence"],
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
    r.add_argument("--no-register", action="store_true")
    a = ap.parse_args()
    if a.cmd == "scaffold":
        scaffold(a.episode, a.force)
        return 0
    rep = render(a.episode, not a.no_register)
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
                "library_assets": rep.get("library_assets", []),
                "pass": ok,
            },
            indent=1,
        )
    )
    for row in mk.get("masked", []):
        print(
            f"MASKED  {row.get('beat', '')} {row['start']:.2f}-{row['end']:.2f} s '{row['word']}': "
            f"speech-band SNR {row['speech_snr_db']} dB, consonants {row['consonant_snr_db']} dB"
        )
    for row in mk.get("crowded", []):
        print(
            f"crowded {row.get('beat', '')} {row['start']:.2f}-{row['end']:.2f} s '{row['word']}': "
            f"speech-band SNR {row['speech_snr_db']} dB"
        )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
