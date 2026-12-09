"""Conductor routing, control phrases, and 3-layer refusal enforcement."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys

from cogandcode.cli import agy_run
from cogandcode.cli.conductor import plan


def test_control_phrases_and_routing_plan() -> None:
    r = plan("Make a Short about how elevators pick a floor. Use Antigravity for audio and animation.")
    assert all(r["runners"][s] == "claude" for s in (5, 6))
    assert len(r["notes"]) == 1 and "\n" not in r["notes"][0]
    assert "Antigravity can't run audio or animation/VFX" in r["notes"][0]

    r = plan("Make a Short about QR codes, use Antigravity for research, script and QA, no review needed.")
    assert r["runners"][3] == "antigravity" and r["runners"][4] == "antigravity"
    assert r["runners"][7] == "claude" and any("QA" in n for n in r["notes"])
    assert r["gates"] == {"topic_pick": "auto", "script_lock": "auto", "final_approval": "auto"}

    r = plan("Use Antigravity for everything.")
    assert [s for s, v in r["runners"].items() if v == "antigravity"] == [1, 2, 3, 4, 8]
    assert "audio, animation/VFX or QA" in r["notes"][0]

    r = plan("Make a Short about a hidden everyday mechanism. Stop before audio.")
    assert r["options"].get("stop_after") == 4 and r["stages"] == [1, 2, 3, 4]
    assert r["gates"]["script_lock"] == "pause" and not r["paid_or_public"]
    assert r["topic_hint"] == "a hidden everyday mechanism"

    r = plan("Let me pick the topic. A 90 second wordless Short in pillar C, blueprint style, don't upload.")
    assert r["options"].get("pick_topic") and r["gates"]["topic_pick"] == "pause"
    assert r["options"].get("wordless") and r["options"].get("publish") == "none"
    assert r["duration"] == 90 and r["pillar"] == "C" and r["options"].get("family") == "blueprint-cutaway"

    r = plan("Make a Short about tides and schedule it for 2026-12-20 18:30")
    assert r["options"].get("publish_at") == "2026-12-20 18:30" and r["paid_or_public"]

    r = plan("Make a Short about door closers, no review needed, publish tomorrow 6 pm.")
    assert r["options"].get("publish_at") == "tomorrow 6 pm" and r["gates"]["final_approval"] == "auto"

    r = plan("Make a Short about door closers. Stop before publishing.")
    assert "publish_at" not in r["options"] and r["options"].get("stop_after") == 7


def test_cli_layers_refuse_antigravity_for_claude_only_stages(root_dir) -> None:
    for s in (5, 6, 7):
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
