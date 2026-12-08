r"""finalize.py: make the delivery file from the rendered picture and the mastered mix (export spec encode).

    .venv\Scripts\python.exe scripts\qa\finalize.py --episode <id>
        picture  episodes/<id>/render/picture.mp4   (hf render --quality delivery; falls back to draft.mp4 with a warning)
        mix      episodes/<id>/05_audio/mix/mix.wav
        out      episodes/<id>/render/final.mp4
    .venv\Scripts\python.exe scripts\qa\finalize.py <picture.mp4> <mix.wav> <out.mp4>

The encode follows docs/standards/export-spec.md: H.264 High yuv420p, BT.709 TV range, constant 60 fps,
~12 Mbps VBR (maxrate 16M), closed GOP of 30 with scene-cut off, 2 B-frames, AAC-LC 384k 48 kHz stereo,
faststart and no edit list. The mix is already mastered (-14 LUFS, <= -1 dBTP), so the audio is not
renormalised; it is padded with silence or trimmed to the picture's length. Exit 0 when the result also
passes check_spec (delivery mode).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_spec import check  # noqa: E402


def duration(path: Path) -> float:
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True, check=True)
    return float(p.stdout.strip())


def encode_cmd(picture: Path, mix: Path, out: Path, dur: float) -> list[str]:
    return ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(picture), "-i", str(mix),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", "60",
            "-b:v", "12M", "-maxrate", "16M", "-bufsize", "24M",
            "-g", "30", "-keyint_min", "30", "-sc_threshold", "0", "-bf", "2", "-x264-params", "open-gop=0",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
            "-af", "apad", "-c:a", "aac", "-profile:a", "aac_low", "-b:a", "384k", "-ar", "48000", "-ac", "2",
            "-t", f"{dur:.3f}", "-movflags", "+faststart", "-use_editlist", "0", str(out)]


def finalize(picture: Path, mix: Path, out: Path, target_s: float | None = None, exempt_duration: bool = False) -> dict:
    for p in (picture, mix):
        if not p.exists():
            raise SystemExit(f"finalize: {p} not found")
    out.parent.mkdir(parents=True, exist_ok=True)
    dur = duration(picture)
    subprocess.run(encode_cmd(picture, mix, out, dur), check=True)
    res = check(out, False, target_s, exempt_duration)
    return {"out": str(out), "duration_s": round(duration(out), 3), "pass": all(r["ok"] for r in res), "checks": res}


def episode_paths(eid: str) -> tuple[Path, Path, Path, float | None]:
    p = subprocess.run([sys.executable, str(ROOT / "scripts" / "cog.py"), "--json", "episode", "status", eid],
                       capture_output=True, text=True, encoding="utf-8")
    if p.returncode:
        raise SystemExit(f"finalize: cog could not read episode {eid}: {p.stderr.strip()[:300]}")
    ep = json.loads(p.stdout)
    ep = ep.get("episode", ep)
    d = ROOT / ep["folder_path"]
    pic = d / "render" / "picture.mp4"
    if not pic.exists():
        print("finalize: WARNING render/picture.mp4 is missing; using the draft render (render with --quality delivery for "
              "the real delivery file)", file=sys.stderr)
        pic = d / "render" / "draft.mp4"
    return pic, d / "05_audio" / "mix" / "mix.wav", d / "render" / "final.mp4", ep.get("duration_target_s")


def main() -> int:
    ap = argparse.ArgumentParser(description="Delivery encode (export spec)")
    ap.add_argument("files", nargs="*", type=Path, help="picture.mp4 mix.wav out.mp4")
    ap.add_argument("--episode")
    ap.add_argument("--target", type=float)
    ap.add_argument("--exempt-duration", action="store_true", help="style tests and trials")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.episode:
        pic, mix, out, target = episode_paths(args.episode)
        target = args.target or target
    elif len(args.files) == 3:
        (pic, mix, out), target = args.files, args.target
    else:
        ap.error("give --episode <id> or picture.mp4 mix.wav out.mp4")
    r = finalize(pic, mix, out, target, args.exempt_duration)
    if args.json:
        print(json.dumps(r, indent=1))
    else:
        for c in r["checks"]:
            if not c["ok"]:
                print(f"  FAIL {c['check']}: {c['value']} (want {c['want']})")
        print(f"finalize: {'PASS' if r['pass'] else 'FAIL'} {r['out']} ({r['duration_s']} s)")
    return 0 if r["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
