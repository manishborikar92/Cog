"""Quality checks: the evidence-cited rubric, the word budget, the script review before script_lock, the
production-rhythm note and the retention-drop finder. All offline."""
import datetime as dt
import json

import pytest

from cogandcode.cli import cogscript
from cogandcode.cli.cog import RUBRIC, CogError, lock_problems, total_score
from cogandcode.cli.conductor import IST, normalise
from cogandcode.cli.yt import retention_drops

NOW = dt.datetime(2026, 12, 10, 12, 0, tzinfo=IST)


def test_rubric_needs_evidence_for_every_score():
    assert sum(RUBRIC.values()) == 100
    assert {"story", "clarity", "spectacle", "demand"} <= set(RUBRIC) and "freshness" not in RUBRIC
    good = {k: {"score": 10, "evidence": "x"} for k in RUBRIC}
    assert total_score(good) == 100
    with pytest.raises(CogError, match="evidence"):
        total_score({**good, "demand": 9})                       # a bare number
    with pytest.raises(CogError, match="evidence"):
        total_score({**good, "story": {"score": 8, "evidence": "  "}})
    with pytest.raises(CogError, match="outside"):
        total_score({**good, "story": {"score": 11, "evidence": "x"}})


def _script(words_per_beat: int, beats: int, dur: float) -> str:
    out = ["# Script: t", "duration_target_s: 50"]
    for i in range(beats):
        out += [f"## B{i + 1:02d} · beat · {dur} s", "NARRATOR: " + " ".join(["word"] * words_per_beat), "VISUAL: v"]
    return "\n".join(out)


def test_word_budget_is_130_wpm():
    over = cogscript.parse(_script(14, 10, 5.0))   # 140 words in 50 s = 168 wpm
    assert any("budget" in e for e in over["errors"])
    ok = cogscript.parse(_script(10, 10, 5.0).replace("## B01 · beat · 5.0 s", "## B01 · beat · 2.0 s"))
    assert not any("budget" in e for e in ok["errors"])          # 100 words in 47 s = 128 wpm


def test_fast_pace_arm_allows_165_wpm():
    fast = _script(13, 10, 5.0).replace("duration_target_s: 50", "duration_target_s: 50 · pace: fast")
    assert not any("budget" in e for e in cogscript.parse(fast)["errors"])     # 130 words in 50 s = 156 wpm
    too_fast = _script(14, 10, 5.0).replace("duration_target_s: 50", "duration_target_s: 50 · pace: fast")
    assert any("budget" in e for e in cogscript.parse(too_fast)["errors"])     # 168 wpm
    bad = _script(10, 10, 5.0).replace("duration_target_s: 50", "duration_target_s: 50 · pace: brisk")
    assert any("pacing A/B" in e for e in cogscript.parse(bad)["errors"])


def _scripted(tmp_path, read="pass"):
    (tmp_path / "04_script").mkdir(parents=True)
    if read:
        (tmp_path / "04_script" / "viewer_read.json").write_text(json.dumps({"verdict": read}), encoding="utf-8")
    return tmp_path


def test_script_lock_needs_the_viewer_read(tmp_path):
    v3 = {"plan_version": 3}
    assert lock_problems(tmp_path, {"plan_version": 2}) == []             # older episodes are untouched
    assert lock_problems(_scripted(tmp_path / "a"), v3) == []              # no pictures needed before the voice
    assert any("viewer_read" in p for p in lock_problems(_scripted(tmp_path / "b", read=None), v3))
    revise = _scripted(tmp_path / "c", read="revise")
    assert any("fresh read" in p for p in lock_problems(revise, v3))      # blocks an auto pass
    assert lock_problems(revise, v3, owner=True) == []                    # the owner may pass over it


def test_same_day_slot_gets_a_rhythm_note():
    same_day = normalise({"prompt": "p", "publish": {"mode": "schedule", "at_ist": "2026-12-10 21:30"}}, now=NOW)
    assert any("two days" in n for n in same_day["notes"])
    later = normalise({"prompt": "p", "publish": {"mode": "schedule", "at_ist": "2026-12-12 21:30"}}, now=NOW)
    assert not any("two days" in n for n in later["notes"])
    assert same_day["plan_version"] == 5


def test_retention_drops_finds_the_steepest_falls():
    pts = [{"elapsed_ratio": r, "watch_ratio": w, "time_s": r * 50}
           for r, w in ((0, 1.0), (0.05, 0.72), (0.1, 0.70), (0.2, 0.61), (0.3, 0.60))]
    drops = retention_drops(pts)
    assert [d["time_s"] for d in drops] == [0, 5.0] and drops[0]["drop"] == pytest.approx(0.28)
    assert retention_drops([]) == []


class _Cur:
    def __init__(self, rows):
        self.rows = rows

    def execute(self, *_):
        pass

    def fetchall(self):
        return self.rows


def test_colour_half_of_the_visual_check(tmp_path):
    """Same palette with a new composition fails on colour; a new palette passes. Old dHash-only rows still work."""
    from PIL import Image, ImageDraw

    from cogandcode.cli.cog import colour_overlap, frame_hashes, visual_check

    def frame(name, bg, fg, box):
        im = Image.new("RGB", (270, 480), bg)
        ImageDraw.Draw(im).rectangle(box, fill=fg)
        im.save(tmp_path / name)
        return str(tmp_path / name)

    navy, cyan, orange, cream = (10, 20, 60), (40, 200, 230), (240, 120, 20), (245, 235, 210)
    old = frame_hashes([frame(f"o{i}.png", navy, cyan, (20 + 40 * i, 60, 150 + 40 * i, 300)) for i in range(3)])
    same_palette = frame_hashes([frame(f"s{i}.png", navy, cyan, (100, 200 + 20 * i, 260, 395 + 20 * i)) for i in range(3)])
    new_palette = frame_hashes([frame(f"n{i}.png", cream, orange, (100, 200 + 20 * i, 260, 395 + 20 * i)) for i in range(3)])
    assert colour_overlap(old[0].split(":")[1], same_palette[0].split(":")[1]) > 0.85
    rows = [{"episode_id": "ep001", "direction_summary": "arctic night", "keyframe_hashes": old}]
    assert any("palette" in p for p in visual_check(_Cur(rows), "ep002", same_palette)["problems"])
    assert not any("palette" in p for p in visual_check(_Cur(rows), "ep002", new_palette)["problems"])
    legacy = [{"episode_id": "ep001", "direction_summary": "x", "keyframe_hashes": [h.split(":")[0] for h in old]}]
    assert not any("palette" in p for p in visual_check(_Cur(legacy), "ep002", same_palette)["problems"])


def _v5_picture(d, plan=True, motion="PASS", review="pass", log=True):
    """Stages 4b and 4c of a v5 episode, from the pilot's real scene plan (it passes plan_check)."""
    from pathlib import Path
    pilot = Path(__file__).resolve().parents[2] / "episodes" / "2026-12-11-dry001-v5-pilot"
    (d / "04b_animatic" / "standin").mkdir(parents=True, exist_ok=True)
    if plan:   # the plan reads its word clock from 04b_animatic/standin/words_aligned.json
        for rel in ("04_script/scene_plan.json", "04b_animatic/standin/words_aligned.json"):
            (d / rel).write_text((pilot / rel).read_text(encoding="utf-8"), encoding="utf-8")
    if log:    # the acting log of the animatic render (direct.mjs log): the acting check and lip-sync score read it
        (d / "04b_animatic" / "acting_log_animatic.jsonl").write_text(
            (pilot / "04b_animatic" / "acting_log_pilot_v5_r3.jsonl").read_text(encoding="utf-8"), encoding="utf-8")
    (d / "04b_animatic" / "animatic.mp4").write_bytes(b"\0")
    if motion:
        (d / "04b_animatic" / "motion.json").write_text(json.dumps({"verdict": motion}), encoding="utf-8")
    if review:
        (d / "04b_animatic" / "frame_review.json").write_text(json.dumps({"verdict": review}), encoding="utf-8")
    return d


def test_v5_script_lock_needs_the_plan_and_the_animatic(tmp_path):
    v5 = {"plan_version": 5}
    assert lock_problems(_v5_picture(_scripted(tmp_path / "a")), v5) == []
    assert any("scene_plan" in p for p in lock_problems(_v5_picture(_scripted(tmp_path / "b"), plan=False), v5))
    assert any("motion gate" in p for p in lock_problems(_v5_picture(_scripted(tmp_path / "c"), motion="FAIL"), v5))
    assert any("acting_log_animatic" in p for p in lock_problems(_v5_picture(_scripted(tmp_path / "f"), log=False), v5))
    revise = _v5_picture(_scripted(tmp_path / "d"), review="revise")
    assert any("blockers or majors" in p for p in lock_problems(revise, v5))
    assert lock_problems(revise, v5, owner=True) == []                    # the owner locks on the animatic
    assert lock_problems(_scripted(tmp_path / "e"), {"plan_version": 3}) == []   # v3 episodes are untouched


def test_delivery_fps_moves_to_30_in_v5():
    from cogandcode.core.episodes import delivery_fps
    assert delivery_fps({"plan_version": 5}) == 30
    assert delivery_fps({"plan_version": 3}) == 60 and delivery_fps(None) == 60


def test_plan_check_catches_a_walk_through_a_building():
    """A walk across the house footprint fails; the same walk round it, or up the steps onto the porch, passes."""
    from cogandcode.qa.plan_check import building_overlaps

    house = {"id": "house", "type": "house_victorian", "at": [-14, 0]}
    plan = {"set": {"pieces": [house]}, "blocking": {"a": [{"t0": 0, "t1": 4, "from": [-3.2, -2.6], "to": [-9.0, -6.2]}]}}
    assert building_overlaps(plan)                                  # cuts the porch corner (the step 7 fault)
    plan["blocking"]["a"][0]["to"] = [-7.5, -10.0]
    assert building_overlaps(plan) == []                            # routed wide of the corner
    plan["blocking"]["a"] = [{"t0": 0, "t1": 1, "from": [-4.6, 0], "to": [-6.0, 0], "y": [0, 0.6]},
                             {"t0": 1, "t1": 2, "from": [-6.0, 0], "to": [-6.8, 2.5], "y": [0.6, 0.6]}]
    assert building_overlaps(plan) == []                            # up the steps and along the porch floor
    plan["blocking"]["a"][1]["y"] = [0, 0]
    assert building_overlaps(plan)                                  # along the porch at ground height: inside it
    house["events"] = [{"t0": -1, "t1": -0.5, "do": "exit", "how": "unbuild"}]
    assert building_overlaps(plan) == []                            # no house, nothing to walk into
