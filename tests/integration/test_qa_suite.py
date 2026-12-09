"""QA suite: passes a clean HyperFrames render and catches planted defects (without mutating render/)."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from cogandcode.audio import bgm
from cogandcode.audio.dsp import write_wav
from cogandcode.audio.mixer import mix
from cogandcode.cli import scenes
from cogandcode.core.hyperframes import cli_cmd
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


def _build_qa_fixture(proj: Path, dur: float = 4.5) -> dict:
    """Assemble an isolated 1080x1920 HyperFrames fixture in tmp_path."""
    words = [
        {"word": "How", "start": 0.4, "end": 0.9},
        {"word": "this", "start": 1.1, "end": 1.6},
        {"word": "system", "start": 1.8, "end": 2.6},
        {"word": "works.", "start": 2.8, "end": 3.8},
    ]
    data = {
        "episode": "qa-fixture",
        "duration": dur,
        "fps": 60,
        "source": "fixture",
        "beats": [{"id": "B01", "arc": "hook", "start": 0, "end": dur, "text": "How this system works."}],
        "words": words,
        "twist_at": None,
    }
    proj.mkdir(parents=True, exist_ok=True)
    (proj / "compositions").mkdir(parents=True, exist_ok=True)
    scenes.copy_kit(proj, three=False)
    scenes.write_data(proj, data)
    scenes.project_files(proj, "qa-fixture")
    (proj / "compositions" / "overlay.html").write_text(
        scenes.OVERLAY.replace("__PLATE__", "none"), encoding="utf-8", newline="\n"
    )
    (proj / "compositions" / "scene.html").write_text(
        f"""<!-- Ephemeral QA suite fixture -->
<template>
  <style>
    #root {{ position: absolute; inset: 0; overflow: hidden; background: #0d1527; }}
    #qa-grid {{ position: absolute; inset: 0; background-image: repeating-linear-gradient(
      90deg, rgba(56, 189, 248, 0.08) 0 2px, transparent 2px 90px); }}
    #qa-hero {{ position: absolute; left: 160px; top: 520px; width: 280px; height: 280px;
      border-radius: 32px; background: #10b981; border: 4px solid #fbbf24; }}
  </style>
  <div id="root" data-composition-id="scene" data-width="1080" data-height="1920">
    <div id="qa-grid"></div>
    <div id="qa-hero"></div>
  </div>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      tl.to("#qa-hero", {{ x: 460, y: 260, rotation: 180, duration: {dur / 2}, ease: "sine.inOut" }}, 0)
        .to("#qa-hero", {{ x: 0, y: 0, rotation: 360, duration: {dur / 2}, ease: "sine.inOut" }}, {dur / 2});
      CC.register("scene", tl);
    }})();
  </script>
</template>
""",
        encoding="utf-8",
        newline="\n",
    )
    (proj / "index.html").write_text(
        f"""<!doctype html>
<html lang="en">
  <head>
{scenes.head_tags(three=False)}
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: var(--navy); }}
      #root {{ position: relative; width: 100%; height: 100%; font-family: var(--font-text); }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="1080"
      data-height="1920" data-fps="60">
      <div id="scene" data-composition-id="scene" data-composition-src="compositions/scene.html"
        data-start="0" data-duration="{dur}" data-track-index="0" data-track-kind="graphics"
        data-width="1080" data-height="1920"></div>
      <div id="overlay" data-composition-id="overlay" data-composition-src="compositions/overlay.html"
        data-start="0" data-duration="{dur}" data-track-index="1" data-track-kind="captions"
        data-width="1080" data-height="1920"></div>
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
""",
        encoding="utf-8",
        newline="\n",
    )
    return data


@pytest.mark.render
@pytest.mark.slow
def test_qa_suite_passes_clean_and_catches_planted_defects(hf_cli, tmp_path) -> None:
    if hf_cli is None or not hf_cli.exists():
        pytest.skip("HyperFrames CLI not installed")

    dur = 4.5
    st = tmp_path / "qa_proj"
    data = _build_qa_fixture(st, dur=dur)
    draft = st / "out" / "draft.mp4"
    subprocess.run(
        cli_cmd(hf_cli, "render", ".", "--quality", "draft", "--fps", "60", "--output", "out/draft.mp4"),
        cwd=st,
        check=True,
        capture_output=True,
        timeout=900,
    )

    st_bgm = bgm.render("diorama_night", dur, [{"start": 0, "energy": 0.6}], seed=1)
    write_wav(tmp_path / "bgm.wav", st_bgm["mix"])
    mix(tmp_path / "mix.wav", tmp_path / "bgm.wav", None, None)
    clean = _encode(draft, tmp_path / "mix.wav", tmp_path / "clean.mp4")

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

    (proj / "data" / "timeline.js").write_text("window.CC_DATA = " + json.dumps(data) + ";\n", encoding="utf-8")
    scene = proj / "compositions" / "scene.html"
    scene.write_text(
        scene.read_text(encoding="utf-8").replace('<div id="qa-hero">', '<img src="https://example.com/stock.png" alt="" /><div id="qa-hero">', 1),
        encoding="utf-8",
    )
    r = run(clean, proj, tmp_path / "ref.json", None, True, skip_hf=True)
    assert r["verdict"] == "fail" and "remote_urls" in _failed(r)
