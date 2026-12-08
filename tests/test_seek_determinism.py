r"""Seek determinism: frames must not depend on the order they are rendered in.

Snapshots the same times forwards and in a shuffled order and requires the pixels to match, for
  - render/tests/seek       a Three.js scene driven by hf-seek, with seeded instanced particles
  - a GSAP style test       render/families/illustrated-diorama/style-test (camera, rig, captions, kick)
Needs node and the pinned HyperFrames CLI (about 1-2 minutes).
    .venv\Scripts\python.exe tests\test_seek_determinism.py
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
HF = Path(os.path.expanduser("~/.claude/skills/hyperframes/scripts/plugin-cli.mjs"))
CASES = [
    ("three.js", ROOT / "render" / "tests" / "seek", ["0.5", "1.5", "2.5", "3.5"], True),
    ("gsap diorama", ROOT / "render" / "families" / "illustrated-diorama" / "style-test", ["0.6", "2.0", "2.8", "4.6"], False),
]


def snap(project: Path, times: list[str]) -> dict[str, np.ndarray]:
    p = subprocess.run(["node", str(HF), "snapshot", "--at", ",".join(times), "."], cwd=project,
                       capture_output=True, text=True, timeout=900)
    if p.returncode:
        raise RuntimeError(p.stderr[-800:] or p.stdout[-800:])
    out = {}
    for line in p.stdout.splitlines():
        m = re.search(r"(\S+frame-\d+-at-([\d.]+)s\.png)", line.strip())
        if m:
            out[str(float(m.group(2)))] = np.asarray(Image.open(m.group(1)).convert("RGB"), dtype=np.int16)
    return out


def main() -> int:
    if not HF.exists():
        print("SKIP: HyperFrames CLI not installed")
        return 0
    fails = []
    for name, proj, times, three in CASES:
        if not (proj / "kit").exists() or (three and not (proj / "kit" / "vendor" / "three").exists()):
            subprocess.run([sys.executable, str(ROOT / "scripts" / "scenes.py"), "kit", str(proj)] + (["--three"] if three else []),
                           check=True, capture_output=True)
        a = snap(proj, times)
        b = snap(proj, [times[2], times[0], times[3], times[1]])
        want = [str(float(t)) for t in times]          # snapshot also adds a closing frame; compare ours only
        missing = [t for t in want if t not in a or t not in b]
        if missing:
            fails.append(f"{name}: no frame for {missing}")
            continue
        for t in want:
            d = np.abs(a[t] - b[t])
            if d.max() > 2 or d.mean() > 0.01:
                fails.append(f"{name}: frame at {t}s differs by order (max {d.max()}, mean {d.mean():.4f})")
        moving = np.abs(a[str(float(times[0]))] - a[str(float(times[-1]))]).mean()
        if moving < 0.5:
            fails.append(f"{name}: frames at {times[0]}s and {times[-1]}s are the same; the scene is not animating")
        print(f"  {name}: {len(want)} frames identical across orders, motion between first and last {moving:.1f}")
    for f in fails:
        print("FAIL:", f)
    if not fails:
        print("PASS: frames are identical whatever the seek order (three.js and GSAP)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
