"""Phase 1d checks (plan of record step 6): each fails on a planted fault and passes on the pilot (pilot_v5_r3)."""
from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path

import pytest

from cogandcode.core.paths import repo_root
from cogandcode.qa import acting_check, framing, plan_check

EP = repo_root() / "episodes" / "2026-12-11-dry001-v5-pilot"
PLAN = EP / "04_script" / "scene_plan.json"
LOG = EP / "04b_animatic" / "acting_log_pilot_v5_r3.jsonl"
WORDS = EP / "04b_animatic" / "standin" / "words_aligned.json"

pytestmark = pytest.mark.skipif(not (PLAN.exists() and LOG.exists() and WORDS.exists()), reason="pilot data not on disk")


@pytest.fixture
def plan():
    return json.loads(PLAN.read_text(encoding="utf-8"))


@pytest.fixture
def write_plan(tmp_path):
    """Write a (mutated) plan where plan_check finds its word clock."""
    (tmp_path / "04b_animatic" / "standin").mkdir(parents=True)
    shutil.copy(WORDS, tmp_path / "04b_animatic" / "standin" / "words_aligned.json")
    (tmp_path / "04_script").mkdir()

    def go(p: dict) -> Path:
        f = tmp_path / "04_script" / "scene_plan.json"
        f.write_text(json.dumps(p), encoding="utf-8")
        return f
    return go


def fails_of(write_plan, p):
    return plan_check.check(write_plan(p))[0]


# ------------------------------------------------------------------ plan_check
def test_plan_check_passes_on_the_pilot():
    assert plan_check.check(PLAN)[0] == []


def test_character_jump_is_caught(plan, write_plan):
    plan["blocking"]["randall"][1]["at"] = [-1, -3]                 # a stand that starts 3 m from where the walk ended
    assert any("randall jumps" in f for f in fails_of(write_plan, plan))


def test_walk_over_speed_is_caught(plan, write_plan):
    plan["blocking"]["randall"][0]["t1"] = 7.0                      # 8.9 m in 0.8 s
    assert any("m/s" in f for f in fails_of(write_plan, plan))


def test_prop_jump_is_caught(plan, write_plan):
    pr = plan["acting"]["randall"]["props"][0]
    pr["events"] = [{"t": 21.0, "at": [0, 0, 0]}, {"t": 21.5, "at": [10, 0, 0]}]
    assert any("prop lantern jumps" in f for f in fails_of(write_plan, plan))


def test_set_piece_pop_is_caught(plan, write_plan):
    piece = next(p for p in plan["set"]["pieces"] if p.get("events"))
    del piece["events"][0]["how"]
    assert any("has no \"how\"" in f for f in fails_of(write_plan, plan))


def test_prop_held_by_an_absent_holder_is_caught(plan, write_plan):
    plan["acting"]["surveyor"]["props"][0]["show"] = [2.0, 18.7]    # the surveyor walks in at 10.6
    assert any("not on screen" in f for f in fails_of(write_plan, plan))


def test_resting_prop_pop_without_cause_is_caught(plan, write_plan):
    pr = plan["acting"]["randall"]["props"][0]
    pr.pop("note")
    assert any("pops in" in f for f in fails_of(write_plan, plan))


def test_line_of_action_crossing_is_caught(plan, write_plan):
    plan["scenes"][0]["camera"][4]["pos"][2] = 0.6
    assert any("crosses the line of action" in f for f in fails_of(write_plan, plan))


def test_a_cut_that_flips_the_line_is_caught(plan, write_plan):
    plan["scenes"][1]["line_of_action"]["camera_side"] = "north"
    assert any("jumps the line of action" in f for f in fails_of(write_plan, plan))


def test_named_subject_size_is_caught(plan, write_plan):
    key = next(k for s in plan["scenes"] for k in s["camera"] if k["t"] == 16.8)
    key["size"] = "WS"                                              # Randall fills 11 % of the frame: not a wide shot
    assert any("16.8" in f and "WS" in f for f in fails_of(write_plan, plan))


# ------------------------------------------------------------------ framing
def test_framing_passes_on_the_pilot():
    assert framing.check(PLAN)[0] == []


def test_face_in_the_caption_band_is_caught(plan, write_plan):
    key = next(k for s in plan["scenes"] for k in s["camera"] if k["t"] == 16.8)
    key["look"][1] += 0.7                                           # the camera tilts up: the face drops into the captions
    f = framing.check(write_plan(plan))[0]
    assert any("caption band" in m for m in f)


def test_subject_out_of_the_subject_band_is_caught(plan, write_plan):
    key = next(k for s in plan["scenes"] for k in s["camera"] if k["t"] == 16.8)
    key["look"][1] -= 1.0                                          # the face rises above y 0.22
    f = framing.check(write_plan(plan))[0]
    assert any("subject randall" in m for m in f)


# ------------------------------------------------------------------ acting check
def lines():
    return [json.loads(ln) for ln in LOG.read_text(encoding="utf-8").splitlines() if ln.strip()]


def write_log(tmp_path, rows):
    f = tmp_path / "log.jsonl"
    f.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return f


def test_acting_passes_on_the_pilot():
    rep = acting_check.check(LOG, WORDS, PLAN)
    assert rep["verdict"] == "PASS", rep["fails"]
    assert rep["lip_sync_words"] >= 6


def test_foot_slide_is_caught(tmp_path):
    rows = lines()
    run = [r for r in rows if r["id"] == "randall" and r["feet"]["R"]["contact"] and r["feet"]["R"]["phase"] == "flat" and 10 < r["t"] < 12]
    for i, r in enumerate(run):
        r["feet"]["R"]["at"][0] += 0.002 * i                         # the planted foot drifts 2 mm a frame
    rep = acting_check.check(write_log(tmp_path, rows))
    assert any("foot slides" in m for m in rep["fails"])


def test_rig_fault_is_caught(tmp_path):
    rows = lines()
    rows[300]["faults"] = [{"kind": "elbow_through_torso"}]
    assert any("elbow_through_torso" in m for m in acting_check.check(write_log(tmp_path, rows))["fails"])


def test_too_many_unreached_feet_are_caught(tmp_path):
    rows = [r for r in lines() if r["id"] == "randall"]
    for r in rows[:15]:
        r["faults"] = [{"kind": "foot_unreached", "side": "L", "by": 0.02}]
    assert any("foot_unreached" in m for m in acting_check.check(write_log(tmp_path, rows))["fails"])


def test_gesture_without_expression_is_caught(tmp_path):
    rows = lines()
    for r in rows:
        if r["id"] == "randall" and 15.0 <= r["t"] <= 18.0:
            r["expr"] = "neutral"
    assert any("neutral face" in m for m in acting_check.check(write_log(tmp_path, rows))["fails"])


def test_expression_without_gesture_is_caught(tmp_path):
    rows = lines()
    for r in rows:
        if r["id"] == "randall" and 18.0 <= r["t"] <= 21.0:        # strip the slump
            r["presets"] = []
    assert any("no gesture" in m for m in acting_check.check(write_log(tmp_path, rows))["fails"])


def test_open_lips_on_mbp_are_caught(tmp_path):
    rows = lines()
    for r in rows:
        if r["mouth"] == "MBP":
            r["closed"] = False
    assert any("m/b/p" in m for m in acting_check.check(write_log(tmp_path, rows))["fails"])


def test_one_frame_closure_is_caught(tmp_path):
    rows = lines()
    seen = 0
    for r in rows:
        if r["mouth"] == "MBP" and r["closed"]:
            seen += 1
            r["closed"] = seen % 2 == 1                              # every other frame: a flutter, 1 frame at a time
    rep = acting_check.check(write_log(tmp_path, rows))
    assert any("m/b/p" in m for m in rep["fails"])


# ------------------------------------------------------------------ lip sync
def shifted_words(tmp_path, dt):
    ws = json.loads(WORDS.read_text(encoding="utf-8"))
    for w in ws:
        w["s"] += dt
    f = tmp_path / "w.json"
    f.write_text(json.dumps(ws), encoding="utf-8")
    return f


def test_mouth_too_early_is_caught(tmp_path):
    rep = acting_check.check(LOG, shifted_words(tmp_path, 0.12))     # the voice is 120 ms later than the mouths
    assert any("before the word" in m for m in rep["fails"])


def test_mouth_too_late_is_caught(tmp_path):
    rep = acting_check.check(LOG, shifted_words(tmp_path, -0.2))     # the voice is 200 ms earlier than the mouths
    assert any("after the word" in m for m in rep["fails"])


def test_missing_mouth_track_is_caught(tmp_path):
    rows = lines()
    for r in rows:
        if r["id"] == "randall" and r["t"] > 16.5:
            r["word"] = None
    rep = acting_check.check(write_log(tmp_path, rows), WORDS, PLAN)
    assert any("no mouth shape" in m for m in rep["fails"])


# ------------------------------------------------------------------ the motion gate inside cog-qa
MOTION_PILOT = EP / "04b_animatic" / "motion_pilot_v5_r3.json"


def test_motion_gate_in_qa_passes_on_the_pilot_measure():
    from cogandcode.qa.run_qa import motion_gate_result
    m = json.loads(MOTION_PILOT.read_text(encoding="utf-8"))
    ok, value, _want, _detail = motion_gate_result(Path("pilot.mp4"), measure=lambda f: m)
    assert ok and value.startswith("PASS")


def test_motion_gate_in_qa_fails_on_a_planted_still_camera():
    from cogandcode.qa.run_qa import motion_gate_result
    m = json.loads(MOTION_PILOT.read_text(encoding="utf-8"))
    m.update(still_share=0.6, speed_median_fws=0.0)
    ok, _v, _w, detail = motion_gate_result(Path("still.mp4"), measure=lambda f: m)
    assert not ok and "median camera speed" in detail


def test_motion_gate_in_qa_fails_when_it_cannot_measure():
    from cogandcode.qa.run_qa import motion_gate_result

    def boom(f):
        raise FileNotFoundError("ffmpeg")
    ok, value, _w, _d = motion_gate_result(Path("x.mp4"), measure=boom)
    assert not ok and value == "could not measure"


def test_run_qa_adds_a_blocker_for_a_failed_motion_gate(monkeypatch):
    """run() puts the gate in as a blocker, so a FAIL fails the whole QA verdict."""
    import inspect
    from cogandcode.qa import run_qa
    src = inspect.getsource(run_qa.run)
    assert 'add("motion_gate", "motion_gate", "blocker", ok' in src
    assert "motion_gate: bool = False" in src


# ------------------------------------------------------------------ cog validate wiring
def _episode(tmp_path, plan=None, log_lines=None):
    d = tmp_path / "ep"
    (d / "04_script").mkdir(parents=True)
    (d / "04b_animatic" / "standin").mkdir(parents=True)
    (d / "04_script" / "scene_plan.json").write_text(json.dumps(plan) if plan else PLAN.read_text(encoding="utf-8"), encoding="utf-8")
    shutil.copy(WORDS, d / "04b_animatic" / "standin" / "words_aligned.json")
    if log_lines is None:
        shutil.copy(LOG, d / "04b_animatic" / "acting_log_animatic.jsonl")
    else:
        (d / "04b_animatic" / "acting_log_animatic.jsonl").write_text("\n".join(log_lines), encoding="utf-8")
    return d


def test_validate_machine_checks_pass_on_the_pilot(tmp_path):
    from cogandcode.cli.cog import v5_machine_checks
    assert v5_machine_checks(_episode(tmp_path), "animatic") == []


def test_validate_machine_checks_catch_a_bad_log_and_a_missing_log(tmp_path):
    from cogandcode.cli.cog import v5_machine_checks
    rows = [json.loads(x) for x in LOG.read_text(encoding="utf-8").splitlines()]
    for r in rows:
        if r["mouth"] == "MBP":
            r["closed"] = False
    d = _episode(tmp_path, log_lines=[json.dumps(r) for r in rows])
    assert any("acting check" in e for e in v5_machine_checks(d, "animatic"))
    assert any("acting_log_draft.jsonl is missing" in e for e in v5_machine_checks(d, "draft"))


def test_validate_machine_checks_catch_a_bad_framing(tmp_path, plan):
    from cogandcode.cli.cog import v5_machine_checks
    key = next(k for s in plan["scenes"] for k in s["camera"] if k["t"] == 16.8)
    key["look"][1] += 0.7
    assert any("framing check" in e for e in v5_machine_checks(_episode(tmp_path, plan), "animatic"))
