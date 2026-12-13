"""QA suite: passes a clean HyperFrames render and catches planted defects (without mutating render/).

The clean fixture meets the engagement bar too: continuous motion and hard cuts at CUTS_S (1.5 s shots), with
the SFX hits on the cuts. The planted engagement defects are a long hold, too few cuts and SFX off the picture.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import warnings
from pathlib import Path

import pytest

from cogandcode.audio import bgm
from cogandcode.audio.dsp import write_wav
from cogandcode.audio.mixer import mix
from cogandcode.core.hyperframes import cli_cmd
from cogandcode.core.paths import repo_root
from cogandcode.qa.finalize import duration, encode_cmd
from cogandcode.qa.run_qa import BAR_MAX_HOLD_S, run

ROOT = repo_root()

CUTS_S = (1.5, 3.0)  # hard cuts in the clean fixture (shots of 1.5 s, inside the 2.0 s bar)
RENDER_TIMEOUT_S = 900  # per attempt: a warm render takes 20-90 s, but it may queue behind another render's lock


def _tail(p: subprocess.CompletedProcess | subprocess.TimeoutExpired, n: int = 2500) -> str:
    def text(v) -> str:
        return v.decode("utf-8", "replace") if isinstance(v, bytes) else (v or "")

    return f"--- stderr ---\n{text(p.stderr)[-n:]}\n--- stdout ---\n{text(p.stdout)[-n:]}"


def _sh(cmd: list[str]) -> None:
    p = subprocess.run(cmd, check=False, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        pytest.fail(f"{cmd[0]} exited {p.returncode}\n{_tail(p)}")


def _render_fixture(hf_cli: Path, proj: Path, out_rel: str = "out/draft.mp4") -> Path:
    """Render the fixture, retrying the render step (only) once.

    The first HyperFrames render on a cold host (the first Chrome launch of the day) once exited 1 after about 45 s,
    and every rerun passed; the CLI's stderr was thrown away, so the cause was lost. A failed attempt is now reported
    as a warning with the CLI's output, and the render runs once more; a second failure fails the test with both
    outputs. A timeout is not retried. No QA check or assertion is ever retried.
    """
    out = proj / out_rel
    cmd = cli_cmd(hf_cli, "render", ".", "--quality", "draft", "--fps", "60", "--output", out_rel)
    failures = []
    for attempt in (1, 2):
        out.unlink(missing_ok=True)
        try:
            p = subprocess.run(
                cmd, check=False, cwd=proj, capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=RENDER_TIMEOUT_S,
            )
        except subprocess.TimeoutExpired as e:
            pytest.fail(f"HyperFrames render timed out after {RENDER_TIMEOUT_S} s (attempt {attempt})\n{_tail(e)}")
        if p.returncode == 0 and out.is_file() and out.stat().st_size > 0:
            return out
        why = f"exit {p.returncode}" if p.returncode else f"exit 0 but no {out_rel}"
        failures.append(f"attempt {attempt}: {why}\n{_tail(p)}")
        if attempt == 1:
            warnings.warn(f"HyperFrames render failed, retrying once: {failures[0]}", stacklevel=2)
    pytest.fail("HyperFrames render failed twice\n" + "\n".join(failures))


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
    """Assemble an isolated 1080x1920 HyperFrames fixture in tmp_path: a hero in constant motion over three shots
    (hard cuts at CUTS_S: the background and the hero's colour jump), ending on frame 0 so the loop seam holds."""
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
    (proj / "kit" / "vendor").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "render" / "vendor" / "gsap.min.js", proj / "kit" / "vendor" / "gsap.min.js")
    (proj / "data").mkdir(parents=True, exist_ok=True)
    (proj / "data" / "timeline.js").write_text("window.CC_DATA = " + json.dumps(data) + ";\n", encoding="utf-8")
    (proj / "hyperframes.json").write_text(json.dumps({
        "$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
        "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
        "media": {"autoProxy": True}, "authoringSkill": "hyperframes"}, indent=2) + "\n", encoding="utf-8")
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
      tl.set("#root", {{ backgroundColor: "#2a3f5f" }}, {CUTS_S[0]})
        .set("#qa-hero", {{ backgroundColor: "#f97316" }}, {CUTS_S[0]})
        .set("#root", {{ backgroundColor: "#0d1527" }}, {CUTS_S[1]})
        .set("#qa-hero", {{ backgroundColor: "#10b981" }}, {CUTS_S[1]});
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
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="kit/vendor/gsap.min.js"></script>
    <script>window.CC = {{ register(id, tl) {{ tl.progress(1, true).progress(0, true); window.__timelines = window.__timelines || {{}}; window.__timelines[id] = tl; return tl; }} }};</script>
    <script src="data/timeline.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: #0d1527; }}
      #root {{ position: relative; width: 100%; height: 100%; font-family: sans-serif; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="1080"
      data-height="1920" data-fps="60">
      <div id="scene" data-composition-id="scene" data-composition-src="compositions/scene.html"
        data-start="0" data-duration="{dur}" data-track-index="0" data-track-kind="graphics"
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
    draft = _render_fixture(hf_cli, st)

    st_bgm = bgm.render(bgm.EXAMPLES["diorama_night"], dur, [{"start": 0, "energy": 0.6}], seed=1)
    write_wav(tmp_path / "bgm.wav", st_bgm["mix"])
    mix(tmp_path / "mix.wav", tmp_path / "bgm.wav", None, None)
    clean = _encode(draft, tmp_path / "mix.wav", tmp_path / "clean.mp4")

    (tmp_path / "ref.json").write_text(json.dumps({"words": data["words"]}), encoding="utf-8")

    on_cuts = [(t, "thud") for t in CUTS_S]
    res = run(clean, st, tmp_path / "ref.json", None, True, skip_hf=False, sfx_hits=on_cuts)
    assert res["verdict"] == "pass", f"clean render failed: {res['findings']}"
    engaged = {c["id"] for c in res["checks"] if c["category"] == "engagement"}
    assert engaged == {"avg_shot_len", "max_hold", "motion_density", "sfx_visual_sync"}, engaged
    assert len(res["motion"]["cuts_s"]) == len(CUTS_S), res["motion"]["cuts_s"]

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
        # engagement: a 1.27 s freeze inside shot 2 (shorter than the 1.5 s frozen_picture check, longer than the
        # 1.0 s hold cap) and the same picture slowed 3.2x so no cut falls inside the 4.5 s (one 4.5 s shot)
        "long hold": (
            _encode(draft, tmp_path / "mix.wav", tmp_path / "hold.mp4", vf="split[a][b];[a][b]freezeframes=first=100:last=175:replace=100"),
            "max_hold",
        ),
        "too few cuts": (_encode(draft, tmp_path / "mix.wav", tmp_path / "slow.mp4", vf="setpts=3.2*PTS"), "avg_shot_len"),
    }
    for name, (f, cid) in planted.items():
        r = run(f, None, None, None, True, skip_hf=True)
        assert r["verdict"] == "fail" and cid in _failed(r), f"{name} missed by {cid}: {_failed(r)}"
        if name == "long hold":  # caught by the hold cap, not by the older 1.5 s freeze check
            assert "frozen_picture" not in _failed(r) and r["motion"]["max_hold_s"] > BAR_MAX_HOLD_S, r["motion"]

    off = run(clean, None, None, None, True, skip_hf=True, sfx_hits=[(0.75, "thud"), (2.25, "thud")])
    assert off["verdict"] == "fail" and "sfx_visual_sync" in _failed(off), _failed(off)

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
