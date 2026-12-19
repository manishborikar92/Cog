"""Contract tests for the redesigned English-only, single-narrator Cog & Code pipeline."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys

from cogandcode.audio import align, build
from cogandcode.audio.dsp import write_wav
from cogandcode.cli import cog, cogscript, conductor, elevenlabs as el
from cogandcode.core import env, paths
from tests.unit import _audio_helpers as standin


def test_cogscript_rejects_character_dialogue_and_emits_wordless() -> None:
    multi = "# Script: Bad\n\n## B01 · hook · 1.5 s\nCHARACTER:Valve: Hi!\nVISUAL: Valve\n"
    parsed = cogscript.parse(multi)
    assert any("not a speaker" in e for e in parsed["errors"])

    wordless = "# Script: Silent\n\n## B01 · hook · 1.5 s\nNONE:\nVISUAL: Clock gears turning\n"
    wp = cogscript.parse(wordless)
    assert not wp["errors"] and wp["wordless"] is True and wp["words"] == 0


def test_single_narrator_generate_dry_run_and_history_null_fields(tmp_path, monkeypatch, capsys) -> None:
    script = tmp_path / "narration.txt"
    script.write_text("[curious] Ever wonder why gas pumps snap shut before overflowing?", encoding="utf-8")
    p = subprocess.run(
        [
            sys.executable,
            "-m",
            "cogandcode.cli.elevenlabs",
            "--json",
            "generate",
            "--script",
            str(script),
            "--voice-id",
            "voiceNARR",
            "--out-dir",
            str(tmp_path / "voice"),
            "--model",
            "eleven_v4",
            "--dry-run",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert p.returncode == 0, p.stderr[-300:]
    d = json.loads(p.stdout)
    assert d["endpoint"] == "/v1/text-to-speech/voiceNARR/with-timestamps"
    assert d["preflight"]["audio_tags_found"] == ["curious"]
    assert "slow_140wpm" in d["preflight"]["estimated_duration_seconds"]
    assert not (tmp_path / "voice").exists()

    assert el._truncate(None, 42) == ""
    monkeypatch.setattr(el, "load_api_key", lambda _args: "k")
    monkeypatch.setattr(
        el,
        "api_get_json",
        lambda _path, _key, query=None: {
            "history": [{"history_item_id": "id1", "date_unix": 1700000000, "voice_name": None, "model_id": None, "text": None}]
        },
    )
    el.history_list(argparse.Namespace(limit=5, json=True, key_file=None))
    rows = json.loads(capsys.readouterr().out)
    assert rows[0]["voice_name"] == "" and rows[0]["chars"] == 0


def test_align_rejects_empty_norm_and_unexpected_non_english_script(tmp_path) -> None:
    ep = tmp_path / "ep"
    (ep / "story").mkdir(parents=True)
    (ep / "audio" / "voice").mkdir(parents=True)
    (ep / "story" / "script.md").write_text(
        "# Script: Test\n\n## B01 · hook · 1.5 s\nNARRATOR: Hello world.\nVISUAL: Demo\n",
        encoding="utf-8",
    )
    wav = standin.babble([(0.05, 1.2)], seed=3, total=1.4)
    write_wav(ep / "audio" / "voice" / "voice.wav", wav)

    doc_bad_script = align.align_episode(
        ep, transcriber=lambda _p: ([{"word": "नमस्ते", "start": 0.1, "end": 0.6}], "नमस्ते दुनिया")
    )
    assert doc_bad_script["transcript_check"]["ok"] is False
    assert doc_bad_script["transcript_check"]["reason"] == "unexpected_non_english_script"

    empty_check = align._compare_transcript([], [], 0.72, is_wordless=False)
    assert empty_check["ok"] is False and empty_check["reason"] == "empty_normalized_expected_script"

    wordless_check = align._compare_transcript([], [], 0.72, is_wordless=True)
    assert wordless_check["ok"] is True


def test_single_video_reviewer_contract(tmp_path) -> None:
    qa = tmp_path / "qa"
    qa.mkdir()
    errs: list[str] = []
    (qa / "video_review.json").write_text(
        json.dumps({"reviewer": "antigravity", "inspection_mode": "native_video", "verdict": "pass"}),
        encoding="utf-8",
    )
    cog._check_video_review(tmp_path, errs)
    assert errs == []

    # Mismatched mode rejected
    errs = []
    (qa / "video_review.json").write_text(
        json.dumps({"reviewer": "claude", "inspection_mode": "native_video", "verdict": "pass"}),
        encoding="utf-8",
    )
    cog._check_video_review(tmp_path, errs)
    assert any("sampled_frames" in e for e in errs)

    # Both reviewer files present simultaneously rejected
    errs = []
    (qa / "frame_review.json").write_text("{}", encoding="utf-8")
    cog._check_video_review(tmp_path, errs)
    assert any("only one AI video reviewer" in e for e in errs)


def test_permissions_template_and_character_kit(root_dir) -> None:
    perms = json.loads((root_dir / ".agents" / "antigravity" / "permissions.template.json").read_text(encoding="utf-8"))
    allow = set(perms["allow"])
    deny = set(perms["deny"])
    assert "command(.venv\\Scripts\\cog-publish.exe)" not in allow
    assert "command(.venv\\Scripts\\cog-yt.exe)" not in allow
    assert "command(.venv\\Scripts\\cog-publish.exe upload)" in deny
    assert "command(.venv\\Scripts\\cog-yt.exe videos upload)" in deny
    assert "command(.venv\\Scripts\\cog-yt.exe videos delete)" in deny
    assert "command(.venv\\Scripts\\python.exe -m cogandcode.cli.yt videos thumbnail)" in deny

    chars_js = (root_dir / "render" / "brand" / "characters.js").read_text(encoding="utf-8")
    assert "CC.character" in chars_js and "Math.random" not in chars_js
    assert "posX += dx" in chars_js and "targetEye = eyeScaleY" in chars_js and "breath" in chars_js
    assert "viseme" not in chars_js.lower().replace("no lip-sync or visemes", "").replace("no mouth visemes", "")


def test_env_local_only_and_audit_fixes(tmp_path, monkeypatch) -> None:
    assert not hasattr(paths, "user_config_dir")
    ef = tmp_path / ".env.local"
    ef.write_text("# comment\nKEEP=abc\n", encoding="utf-8")
    monkeypatch.delenv("TEST_TOKEN", raising=False)
    env.set_env_var("TEST_TOKEN", '{"a":1}', root=tmp_path)
    assert 'TEST_TOKEN={"a":1}' in ef.read_text(encoding="utf-8")
    assert "KEEP=abc" in ef.read_text(encoding="utf-8")
    assert env.unset_env_var("TEST_TOKEN", root=tmp_path) is True
    assert "TEST_TOKEN=" not in ef.read_text(encoding="utf-8")

    # conductor TEMPLATE must satisfy its own validator (once prompt placeholder is filled)
    tpl = dict(conductor.TEMPLATE)
    tpl["prompt"] = "Make a Short"
    tpl["kind"] = "short"
    tpl["topic_hint"] = None
    tpl["pillar"] = None
    tpl["duration_s"] = None
    tpl["stop_after"] = None
    tpl["wordless"] = False
    tpl["gates"] = {"topic_pick": "auto", "script_lock": "pause", "audio_listen": "pause", "final_approval": "pause"}
    tpl["publish"] = {"mode": "schedule", "at_ist": None}
    assert conductor.normalise(tpl)["runners"][1] == "antigravity"

    # build.check_cues rejects unknown SFX registry names
    import pytest
    with pytest.raises(SystemExit, match="unknown SFX name"):
        build.check_cues({"bgm": {"key": "D", "mode": "minor", "tempo": 90, "progression": ["i", "VI"], "instruments": {"pad": "saw", "bass": "roots", "pulse": "arp", "drums": "none"}, "colour": {"brightness": 0.4, "reverb": 1.0}}, "sfx": [{"name": "not_a_real_sfx", "t": 0.5}]})


def test_align_ignores_non_english_chars_in_visual_direction(tmp_path) -> None:
    ep = tmp_path / "ep"
    (ep / "story").mkdir(parents=True)
    (ep / "audio" / "voice").mkdir(parents=True)
    (ep / "story" / "script.md").write_text(
        "# Script: Test\n\n## B01 · hook · 1.5 s\nNARRATOR: Hello world.\nVISUAL: Sign shows 日本語 label\n",
        encoding="utf-8",
    )
    wav = standin.babble([(0.05, 1.2)], seed=4, total=1.4)
    write_wav(ep / "audio" / "voice" / "voice.wav", wav)
    doc = align.align_episode(
        ep, transcriber=lambda _p: ([{"word": "Hello", "start": 0.1, "end": 0.5}, {"word": "world.", "start": 0.55, "end": 1.0}], "Hello world.")
    )
    assert doc["transcript_check"]["ok"] is True
