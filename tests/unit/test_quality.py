"""Quality checks: evidence-cited rubric, story-driven duration script checks, one-pass script lock,
same-day rhythm note, retention-drop finder, and palette anti-repetition."""
from __future__ import annotations

import datetime as dt
import json

import pytest

from cogandcode.cli import cogscript
from cogandcode.cli.cog import RUBRIC, CogError, lock_problems, total_score
from cogandcode.cli.conductor import IST, normalise
from cogandcode.cli.yt import retention_drops

NOW = dt.datetime(2026, 12, 10, 12, 0, tzinfo=IST)


def test_rubric_needs_evidence_for_every_score() -> None:
    assert sum(RUBRIC.values()) == 100
    assert {"story", "clarity", "spectacle", "demand"} <= set(RUBRIC) and "freshness" not in RUBRIC
    good = {k: {"score": 10, "evidence": "x"} for k in RUBRIC}
    assert total_score(good) == 100
    with pytest.raises(CogError, match="evidence"):
        total_score({**good, "demand": 9})
    with pytest.raises(CogError, match="evidence"):
        total_score({**good, "story": {"score": 8, "evidence": "  "}})
    with pytest.raises(CogError, match="outside"):
        total_score({**good, "story": {"score": 11, "evidence": "x"}})


def _script(words_per_beat: int, beats: int, dur: float, *, hook_s: float = 1.8) -> str:
    out = ["# Script: The nozzle trick", "topic: nozzle · pillar: A"]
    for i in range(beats):
        d = hook_s if i == 0 else dur
        out += [
            f"## B{i + 1:02d} · {'hook' if i == 0 else 'payoff'} · {d} s",
            "NARRATOR: " + " ".join(["word"] * words_per_beat),
            "VISUAL: mechanical cutaway view",
        ]
    return "\n".join(out)


def test_story_driven_duration_and_cogscript_storyboard() -> None:
    # Any crisp duration under 180s passes without a fixed 40-60s band or pace A/B quota
    short_12s = cogscript.parse(_script(6, 4, 3.0))
    assert not short_12s["errors"] and short_12s["planned_s"] < 40.0

    long_95s = cogscript.parse(_script(8, 19, 5.0))
    assert not long_95s["errors"] and long_95s["planned_s"] > 60.0

    over_ceiling = cogscript.parse(_script(6, 40, 5.0))
    assert any("180" in e for e in over_ceiling["errors"])

    bad_hook = cogscript.parse(_script(4, 3, 4.0, hook_s=2.6))
    assert any("hook" in e for e in bad_hook["errors"])

    rushed = cogscript.parse(_script(25, 3, 3.0))  # ~575 WPM -> advisory warning, not fixed WPM failure
    assert not rushed["errors"] and any("wpm" in w.lower() for w in rushed["warnings"])

    sb = cogscript.to_storyboard(short_12s)
    assert len(sb["beats"]) == 4 and all({"id", "speaker", "text", "duration_s", "visual"} <= set(b) for b in sb["beats"])


def _scripted(tmp_path, *, read: str | None = "pass"):
    sd = tmp_path / "story"
    sd.mkdir(parents=True)
    (sd / "story.md").write_text("# Story: nozzle trick\n", encoding="utf-8")
    (sd / "script.md").write_text(_script(6, 4, 3.0), encoding="utf-8")
    (sd / "direction.md").write_text("Cool slate lighting transitioning to brass reveal.", encoding="utf-8")
    (sd / "storyboard.json").write_text(json.dumps(cogscript.to_storyboard(cogscript.parse(_script(6, 4, 3.0)))), encoding="utf-8")
    if read is not None:
        (sd / "viewer_read.json").write_text(json.dumps({"verdict": read}), encoding="utf-8")
    return tmp_path


def test_script_lock_needs_one_pass_viewer_read(tmp_path) -> None:
    assert lock_problems(_scripted(tmp_path / "ok")) == []
    assert any("viewer_read" in p for p in lock_problems(_scripted(tmp_path / "missing", read=None)))
    failed = _scripted(tmp_path / "fail", read="fail")
    assert any("flagged" in p for p in lock_problems(failed))
    assert lock_problems(failed, owner=True) == []


def test_same_day_slot_gets_a_rhythm_note() -> None:
    same_day = normalise({"prompt": "p", "publish": {"mode": "schedule", "at_ist": "2026-12-10 21:30"}}, now=NOW)
    assert any("Same-day" in n for n in same_day["notes"])
    later = normalise({"prompt": "p", "publish": {"mode": "schedule", "at_ist": "2026-12-12 21:30"}}, now=NOW)
    assert not any("two days" in n for n in later["notes"])


def test_retention_drops_finds_the_steepest_falls() -> None:
    pts = [
        {"elapsed_ratio": r, "watch_ratio": w, "time_s": r * 50}
        for r, w in ((0, 1.0), (0.05, 0.72), (0.1, 0.70), (0.2, 0.61), (0.3, 0.60))
    ]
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


def test_colour_half_of_the_visual_check(tmp_path) -> None:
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
    shape_only = [{"episode_id": "ep001", "direction_summary": "x", "keyframe_hashes": [h.split(":")[0] for h in old]}]
    assert not any("palette" in p for p in visual_check(_Cur(shape_only), "ep002", same_palette)["problems"])
