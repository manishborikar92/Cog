r"""cogandcode.qa.check_spec: verify a video file against the export spec (docs/standards/export-spec.md).

    cog-spec <file.mp4>                      # delivery file
    cog-spec <file.mp4> --draft              # a HyperFrames draft render
    cog-spec <file.mp4> --target 55 [--exempt-duration] [--json]

A delivery file must meet every row of the spec. A draft (an animatic, a review render) only
has to have the right picture: 1080x1920, H.264 4:2:0, a constant frame rate (30 fps from pipeline v5, 60 before;
`--fps`), and audio if it has any.
Exit code 0 when every check passes, 1 otherwise. `check()` is imported by cogandcode.qa.run_qa.
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

W, H, FPS = 1080, 1920, 30         # v5 delivers at 30 fps (D13); v3 episodes pass fps=60
LUFS, LUFS_TOL, TP_MAX = -14.0, 1.0, -1.0
VBR_MBPS = (2.0, 16.5)            # target ~12 Mbps, maxrate 16M; flat animation comes in lower (VBR), so only
                                  # a broken encode (< 2) or one over the maxrate fails
AUDIO_KBPS = (340, 400)           # 384k AAC-LC
GOP_S = 0.5                       # a keyframe at least every half second (30 frames at 60 fps, 15 at 30)
DUR_MIN, DUR_MAX, DUR_TOL = 40.0, 180.0, 0.10


def probe(path: Path) -> dict:
    p = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)],
                       capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(f"check_spec: ffprobe failed on {path}: {p.stderr.strip()[:300]}")
    return json.loads(p.stdout)


def loudness(path: Path) -> tuple[float, float]:
    """Integrated loudness (LUFS) and true peak (dBTP) from ffmpeg's ebur128 filter."""
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-map", "0:a:0", "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    summary = p.stderr[p.stderr.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", summary)
    tp = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summary)
    f = lambda m: float("-inf") if not m or m.group(1) == "-inf" else float(m.group(1))
    return f(i), f(tp)


def keyframe_gaps(path: Path) -> list[int]:
    """Frames between consecutive keyframes of the first video stream."""
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=flags",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    keys = [i for i, line in enumerate(p.stdout.split()) if line.startswith("K")]
    return [b - a for a, b in zip(keys, keys[1:])]


def atoms(path: Path) -> tuple[list[str], bool]:
    """Top-level MP4 box order, and whether any edit list (elst) exists inside moov."""
    order, has_elst = [], False
    with open(path, "rb") as fh:
        data_len = path.stat().st_size
        pos = 0
        while pos + 8 <= data_len:
            fh.seek(pos)
            size, kind = struct.unpack(">I4s", fh.read(8))
            kind = kind.decode("latin-1")
            if size == 1:
                size = struct.unpack(">Q", fh.read(8))[0]
            elif size == 0:
                size = data_len - pos
            order.append(kind)
            if kind == "moov":
                fh.seek(pos)
                has_elst = b"elst" in fh.read(min(size, 64 * 1024 * 1024))
            if size < 8:
                break
            pos += size
    return order, has_elst


def _rate(s: str | None) -> Fraction:
    try:
        return Fraction(s or "0/1")
    except (ValueError, ZeroDivisionError):
        return Fraction(0)


def check(path: Path, draft: bool = False, target_s: float | None = None, exempt_duration: bool = False,
          fps: int = FPS) -> list[dict]:
    """Return [{"check", "ok", "value", "want"}] for one file."""
    path = Path(path)
    info = probe(path)
    v = next((s for s in info["streams"] if s.get("codec_type") == "video"), None)
    a = next((s for s in info["streams"] if s.get("codec_type") == "audio"), None)
    dur = float(info["format"].get("duration") or 0)
    res: list[dict] = []

    def add(name, ok, value, want):
        res.append({"check": name, "ok": bool(ok), "value": value, "want": want})

    if v is None:
        add("video stream", False, "none", "one H.264 stream")
        return res
    add("resolution", (v.get("width"), v.get("height")) == (W, H), f"{v.get('width')}x{v.get('height')}", f"{W}x{H}")
    sar = v.get("sample_aspect_ratio", "1:1")
    add("square pixels", sar in ("1:1", "0:1", "N/A"), sar, "1:1")
    add("video codec", v.get("codec_name") == "h264", v.get("codec_name"), "h264")
    add("pixel format", v.get("pix_fmt") == "yuv420p", v.get("pix_fmt"), "yuv420p")
    r, avg = _rate(v.get("r_frame_rate")), _rate(v.get("avg_frame_rate"))
    add("frame rate", r == fps and abs(float(avg) - fps) < 0.01, f"r {v.get('r_frame_rate')}, avg {v.get('avg_frame_rate')}",
        f"{fps} constant")
    if a is not None:
        add("audio sample rate", a.get("sample_rate") == "48000", a.get("sample_rate"), "48000")
    if draft:
        add("duration", dur > 0, round(dur, 3), "> 0")
        return res

    add("profile", v.get("profile") == "High", v.get("profile"), "High")
    add("progressive", v.get("field_order") in (None, "progressive", "unknown"), v.get("field_order"), "progressive")
    for k in ("color_primaries", "color_transfer", "color_space"):
        add(k, v.get(k) == "bt709", v.get(k), "bt709")
    add("color range", v.get("color_range") == "tv", v.get("color_range"), "tv")
    mbps = float(v.get("bit_rate") or info["format"].get("bit_rate") or 0) / 1e6
    add("video bitrate", VBR_MBPS[0] <= mbps <= VBR_MBPS[1], round(mbps, 2), f"<= 16 Mbps maxrate (target 12, floor {VBR_MBPS[0]})")
    add("b-frames", int(v.get("has_b_frames") or 0) >= 1, v.get("has_b_frames"), "2 (-bf 2)")
    gaps = keyframe_gaps(path)
    gop = round(fps * GOP_S)
    add("GOP", bool(gaps) and max(gaps) <= gop, f"max {max(gaps) if gaps else 'n/a'} frames", f"<= {gop}")
    order, elst = atoms(path)
    faststart = "moov" in order and "mdat" in order and order.index("moov") < order.index("mdat")
    add("faststart", faststart, " ".join(order[:6]), "moov before mdat")
    add("no edit list", not elst, "elst present" if elst else "none", "none")
    if a is None:
        add("audio stream", False, "none", "AAC-LC stereo 48 kHz")
    else:
        add("audio codec", a.get("codec_name") == "aac" and a.get("profile") == "LC", f"{a.get('codec_name')} {a.get('profile')}",
            "aac LC")
        add("audio channels", a.get("channels") == 2, a.get("channels"), 2)
        kbps = float(a.get("bit_rate") or 0) / 1000
        add("audio bitrate", AUDIO_KBPS[0] <= kbps <= AUDIO_KBPS[1], round(kbps), "384 kbps")
        i, tp = loudness(path)
        add("loudness", abs(i - LUFS) <= LUFS_TOL, i, f"{LUFS} LUFS +-{LUFS_TOL}")
        add("true peak", tp <= TP_MAX, tp, f"<= {TP_MAX} dBTP")
    if not exempt_duration:
        add("duration range", DUR_MIN <= dur <= DUR_MAX, round(dur, 2), f"{DUR_MIN}-{DUR_MAX} s")
        if target_s:
            add("duration vs target", abs(dur - target_s) <= target_s * DUR_TOL, round(dur, 2), f"{target_s} s +-10%")
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description="Check a video file against the Cog & Code export spec")
    ap.add_argument("file", type=Path)
    ap.add_argument("--draft", action="store_true", help="only the picture checks (draft renders)")
    ap.add_argument("--target", type=float, help="the episode's duration_target_s")
    ap.add_argument("--exempt-duration", action="store_true", help="non-short trials and dry runs")
    ap.add_argument("--fps", type=int, default=FPS, help=f"the delivery frame rate (default {FPS}; 60 for pre-v5 episodes)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if not args.file.exists():
        print(f"check_spec: {args.file} not found", file=sys.stderr)
        return 2
    res = check(args.file, args.draft, args.target, args.exempt_duration, args.fps)
    ok = all(r["ok"] for r in res)
    if args.json:
        print(json.dumps({"file": str(args.file), "mode": "draft" if args.draft else "delivery", "pass": ok, "checks": res}, indent=1))
    else:
        for r in res:
            print(f"  {'ok  ' if r['ok'] else 'FAIL'} {r['check']:<20} {r['value']!s:<28} want {r['want']}")
        print(f"check_spec: {'PASS' if ok else 'FAIL'} ({'draft' if args.draft else 'delivery'}) {args.file.name}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
