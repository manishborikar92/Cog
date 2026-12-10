"""Plan revision 3, section I: measured anti-repetition, one stage table, a frame-only scene scaffold, a generic
Antigravity runner and the thumbnail's early start."""
from __future__ import annotations

import subprocess
import sys

from cogandcode.cli import scenes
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
    near = f"{0xffff0000ffff0000 ^ 0b111:016x}"                  # 3 bits away
    far = f"{0xffff0000ffff0000 ^ ((1 << VISUAL_REPEAT_MIN_BITS) - 1):016x}"  # exactly the minimum away
    r = visual_check(FakeCursor(old), "ep002", [near, far])
    assert not r["ok"] and len(r["problems"]) == 1 and "key frame 1" in r["problems"][0]
    assert r["recent_directions"][0]["summary"] == "arctic night, ice cyan"
    assert visual_check(FakeCursor(old), "ep002", [far])["ok"]
    assert visual_check(FakeCursor([]), "ep002", [near])["ok"]   # the first Short has nothing to repeat


def test_episode_readme_comes_from_the_stage_table() -> None:
    text = episodes.episode_readme("x")
    assert all(f"| {folder}/ |" in text for folder in episodes.STAGES.values())
    assert "direction.md" in text and "shot_plan.md" in text and "style_brief" not in text
    assert episodes.AUTO_STAGES == {1, 2} and not episodes.AUTO_STAGES & episodes.AGY_STAGES
    assert not set(episodes.CLAUDE_ONLY) & episodes.AGY_STAGES
    assert episodes.EARLY_START == {7: 5}


def test_scene_scaffold_has_captions_and_no_look() -> None:
    layer = scenes.captions_layer("glass")
    assert 'data-composition-id="captions"' in layer and 'plate: "glass"' in layer
    assert "{{" not in layer and "gearIris" not in layer and "cc-finish" not in layer
    assert not hasattr(scenes, "beat_stub") and not hasattr(scenes, "OVERLAY")


def test_generic_agy_runner_refusals(root_dir) -> None:
    def run(*a):
        return subprocess.run([sys.executable, "-m", "cogandcode.cli.agy_run", *a], capture_output=True, text=True, cwd=root_dir)

    p = run("run", "no-such-episode", "1", "--dry-run")
    assert p.returncode == 3 and "automatic" in p.stderr
    p = run("turn", "--skill", "animator", "--message", "x")
    assert p.returncode == 3 and "not one Antigravity may run" in p.stderr
