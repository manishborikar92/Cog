r"""cogandcode.qa.run_qa: the automated QA suite for stage 8 (Claude Code only). Writes 08_qa/checks.json.

    cog-qa --episode <id> [--skip-hf]
    cog-qa --file final.mp4 [--scenes DIR] [--words-ref voice_timeline.json]
           [--target S | --exempt-duration] [--out checks.json] [--skip-hf]
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from cogandcode.core.db import connect
from cogandcode.core.episodes import episode_status
from cogandcode.core.hyperframes import cli_cmd, find_cli
from cogandcode.core.paths import repo_root
from cogandcode.qa.check_spec import check as spec_check, probe

SYNC_TOL_S = 0.04
BLACK = "blackdetect=d=0.2:pix_th=0.02:pic_th=0.98"
FREEZE = "freezedetect=n=0.002:d=1.5"
SILENCE = "silencedetect=noise=-55dB:d=0.5"
MEDIA_EXT = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif", ".mp4", ".webm", ".mov",
    ".mp3", ".wav", ".ogg", ".m4a", ".aac", ".flac", ".lottie",
}
TEXT_EXT = {".html", ".htm", ".css", ".js", ".mjs", ".json", ".svg"}
REMOTE = [
    re.compile(r"""(?:src|href|data-src|poster|xlink:href)\s*=\s*["']\s*(?:https?:)?//""", re.I),
    re.compile(r"""url\(\s*["']?\s*(?:https?:)?//""", re.I),
    re.compile(r"""(?:import\s*(?:[^"']*from\s*)?|import\s*\()\s*["']\s*(?:https?:)?//""", re.I),
    re.compile(r"""\bfetch\s*\(""", re.I),
    re.compile(r"""new\s+(?:Image|Audio)\s*\(\s*["']\s*(?:https?:)?//""", re.I),
]
CATEGORY = {
    "loudness": "loudness",
    "true peak": "loudness",
    "duration range": "duration",
    "duration vs target": "duration",
}


def ffmpeg_log(args: list[str]) -> str:
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", *args, "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return p.stderr


def dead_frames(path: Path) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    log = ffmpeg_log(["-i", str(path), "-map", "0:v:0", "-vf", f"{BLACK},{FREEZE}"])
    black = [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log)]
    fs = [float(x) for x in re.findall(r"lavfi\.freezedetect\.freeze_start: ([\d.]+)", log)]
    fd = [float(x) for x in re.findall(r"lavfi\.freezedetect\.freeze_duration: ([\d.]+)", log)]
    freezes = list(zip(fs, fd))
    if len(fs) > len(fd):
        freezes.append((fs[-1], float(probe(path)["format"]["duration"]) - fs[-1]))
    return black, freezes


def silences(path: Path) -> list[tuple[float, float]]:
    log = ffmpeg_log(["-i", str(path), "-map", "0:a:0", "-af", SILENCE])
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    dur = float(probe(path)["format"]["duration"])
    return [(s, ends[i] if i < len(ends) else dur) for i, s in enumerate(starts)]


def frame_gray(path: Path, t: float) -> np.ndarray:
    p = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            f"{max(t, 0):.3f}",
            "-i",
            str(path),
            "-frames:v",
            "1",
            "-vf",
            "scale=108:192,format=gray",
            "-f",
            "rawvideo",
            "-",
        ],
        capture_output=True,
    )
    return np.frombuffer(p.stdout, dtype=np.uint8).astype(np.float32)


def read_cc_data(scenes: Path) -> dict | None:
    f = scenes / "data" / "timeline.js"
    if not f.exists():
        return None
    s = f.read_text(encoding="utf-8")
    m = re.search(r"window\.CC_DATA\s*=\s*(\{.*\})\s*;?\s*$", s, re.S)
    return json.loads(m.group(1)) if m else None


def ref_words(path: Path) -> list[dict]:
    v = json.loads(path.read_text(encoding="utf-8"))
    if "segments" in v:
        return [w for s in v["segments"] for w in s["words"]]
    return v.get("words", [])


def scene_files(scenes: Path):
    for p in scenes.rglob("*"):
        rel = p.relative_to(scenes).parts
        if p.is_file() and rel[0] not in ("kit", ".hyperframes", "node_modules", "out"):
            yield p


def registered_hashes(paths: list[Path]) -> set[str]:
    digests = [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT sha256 FROM assets WHERE sha256 = ANY(%s)", (digests,))
        return {r["sha256"] for r in cur.fetchall()}


def hf_report(scenes: Path) -> dict | None:
    cli = find_cli()
    if cli is None or not cli.exists():
        return None
    subprocess.run(cli_cmd(cli, "check", "--json", "."), cwd=scenes, capture_output=True, timeout=900)
    files = sorted(glob.glob(str(scenes / ".hyperframes" / "artifacts" / "checks" / "*.json")), key=os.path.getmtime)
    return json.loads(Path(files[-1]).read_text(encoding="utf-8")) if files else None


def run(
    file: Path,
    scenes: Path | None = None,
    words_ref: Path | None = None,
    target_s: float | None = None,
    exempt_duration: bool = False,
    skip_hf: bool = False,
    check_registry: bool = True,
) -> dict:
    checks: list[dict] = []

    def add(cid, category, severity, ok, value, want, detail=""):
        checks.append(
            {
                "id": cid,
                "category": category,
                "severity": severity,
                "ok": bool(ok),
                "value": value,
                "want": want,
                "detail": detail,
            }
        )

    for r in spec_check(file, False, target_s, exempt_duration):
        add(r["check"].replace(" ", "_"), CATEGORY.get(r["check"], "export_spec"), "blocker", r["ok"], r["value"], r["want"])
    dur = float(probe(file)["format"]["duration"])

    black, freezes = dead_frames(file)
    add(
        "black_frames",
        "dead_frames",
        "blocker",
        not black,
        [f"{a:.2f}-{b:.2f}s" for a, b in black] or "none",
        "no pure-black stretch >= 0.2 s",
    )
    add(
        "frozen_picture",
        "dead_frames",
        "major",
        not freezes,
        [f"{a:.2f}s for {d:.2f}s" for a, d in freezes] or "none",
        "no frozen picture >= 1.5 s",
    )

    gaps = [
        (a, b)
        for a, b in silences(file)
        if b > 0.25 and a < dur - 0.25 and (min(b, dur - 0.25) - max(a, 0.25)) >= 0.5
    ]
    add(
        "silence_gaps",
        "audio_gaps",
        "major",
        not gaps,
        [f"{a:.2f}-{b:.2f}s" for a, b in gaps] or "none",
        "no silence >= 0.5 s inside the piece",
    )

    data = read_cc_data(scenes) if scenes else None
    if words_ref and words_ref.exists():
        ref = ref_words(words_ref)
        got = (data or {}).get("words", [])
        if not data:
            add("caption_data", "caption_sync", "major", False, "no data/timeline.js", "scenes data from the voice timeline")
        elif len(got) != len(ref):
            add(
                "caption_words",
                "caption_sync",
                "major",
                False,
                f"{len(got)} words in timeline.js, {len(ref)} in the voice",
                "the same words",
                "run cog-scenes data <id> after the voice changes",
            )
        else:
            drift = max((abs(float(a["start"]) - float(b["start"])) for a, b in zip(got, ref)), default=0.0)
            text_ok = all(a["word"] == b["word"] for a, b in zip(got, ref))
            add(
                "caption_drift",
                "caption_sync",
                "major",
                drift <= SYNC_TOL_S and text_ok,
                f"max {drift * 1000:.0f} ms" + ("" if text_ok else ", word text differs"),
                f"<= {SYNC_TOL_S * 1000:.0f} ms",
            )
        if ref:
            add(
                "picture_covers_words",
                "caption_sync",
                "major",
                dur >= float(ref[-1]["end"]) - 0.02,
                f"picture {dur:.2f}s, last word ends {float(ref[-1]['end']):.2f}s",
                "picture >= last word",
            )
    else:
        add("caption_drift", "caption_sync", "major", True, "skipped", "no voice timeline (wordless or trial)")

    if scenes and not skip_hf:
        rep = hf_report(scenes)
        if rep is None:
            add("hyperframes_check", "safe_zones", "blocker", False, "no report", "hyperframes check report")
        else:
            secs = {k: v for k, v in rep.items() if isinstance(v, dict) and "ok" in v}
            errs = sum(int(v.get("errorCount") or 0) for v in secs.values())
            add(
                "hyperframes_check",
                "safe_zones",
                "blocker",
                errs == 0,
                f"{errs} errors",
                "0 errors",
                ", ".join(f"{k} {v.get('errorCount')}/{v.get('warningCount')}" for k, v in secs.items()),
            )
            warn = [
                f"{f.get('selector')}: {(f.get('message') or '')[:120]}"
                for v in secs.values()
                for f in v.get("findings", [])
                if f.get("code") == "outside_safe_zone" and "cc-cap" not in str(f.get("selector"))
            ]
            add(
                "safe_area_warnings",
                "safe_zones",
                "minor",
                not warn,
                warn or "none",
                "no non-caption element outside the platform safe areas",
            )

    if scenes:
        remote, media = [], []
        for p in scene_files(scenes):
            if p.suffix.lower() in TEXT_EXT:
                txt = p.read_text(encoding="utf-8", errors="replace")
                for rx in REMOTE:
                    for m in rx.finditer(txt):
                        line = txt.count("\n", 0, m.start()) + 1
                        remote.append(f"{p.relative_to(scenes).as_posix()}:{line}: {m.group(0).strip()[:60]}")
            elif p.suffix.lower() in MEDIA_EXT:
                media.append(p)
        add("remote_urls", "provenance", "blocker", not remote, remote or "none", "no remote URLs or fetches")
        if media and check_registry:
            known = registered_hashes(media)
            missing = [
                p.relative_to(scenes).as_posix()
                for p in media
                if hashlib.sha256(p.read_bytes()).hexdigest() not in known
            ]
            add(
                "media_registered",
                "provenance",
                "blocker",
                not missing,
                missing or f"{len(media)} registered",
                "every media file registered (cog asset add)",
            )
        elif media:
            add("media_registered", "provenance", "blocker", True, f"{len(media)} files, registry not checked", "skipped")

    a, b = frame_gray(file, 0), frame_gray(file, dur - 1 / 60 - 0.02)
    if a.size and a.size == b.size:
        seam = float(np.abs(a - b).mean() / 255)
        add("loop_seam", "loop_seam", "minor", seam <= 0.12, round(seam, 3), "<= 0.12 mean difference, last frame vs frame 0")

    failed = [c for c in checks if not c["ok"]]
    verdict = "fail" if any(c["severity"] in ("blocker", "major") for c in failed) else "pass"
    findings = [
        {
            "severity": c["severity"],
            "category": c["category"],
            "description": f"{c['id']}: got {c['value']}, want {c['want']}" + (f" ({c['detail']})" if c["detail"] else ""),
        }
        for c in failed
    ]
    return {
        "file": str(file),
        "scenes": str(scenes) if scenes else None,
        "duration_s": round(dur, 3),
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "verdict": verdict,
        "checks": checks,
        "findings": findings,
    }


def merge_thumbnail(res: dict, eid: str) -> None:
    """Add the mandatory thumbnail checks (cog-thumb check) to an episode's QA run and re-grade it."""
    from cogandcode.cli.thumb import ThumbError, check as thumb_check

    try:
        rep = thumb_check(eid)
        checks = rep["checks"]
    except ThumbError as exc:
        checks = [{"id": "thumbnail_spec", "category": "thumbnail", "severity": "blocker", "ok": False,
                   "value": str(exc)[:120], "want": "07_thumbnail/thumbnail.json + thumbnail.jpg (stage 7)", "detail": ""}]
    res["checks"].extend(checks)
    failed = [c for c in res["checks"] if not c["ok"]]
    res["verdict"] = "fail" if any(c["severity"] in ("blocker", "major") for c in failed) else "pass"
    res["findings"] = [
        {
            "severity": c["severity"],
            "category": c["category"],
            "description": f"{c['id']}: got {c['value']}, want {c['want']}" + (f" ({c['detail']})" if c["detail"] else ""),
        }
        for c in failed
    ]


def episode_args(eid: str) -> dict:
    root = repo_root()
    ep = episode_status(eid, root=root)["episode"]
    d = root / ep["folder_path"]
    vt = d / "05_audio" / "voice" / "voice_timeline.json"
    return {
        "file": d / "render" / "final.mp4",
        "scenes": d / "06_animation" / "scenes",
        "words_ref": None if (ep.get("options") or {}).get("wordless") else vt,
        "target_s": ep.get("duration_target_s"),
        "out": d / "08_qa" / "checks.json",
        "exempt": ep.get("kind") != "short",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Cog & Code automated QA suite")
    ap.add_argument("--episode")
    ap.add_argument("--file", type=Path)
    ap.add_argument("--scenes", type=Path)
    ap.add_argument("--words-ref", type=Path)
    ap.add_argument("--target", type=float)
    ap.add_argument("--exempt-duration", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--skip-hf", action="store_true", help="skip hyperframes check (it is slow)")
    ap.add_argument("--no-registry", action="store_true", help="do not look media up in the database")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.episode:
        e = episode_args(args.episode)
        file, scenes, words, target, out, exempt = (
            e["file"],
            e["scenes"],
            e["words_ref"],
            e["target_s"],
            e["out"],
            e["exempt"],
        )
        if words is not None and not words.exists():
            words = None
    elif args.file:
        file, scenes, words, target, out, exempt = (
            args.file,
            args.scenes,
            args.words_ref,
            args.target,
            args.out,
            args.exempt_duration,
        )
    else:
        ap.error("give --episode <id> or --file <video>")
    if not Path(file).exists():
        print(f"run_qa: {file} not found (run cog-finalize first)", file=sys.stderr)
        return 2
    res = run(Path(file), scenes, words, target, exempt or args.exempt_duration, args.skip_hf, not args.no_registry)
    if args.episode:
        merge_thumbnail(res, args.episode)
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
        out.with_name("auto_findings.json").write_text(json.dumps(res["findings"], indent=1), encoding="utf-8", newline="\n")
    if args.json:
        print(json.dumps(res, indent=1))
    else:
        for c in res["checks"]:
            print(
                f"  {'ok  ' if c['ok'] else 'FAIL'} {c['category']:<13} {c['id']:<22} {str(c['value'])[:60]:<60}"
                + ("" if c["ok"] else f" [{c['severity']}]")
            )
        print(f"run_qa: {res['verdict'].upper()} ({len(res['findings'])} findings)" + (f", wrote {out}" if out else ""))
    return 0 if res["verdict"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
