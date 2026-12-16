"""Tooling fixes: cog-agy reads agy 1.5 reports, and the typing SFX renders at any duration."""
from __future__ import annotations

import json
import subprocess

import pytest

from cogandcode.audio import sfx
from cogandcode.cli import agy_run

AGY_15_ENVELOPE = ('{"conversation_id":"677a3dbb-2d32-481f-ac35-7b345cd25c84","status":"SUCCESS",'
                   '"response":"AGY_OK\\n","duration_seconds":9.3,"num_turns":1,'
                   '"usage":{"input_tokens":20902,"output_tokens":35,"total_tokens":20937}}')


def test_agy_15_envelope_report_is_read():
    env = agy_run.parse_envelope(AGY_15_ENVELOPE)
    assert agy_run.envelope_report(env) == "AGY_OK"
    assert agy_run.envelope_ok(0, env)
    assert env["usage"]["total_tokens"] == 20937


def test_agy_failed_status_is_not_ok():
    assert not agy_run.envelope_ok(0, {"status": "ERROR", "response": ""})
    assert not agy_run.envelope_ok(1, {"status": "SUCCESS"})
    assert agy_run.envelope_ok(0, {"status": "UNKNOWN", "text": "plain text output"})


def test_empty_reply_is_nudged_once(monkeypatch):
    monkeypatch.setattr(agy_run, "agy_supports", lambda flag: True)
    calls = []

    def fake_run(argv, **kw):
        calls.append(argv)
        body = json.dumps({"conversation_id": "c1", "status": "SUCCESS", "response": "done; wrote angles.md",
                           "usage": {"total_tokens": 900}})
        return subprocess.CompletedProcess(argv, 0, stdout=body, stderr="")

    env = {"conversation_id": "c1", "status": "SUCCESS", "response": ""}
    report, usage = agy_run.report_or_nudge(env, "m", "c1", run=fake_run)
    assert report == "done; wrote angles.md" and usage == {"total_tokens": 900}
    assert len(calls) == 1 and "--conversation" in calls[0] and "c1" in calls[0]
    # a non-empty reply is never nudged
    assert agy_run.report_or_nudge({"response": "ok"}, "m", "c1", run=fake_run) == ("ok", {})
    assert len(calls) == 1


@pytest.mark.parametrize("dur", [0.3, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0])
def test_typing_sfx_any_duration(dur):
    for seed in range(6):
        x = sfx.render("typing", seed=seed, dur=dur)
        assert len(x) > 0


def test_agy_run_stops_cleanly_after_one_pass(tmp_path, monkeypatch):
    monkeypatch.setattr(agy_run, "ROOT", tmp_path)
    (tmp_path / "ep" / "01_research").mkdir(parents=True)
    agy_calls = 0

    def fake_cog(*a):
        if "status" in a:
            return subprocess.CompletedProcess(a, 0, stdout=json.dumps({"episode": {"folder_path": "ep"}}), stderr="")
        if "start" in a:
            return subprocess.CompletedProcess(a, 0, stdout="{}", stderr="")
        return subprocess.CompletedProcess(a, 2, stdout=json.dumps({"ok": False, "errors": ["missing claim"]}), stderr="")

    def fake_sub(argv, **_kw):
        nonlocal agy_calls
        agy_calls += 1
        return subprocess.CompletedProcess(
            argv, 0, stdout=json.dumps({"conversation_id": "conv-1", "status": "SUCCESS", "response": "done"}), stderr=""
        )

    monkeypatch.setattr(agy_run, "cog", fake_cog)
    monkeypatch.setattr(agy_run.subprocess, "run", fake_sub)
    monkeypatch.setattr(agy_run, "agy_supports", lambda _f: True)
    import argparse

    ns = argparse.Namespace(episode="ep001", stage=1, model="gemini-4-hydrogen-high", direction="",
                            timeout="10m", no_finish=False, dry_run=False, json=False)
    assert agy_run.cmd_run(ns) == 2
    assert agy_calls == 1, "one-pass rule forbids auto-retrying Antigravity on stage failure"
