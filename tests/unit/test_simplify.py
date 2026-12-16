"""Measured anti-repetition, lean 6-stage table, one-pass Antigravity routing, and parallel thumbnail."""
from __future__ import annotations

import subprocess
import sys

from cogandcode.cli.cog import VISUAL_REPEAT_MIN_BITS, visual_check
from cogandcode.core import episodes


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows

    def execute(self, *_):
        pass

    def fetchall(self):
        return self.rows


def test_visual_check_is_measured_not_taxonomic() -> None:
    old = [{"episode_id": "ep001", "direction_summary": "arctic night, ice cyan", "keyframe_hashes": ["ffff0000ffff0000"]}]
    near = f"{0xffff0000ffff0000 ^ 0b111:016x}"
    far = f"{0xffff0000ffff0000 ^ ((1 << VISUAL_REPEAT_MIN_BITS) - 1):016x}"
    r = visual_check(FakeCursor(old), "ep002", [near, far])
    assert not r["ok"] and len(r["problems"]) == 1 and "key frame 1" in r["problems"][0]
    assert r["recent_directions"][0]["summary"] == "arctic night, ice cyan"
    assert visual_check(FakeCursor(old), "ep002", [far])["ok"]
    assert visual_check(FakeCursor([]), "ep002", [near])["ok"]


def test_episode_readme_comes_from_the_stage_table() -> None:
    text = episodes.episode_readme("x")
    assert all(f"| {folder}/ |" in text for folder in episodes.STAGES.values())
    assert f"| {episodes.THUMBNAIL_DIR}/ |" in text and "| retro.md |" in text
    assert "direction.md" in text and "shot_plan.md" in text and "style_brief" not in text
    assert episodes.AGY_RUN_STAGES == {1, 7}
    assert set(episodes.CLAUDE_ONLY) == {2, 3, 4, 5, 6}
    assert not set(episodes.CLAUDE_ONLY) & episodes.AGY_RUN_STAGES


def test_generic_agy_runner_refusals(root_dir) -> None:
    def run(*a):
        return subprocess.run([sys.executable, "-m", "cogandcode.cli.agy_run", *a], capture_output=True, text=True, cwd=root_dir)

    p = run("run", "no-such-episode", "3", "--dry-run")
    assert p.returncode == 3 and "Claude" in p.stderr
    p = run("turn", "--skill", "animator", "--message", "x")
    assert p.returncode == 3 and "not one Antigravity may run" in p.stderr
