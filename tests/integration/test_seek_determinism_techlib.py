"""Seek determinism for the technique library: fracture, atmosphere, light, camera moves, generators, the rig's face
expressions and the Three.js hero-shot helper must draw the same pixels whatever order the frames are rendered in."""
from __future__ import annotations

import shutil

import numpy as np
import pytest

from cogandcode.cli import scenes

from test_seek_determinism import _snap  # same folder (pytest rootdir import mode)

FIXTURES = ("techlib.html", False), ("hero3d.html", True), ("rig.html", False)
TIMES = ["0.5", "1.5", "2.5", "3.5"]


@pytest.mark.render
@pytest.mark.slow
@pytest.mark.parametrize("fixture,three", FIXTURES, ids=[f[0] for f in FIXTURES])
def test_seek_determinism_techlib(root_dir, hf_cli, tmp_path, fixture, three) -> None:
    if hf_cli is None or not hf_cli.exists():
        pytest.skip("HyperFrames CLI not installed")
    proj = tmp_path / fixture.split(".")[0]
    proj.mkdir()
    shutil.copy2(root_dir / "tests" / "fixtures" / "seek" / fixture, proj / "index.html")
    scenes.copy_kit(proj, three=three)

    a = _snap(hf_cli, proj, TIMES)
    b = _snap(hf_cli, proj, [TIMES[2], TIMES[0], TIMES[3], TIMES[1]])
    want = [str(float(t)) for t in TIMES]
    missing = [t for t in want if t not in a or t not in b]
    assert not missing, f"{fixture}: no frame for {missing}"
    for t in want:
        d = np.abs(a[t] - b[t])
        assert d.max() <= 2 and d.mean() <= 0.01, f"{fixture}: frame at {t}s differs by order (max {d.max()}, mean {d.mean():.4f})"
    for t0, t1 in zip(want, want[1:]):
        assert np.abs(a[t0] - a[t1]).mean() >= 0.5, f"{fixture}: frames at {t0}s and {t1}s are the same"
