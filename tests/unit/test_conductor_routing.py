"""Run-plan validation (routing, gates, paid/public steps) and the 3-layer refusal enforcement."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys

from cogandcode.cli import agy_run
import datetime as dt
from zoneinfo import ZoneInfo

import pytest

from cogandcode.cli.conductor import PlanError, episode_options, normalise


IST = ZoneInfo("Asia/Kolkata")
NOW = dt.datetime(2026, 12, 9, 12, 0, tzinfo=IST)


def _plan(**kw):
    return normalise({"prompt": "make a Short", **kw}, now=NOW)


def test_run_plan_rules() -> None:
    # defaults: topic pick auto, script lock and final approval pause; stages 1-2 automatic
    r = _plan()
    assert r["gates"] == {"topic_pick": "auto", "script_lock": "pause", "final_approval": "pause"}
    assert r["stages"] == list(range(1, 10)) and r["runners"][1] == r["runners"][2] == "auto"
    assert r["plan_version"] == 3 and len(r["paid_or_public"]) == 2

    # routing: Antigravity is declined for audio, animation and QA in one line each
    r = _plan(runners={"3": "antigravity", "5": "antigravity", "6": "antigravity", "8": "antigravity"})
    assert r["runners"][3] == "antigravity" and all(r["runners"][s] == "claude" for s in (5, 6, 8))
    assert sum("Antigravity can't run" in n for n in r["notes"]) == 3 and all(chr(10) not in n for n in r["notes"])
    assert _plan(runners={"7": "antigravity"})["runners"][7] == "antigravity"

    # stop points, animatic and nothing paid before the voice
    r = _plan(stop_after=4)
    assert r["stages"] == [1, 2, 3, 4] and not r["paid_or_public"]
    assert _plan(animatic=True)["stop_after"] == 4

    # publishing: a slot in the past is refused, a dry run never uploads, 'none' means no upload
    assert _plan(publish={"mode": "schedule", "at_ist": "2026-12-09 21:30"})["publish"]["at_ist"] == "2026-12-09 21:30"
    with pytest.raises(PlanError, match="in the past"):
        _plan(publish={"at_ist": "2026-12-09 09:00"})
    with pytest.raises(PlanError, match="YYYY-MM-DD"):
        _plan(publish={"at_ist": "tomorrow 6 pm"})
    assert _plan(kind="dry_run")["publish"]["mode"] == "none"
    r = _plan(publish={"mode": "none"}, wordless=True)
    assert not r["paid_or_public"] and "no upload" in r["summary"]

    # held for approval: an auto final approval is announced, a paused one is the default
    assert any("uploads after a clean QA" in n for n in _plan(gates={"final_approval": "auto"})["notes"])

    # every problem is reported at once
    with pytest.raises(PlanError) as e:
        normalise({"prompt": "", "pillar": "Z", "gates": {"script_lock": "maybe"}}, now=NOW)
    assert all(k in str(e.value) for k in ("prompt", "pillar", "gates.script_lock"))

    # what the episode row stores: explicit gates, so cog episode new can't drift from the plan
    o = episode_options(_plan(gates={"script_lock": "auto"}, publish={"at_ist": "2026-12-20 18:30"}))
    assert o["gates"]["script_lock"] == "auto" and o["publish_at"] == "2026-12-20 18:30" and o["plan_version"] == 3


def test_cli_layers_refuse_antigravity_for_claude_only_stages(root_dir) -> None:
    for s in (5, 6, 8):
        p = subprocess.run(
            [sys.executable, "-m", "cogandcode.cli.cog", "stage", "start", "no-such-episode", str(s), "--runner", "antigravity"],
            capture_output=True,
            text=True,
            cwd=root_dir,
        )
        assert p.returncode != 0 and "Claude Code only" in (p.stderr + p.stdout)

        p = subprocess.run(
            [sys.executable, "-m", "cogandcode.cli.agy_run", "run", "no-such-episode", str(s), "--dry-run"],
            capture_output=True,
            text=True,
            cwd=root_dir,
        )
        assert p.returncode != 0 and "Claude" in (p.stderr + p.stdout)


def test_install_permissions_dry_run_and_merge(tmp_path, monkeypatch) -> None:
    proj_dir = tmp_path / ".gemini" / "config" / "projects"
    proj_dir.mkdir(parents=True)
    target = proj_dir / "p.json"
    fake_root = tmp_path / "repo"
    fake_root.mkdir()
    seed = {
        "projectResources": {"resources": [{"gitFolder": {"folderUri": fake_root.as_uri()}}]},
        "permissionGrants": {
            "permissionGrants": {
                "allow": ["command(git status)"],
                "deny": ["command(git push)"],
            }
        },
    }
    target.write_text(json.dumps(seed), encoding="utf-8")
    monkeypatch.setattr(agy_run, "ROOT", fake_root)
    monkeypatch.setattr(agy_run.Path, "home", classmethod(lambda cls: tmp_path))

    assert agy_run.cmd_install_permissions(argparse.Namespace(dry_run=True)) == 0
    assert not target.with_suffix(".json.bak").exists(), "dry-run must not write backup"
    assert agy_run.cmd_install_permissions(argparse.Namespace(dry_run=False)) == 0
    assert target.with_suffix(".json.bak").exists()

    written = json.loads(target.read_text(encoding="utf-8"))["permissionGrants"]["permissionGrants"]
    assert "command(git status)" in written["allow"]
    assert "command(.venv\\Scripts\\cog.exe)" in written["allow"]
    assert "command(git push)" in written["deny"]
    assert "command(.venv\\Scripts\\cog-qa.exe)" in written["deny"]
