"""Phase 2 (quality plan sections B, C, D, G): the evidence-cited rubric, the word budget, the visual-development
gate before script_lock, the production-rhythm note and the retention-drop finder. All offline."""
import datetime as dt
import json

import pytest

from cogandcode.cli import cogscript
from cogandcode.cli.cog import RUBRIC, CogError, total_score, visdev_problems
from cogandcode.cli.conductor import IST, normalise
from cogandcode.cli.yt import retention_drops

NOW = dt.datetime(2026, 12, 10, 12, 0, tzinfo=IST)


def test_rubric_needs_evidence_for_every_score():
    assert sum(RUBRIC.values()) == 100
    assert {"story", "spectacle", "demand"} <= set(RUBRIC) and "freshness" not in RUBRIC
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


def _visdev(tmp_path, panel="pass", art="pass", frames=3):
    (tmp_path / "06_animation" / "keyframes").mkdir(parents=True)
    (tmp_path / "06_animation" / "animatic").mkdir()
    (tmp_path / "04_script").mkdir()
    (tmp_path / "06_animation" / "shot_plan.md").write_text("shots", encoding="utf-8")
    (tmp_path / "06_animation" / "animatic" / "animatic.mp4").write_bytes(b"\0" * 10)
    for i in range(frames):
        (tmp_path / "06_animation" / "keyframes" / f"k{i}.png").write_bytes(b"\0" * 10)
    if panel:
        (tmp_path / "04_script" / "panel_review.json").write_text(json.dumps({"verdict": panel}), encoding="utf-8")
    if art:
        (tmp_path / "04_script" / "art_review.json").write_text(json.dumps({"verdict": art}), encoding="utf-8")
    return tmp_path


def test_visdev_gate(tmp_path):
    v3 = {"plan_version": 3}
    assert visdev_problems(tmp_path, {"plan_version": 2}) == []           # older episodes are untouched
    assert visdev_problems(_visdev(tmp_path / "a"), v3) == []
    probs = visdev_problems(_visdev(tmp_path / "b", art=None, frames=2), v3)
    assert any("keyframes" in p for p in probs) and any("art_review" in p for p in probs)
    revise = _visdev(tmp_path / "c", panel="revise")
    assert any("revisions" in p for p in visdev_problems(revise, v3))     # blocks an auto pass
    assert visdev_problems(revise, v3, owner=True) == []                  # the owner may pass over it


def test_same_day_slot_gets_a_rhythm_note():
    same_day = normalise({"prompt": "p", "publish": {"mode": "schedule", "at_ist": "2026-12-10 21:30"}}, now=NOW)
    assert any("two days" in n for n in same_day["notes"])
    later = normalise({"prompt": "p", "publish": {"mode": "schedule", "at_ist": "2026-12-12 21:30"}}, now=NOW)
    assert not any("two days" in n for n in later["notes"])
    assert same_day["plan_version"] == 3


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
