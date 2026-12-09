"""Seek determinism: frames must not depend on the order they are rendered in."""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from cogandcode.cli import scenes
from cogandcode.core.hyperframes import cli_cmd


def _snap(hf_cli: Path, project: Path, times: list[str]) -> dict[str, np.ndarray]:
    p = subprocess.run(
        cli_cmd(hf_cli, "snapshot", "--at", ",".join(times), "."),
        cwd=project,
        capture_output=True,
        text=True,
        timeout=900,
    )
    if p.returncode:
        raise RuntimeError(p.stderr[-800:] or p.stdout[-800:])
    out = {}
    for line in p.stdout.splitlines():
        m = re.search(r"(\S+frame-\d+-at-([\d.]+)s\.png)", line.strip())
        if m:
            out[str(float(m.group(2)))] = np.asarray(Image.open(m.group(1)).convert("RGB"), dtype=np.int16)
    return out


@pytest.mark.render
@pytest.mark.slow
def test_seek_determinism_threejs_and_gsap(root_dir, hf_cli, tmp_path) -> None:
    if hf_cli is None or not hf_cli.exists():
        pytest.skip("HyperFrames CLI not installed")

    seek_proj = tmp_path / "seek"
    seek_proj.mkdir()
    shutil.copy2(root_dir / "tests" / "fixtures" / "seek" / "index.html", seek_proj / "index.html")
    scenes.copy_kit(seek_proj, three=True)

    gsap_proj = tmp_path / "gsap"
    gsap_proj.mkdir()
    shutil.copy2(root_dir / "tests" / "fixtures" / "seek" / "gsap.html", gsap_proj / "index.html")
    scenes.copy_kit(gsap_proj, three=False)

    cases = [
        ("three.js", seek_proj, ["0.5", "1.5", "2.5", "3.5"]),
        ("gsap", gsap_proj, ["0.5", "1.5", "2.5", "3.5"]),
    ]

    for name, proj, times in cases:
        a = _snap(hf_cli, proj, times)
        b = _snap(hf_cli, proj, [times[2], times[0], times[3], times[1]])
        want = [str(float(t)) for t in times]
        missing = [t for t in want if t not in a or t not in b]
        assert not missing, f"{name}: no frame for {missing}"
        for t in want:
            d = np.abs(a[t] - b[t])
            assert d.max() <= 2 and d.mean() <= 0.01, f"{name}: frame at {t}s differs by order (max {d.max()}, mean {d.mean():.4f})"
        moving = np.abs(a[str(float(times[0]))] - a[str(float(times[-1]))]).mean()
        assert moving >= 0.5, f"{name}: frames at {times[0]}s and {times[-1]}s are the same"
