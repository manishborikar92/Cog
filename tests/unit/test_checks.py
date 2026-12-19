"""Checks for Stage 3 transcript alignment (cog-align), Stage 4 scene scaffolding (cog-scene),
and Stage 5 story-driven export specs (no fixed 40s minimum, no avg_shot_len quota, no cog-motion)."""
from __future__ import annotations

import json
import subprocess

from cogandcode.audio import align
from cogandcode.audio.dsp import write_wav
from cogandcode.cli import scene
from cogandcode.qa import check_spec, run_qa
from tests.unit import _audio_helpers as ah


def _seed_episode(ep_dir):
    (ep_dir / "story").mkdir(parents=True)
    (ep_dir / "audio" / "voice").mkdir(parents=True)
    (ep_dir / "audio" / "mix").mkdir(parents=True)
    (ep_dir / "story" / "script.md").write_text(
        "# Script: Valve trick\n\n## B01 · hook · 1.5 s\nNARRATOR: Fuel snaps shut cleanly.\nVISUAL: Nozzle tip\n",
        encoding="utf-8",
    )
    sb = {
        "beats": [
            {"id": "B01", "arc": "hook", "speaker": "NARRATOR", "text": "Fuel snaps shut cleanly.", "duration_s": 1.5, "visual": "Nozzle tip"}
        ]
    }
    (ep_dir / "story" / "storyboard.json").write_text(json.dumps(sb), encoding="utf-8")
    wav = ah.babble([(0.05, 1.3)], seed=7, total=1.5)
    write_wav(ep_dir / "audio" / "voice" / "voice.wav", wav)
    write_wav(ep_dir / "audio" / "mix" / "mix.wav", wav)


def test_align_verifies_transcript_and_writes_words_and_srt(tmp_path) -> None:
    ep = tmp_path / "ep"
    _seed_episode(ep)
    heard = [
        {"word": "Fuel", "start": 0.1, "end": 0.35},
        {"word": "snaps", "start": 0.36, "end": 0.65},
        {"word": "shut", "start": 0.66, "end": 0.92},
        {"word": "cleanly.", "start": 0.93, "end": 1.25},
    ]
    doc = align.align_episode(ep, transcriber=lambda _p: (heard, "Fuel snaps shut cleanly."))
    assert doc["transcript_check"]["ok"] is True
    assert len(doc["words"]) == 4
    assert (ep / "audio" / "voice" / "words.json").exists()
    srt = (ep / "audio" / "voice" / "captions.srt").read_text(encoding="utf-8")
    assert "Fuel snaps shut cleanly." in srt


def test_align_rejects_mismatched_transcript_in_one_pass(tmp_path) -> None:
    ep = tmp_path / "ep"
    _seed_episode(ep)
    bad_heard = [{"word": "completely", "start": 0.1, "end": 0.4}, {"word": "wrong", "start": 0.5, "end": 0.9}]
    doc = align.align_episode(ep, transcriber=lambda _p: (bad_heard, "completely wrong"))
    assert doc["transcript_check"]["ok"] is False


def test_scene_scaffold_wires_brand_kit_audio_and_timeline(tmp_path) -> None:
    ep = tmp_path / "2026-12-14-ep004-valve"
    _seed_episode(ep)
    align.align_episode(
        ep,
        transcriber=lambda _p: (
            [{"word": "Fuel", "start": 0.1, "end": 0.5}, {"word": "shut", "start": 0.6, "end": 1.1}],
            "Fuel shut",
        ),
    )
    res = scene.scaffold_episode(ep, "ep004", include_three=False)
    scenes = ep / "animation" / "scenes"
    assert res["beats"] == 1 and res["words"] == 2 and res["audio_copied"] is True
    assert (scenes / "index.html").exists()
    assert (scenes / "compositions" / "captions.html").exists()
    assert (scenes / "compositions" / "finish.html").exists()
    assert (scenes / "compositions" / "b01.html").exists()
    assert (scenes / "kit" / "brand" / "captions.js").exists()
    assert (scenes / "kit" / "brand" / "finish.css").exists()
    assert (scenes / "kit" / "brand" / "cc-runtime.js").exists()
    assert (scenes / "kit" / "brand" / "characters.js").exists()
    assert (scenes / "kit" / "vendor" / "gsap.min.js").exists()
    assert (scenes / "assets" / "audio" / "mix.wav").exists()
    assert (ep / "animation" / "shot_plan.md").exists()
    cc_data = (scenes / "data" / "timeline.js").read_text(encoding="utf-8")
    assert '"fps": 30' in cc_data and '"Fuel"' in cc_data


def test_story_driven_spec_and_clean_qa_contract(tmp_path) -> None:
    assert check_spec.DUR_MAX == 180.0 and not hasattr(check_spec, "DUR_MIN")
    assert not hasattr(run_qa, "BAR_AVG_SHOT_S") and not hasattr(run_qa, "motion_gate_result")

    # A 10 s short MP4 passes duration checks without hitting an artificial 40 s floor
    vid = tmp_path / "short_10s.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-f", "lavfi", "-i", "color=c=#112233:s=1080x1920:r=30:d=10",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-g", "15", str(vid),
        ],
        check=True,
    )
    rows = {r["check"]: r for r in check_spec.check(vid, draft=False, exempt_duration=False)}
    assert rows["duration range"]["ok"] is True and "duration vs target" not in rows
