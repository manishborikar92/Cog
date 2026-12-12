"""cog-motion: the motion gate for an animatic or a draft render.

    cog-motion <video.mp4> [--out report.json] [--keep-frames DIR]

Measures what still-frame reviews cannot see, using the two vendored kit checkers:
  * cuts.py        framing changes: hard cuts, dissolves AND fast glides (the kit measured Rick's
                   24/min with it, so it is a framing-rate measure, not a cut count)
  * hard cuts      one-frame image jumps, found here; motion_check runs on each shot between them
  * motion_check   camera speed (frame widths per second), acceleration spikes,
                   hard stops and starts, and dead-still holds

Gate (docs/proposals/2026-12-11-continuity-and-camera.md, sections 5.4 and 8):
  FAIL  motion_check verdict FIX (jerks, hard stops, dead-still >= 0.2 s)
  FAIL  more than 6 hard cuts per minute (about 1 per 10 s)
  WARN  framing changes outside 18-28 per minute
  FAIL  median camera speed < 0.03 or > 0.12 fw/s
  FAIL  camera effectively still (< 0.01 fw/s) on more than 30% of frames
  WARN  median camera speed outside the 0.04-0.08 target band
Exit code 0 = PASS, 1 = FAIL, 2 = could not measure.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent / "motion"
ANALYSIS_FPS = 24  # the kit's checker is calibrated at 24 fps


def _python_with_cv2() -> str:
    """An interpreter that can import cv2 (dense optical flow); else this one (numpy fallback)."""
    for exe in (sys.executable, shutil.which("python"), shutil.which("py")):
        if not exe:
            continue
        ok = subprocess.run([exe, "-E", "-c", "import cv2, numpy, PIL"], capture_output=True)
        if ok.returncode == 0:
            return exe
    return sys.executable


def hard_cuts(video: Path, fps: float = 30.0) -> list[float]:
    """A hard cut is a one-frame jump: far bigger than its neighbours' differences and than the local median."""
    w, h = 36, 64
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps={fps},scale={w}:{h},format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    n = w * h
    fr = [raw[i:i + n] for i in range(0, len(raw) - n + 1, n)]
    d = [0.0] + [sum(abs(a - b) for a, b in zip(fr[i], fr[i - 1])) / n for i in range(1, len(fr))]
    out = []
    for i in range(1, len(d) - 1):
        around = d[max(1, i - 15):i - 1] + d[i + 2:i + 16]
        med = statistics.median(around) if around else 0.0
        if d[i] > 10 and d[i] > 3 * max(d[i - 1], d[i + 1], 0.5) and d[i] > 4 * max(med, 0.5):
            out.append(round(i / fps, 2))
    return out


def _near_cut(flag: str, cuts_s: list[float]) -> bool:
    import re
    m = re.search(r"f(\d+)-f(\d+)", flag)
    if not m:
        return False
    a, b = int(m.group(1)) / ANALYSIS_FPS, int(m.group(2)) / ANALYSIS_FPS
    return any(a - 0.15 <= c <= b + 0.15 for c in cuts_s)


def measure(video: Path, frames_dir: Path | None = None) -> dict:
    tmp = None
    if frames_dir is None:
        tmp = tempfile.TemporaryDirectory(prefix="cogmotion_")
        frames_dir = Path(tmp.name) / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf",
             f"fps={ANALYSIS_FPS},scale=270:480", str(frames_dir / "f%04d.png")],
            check=True,
        )
        py = _python_with_cv2()
        cut_out = subprocess.run([py, "-E", str(HERE / "cuts.py"), str(video)],
                                 capture_output=True, text=True, check=True).stdout.strip()
        n_cuts_s, _, times_s = cut_out.partition(" ")
        cut_times = json.loads(times_s) if times_s else []
        mc = subprocess.run([py, "-E", str(HERE / "motion_check.py"), str(frames_dir),
                             "--fps", str(ANALYSIS_FPS), "--csv"],
                            capture_output=True, text=True)
        cuts_hard = hard_cuts(video)
        flags_all = [ln.strip() for ln in mc.stdout.splitlines() if ln.strip().startswith(("FIX", "check"))]
        flags = [f for f in flags_all if not _near_cut(f, cuts_hard)]       # flow is meaningless across a cut
        csv_path = frames_dir.parent / (frames_dir.name + "_motion.csv")
        rows = list(csv.DictReader(open(csv_path, encoding="utf-8")))
        speed = [float(r["speed"]) for r in rows]
        dur = len(speed) / ANALYSIS_FPS
        n = len(speed) or 1
        srt = sorted(speed)
        still_runs, run = [], 0
        for s in speed:
            run = run + 1 if s < 0.01 else 0
            still_runs.append(run)
        return {
            "video": str(video),
            "duration_s": round(dur, 2),
            "estimator": "opencv" if "opencv" in mc.stdout else "numpy",
            "hard_cuts": len(cuts_hard),
            "hard_cut_times_s": cuts_hard,
            "hard_cuts_per_min": round(len(cuts_hard) / dur * 60, 1) if dur else 0,
            "framing_changes": int(n_cuts_s),
            "framing_change_times_s": cut_times,
            "framing_changes_per_min": round(int(n_cuts_s) / dur * 60, 1) if dur else 0,
            "speed_median_fws": round(statistics.median(speed), 4) if speed else 0,
            "speed_p90_fws": round(srt[int(0.9 * (n - 1))], 4) if speed else 0,
            "still_share": round(sum(s < 0.01 for s in speed) / n, 3),
            "longest_still_s": round(max(still_runs or [0]) / ANALYSIS_FPS, 2),
            "motion_check_verdict": "FIX" if any(f.startswith("FIX") for f in flags) else "PASS",
            "motion_check_flags": flags,
            "motion_check_flags_at_cuts_ignored": [f for f in flags_all if f not in flags],
        }
    finally:
        if tmp is not None:
            tmp.cleanup()


def judge(m: dict) -> tuple[str, list[str], list[str]]:
    fails, warns = [], []
    if m["motion_check_verdict"] != "PASS":
        fails.append(f"motion_check FIX: {'; '.join(m['motion_check_flags'][:6])}")
    if m["hard_cuts_per_min"] > 6:
        fails.append(f"{m['hard_cuts']} hard cuts = {m['hard_cuts_per_min']}/min (max 6)")
    if not 18 <= m["framing_changes_per_min"] <= 28:
        warns.append(f"{m['framing_changes_per_min']} framing changes/min (target 18-28)")
    med = m["speed_median_fws"]
    if med < 0.03 or med > 0.12:
        fails.append(f"median camera speed {med} fw/s (allowed 0.03-0.12)")
    elif not 0.04 <= med <= 0.08:
        warns.append(f"median camera speed {med} fw/s (target 0.04-0.08)")
    if m["still_share"] > 0.30:
        fails.append(f"camera still on {m['still_share']:.0%} of frames (max 30%)")
    return ("FAIL" if fails else "PASS"), fails, warns


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="cog-motion", description=__doc__.split("\n")[0])
    ap.add_argument("video", type=Path)
    ap.add_argument("--out", type=Path, help="write the report as JSON")
    ap.add_argument("--keep-frames", type=Path, help="keep the analysis frames in this folder")
    a = ap.parse_args(argv)
    if not a.video.exists():
        print(f"no such video: {a.video}", file=sys.stderr)
        return 2
    try:
        m = measure(a.video, a.keep_frames)
    except (subprocess.CalledProcessError, FileNotFoundError, KeyError) as e:
        print(f"could not measure: {e}", file=sys.stderr)
        return 2
    verdict, fails, warns = judge(m)
    m.update(verdict=verdict, fails=fails, warns=warns)
    print(f"{verdict}  hard cuts {m['hard_cuts']} at {m['hard_cut_times_s']}  framing changes {m['framing_changes_per_min']}/min  median {m['speed_median_fws']} fw/s"
          f"  p90 {m['speed_p90_fws']}  still {m['still_share']:.0%}  motion_check {m['motion_check_verdict']}"
          f"  [{m['estimator']}]")
    for f in fails:
        print("  FAIL", f)
    for w in warns:
        print("  WARN", w)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(m, indent=2), encoding="utf-8")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
