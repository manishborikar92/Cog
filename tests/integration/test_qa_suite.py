"""QA suite: passes a clean style-test render and catches planted defects (without mutating render/)."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from cogandcode.audio import bgm
from cogandcode.audio.dsp import write_wav
from cogandcode.audio.mixer import mix
from cogandcode.cli import scenes
from cogandcode.core.hyperframes import cli_cmd
from cogandcode.core.paths import build_dir
from cogandcode.qa.finalize import duration, encode_cmd
from cogandcode.qa.run_qa import run


def _sh(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True, capture_output=True)


def _encode(picture: Path, audio: Path, out: Path, vf: str | None = None, fps: int = 60) -> Path:
    cmd = encode_cmd(picture, audio, out, duration(picture))
    if fps != 60:
        cmd[cmd.index("-r") + 1] = str(fps)
    if vf:
        cmd[cmd.index("-map") : cmd.index("-map")] = ["-vf", vf]
    _sh(cmd)
    return out


def _failed(res: dict) -> set[str]:
    return {c["id"] for c in res["checks"] if not c["ok"]}


@pytest.mark.render
@pytest.mark.slow
def test_qa_suite_passes_clean_and_catches_planted_defects(hf_cli, tmp_path) -> None:
    if hf_cli is None or not hf_cli.exists():
        pytest.skip("HyperFrames CLI not installed")

    st = build_dir() / "style-tests" / "illustrated-diorama"
    if not (st / "kit").exists() or not (st / "index.html").exists():
        scenes.style_test("illustrated-diorama", out_dir=st)
    draft = st / "out" / "draft.mp4"
    if not draft.exists():
        subprocess.run(
            cli_cmd(hf_cli, "render", ".", "--quality", "draft", "--fps", "60", "--output", "out/draft.mp4"),
            cwd=st,
            check=True,
            capture_output=True,
            timeout=900,
        )

    st_bgm = bgm.render("diorama_night", 7.0, [{"start": 0, "energy": 0.6}], seed=1)
    write_wav(tmp_path / "bgm.wav", st_bgm["mix"])
    mix(tmp_path / "mix.wav", tmp_path / "bgm.wav", None, None)
    clean = _encode(draft, tmp_path / "mix.wav", tmp_path / "clean.mp4")

    js = (st / "data" / "timeline.js").read_text(encoding="utf-8")
    data = json.loads(re.search(r"window\.CC_DATA\s*=\s*(\{.*\})\s*;", js, re.S).group(1))
    (tmp_path / "ref.json").write_text(json.dumps({"words": data["words"]}), encoding="utf-8")

    res = run(clean, st, tmp_path / "ref.json", None, True, skip_hf=False)
    assert res["verdict"] == "pass", f"clean render failed: {res['findings']}"

    _sh(["ffmpeg", "-y", "-v", "error", "-i", str(tmp_path / "mix.wav"), "-af", "volume=enable='between(t,2.5,3.6)':volume=0", str(tmp_path / "gap.wav")])
    _sh(["ffmpeg", "-y", "-v", "error", "-i", str(tmp_path / "mix.wav"), "-af", "volume=-6dB", str(tmp_path / "quiet.wav")])
    planted = {
        "wrong fps": (_encode(draft, tmp_path / "mix.wav", tmp_path / "fps30.mp4", fps=30), "frame_rate"),
        "loudness miss": (_encode(draft, tmp_path / "quiet.wav", tmp_path / "quiet.mp4"), "loudness"),
        "black stretch": (
            _encode(draft, tmp_path / "mix.wav", tmp_path / "black.mp4", vf="drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='between(t,3,3.6)'"),
            "black_frames",
        ),
        "silence gap": (_encode(draft, tmp_path / "gap.wav", tmp_path / "gap.mp4"), "silence_gaps"),
    }
    for name, (f, cid) in planted.items():
        r = run(f, None, None, None, True, skip_hf=True)
        assert r["verdict"] == "fail" and cid in _failed(r), f"{name} missed by {cid}: {_failed(r)}"

    proj = tmp_path / "scenes"
    shutil.copytree(st, proj, ignore=shutil.ignore_patterns("kit", ".hyperframes", "out"))
    moved = dict(data, words=[dict(w, start=round(w["start"] + 0.25, 3), end=round(w["end"] + 0.25, 3)) for w in data["words"]])
    (proj / "data" / "timeline.js").write_text("window.CC_DATA = " + json.dumps(moved) + ";\n", encoding="utf-8")
    r = run(clean, proj, tmp_path / "ref.json", None, True, skip_hf=True)
    assert r["verdict"] == "fail" and "caption_drift" in _failed(r)

    (proj / "data" / "timeline.js").write_text(js, encoding="utf-8")
    scene = proj / "compositions" / "scene.html"
    scene.write_text(
        scene.read_text(encoding="utf-8").replace('<div id="dr-kick">', '<img src="https://example.com/stock.png" alt="" /><div id="dr-kick">', 1),
        encoding="utf-8",
    )
    r = run(clean, proj, tmp_path / "ref.json", None, True, skip_hf=True)
    assert r["verdict"] == "fail" and "remote_urls" in _failed(r)
