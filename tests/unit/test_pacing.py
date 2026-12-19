"""Pause shaping: scripted pauses are found, opened to their targets, timings follow, and re-runs are stable."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from cogandcode.audio import pacing
from cogandcode.cli import cogscript

SR = 48000

SCRIPT = """# Script: test
## B01 · hook · 2.0 s
NARRATOR: [curious] One word here.
VISUAL: a gear
## B02 · stakes · 4.0 s
NARRATOR: [warmly] Two words... then more. Is it? [pause 0.6] Yes.
VISUAL: a lever
## B03 · twist · 3.0 s
NARRATOR: [dryly] The end.
VISUAL: a spring
"""
# spoken words in order, and the gap (s) the take leaves after each one
WORDS = ["One", "word", "here.", "Two", "words...", "then", "more.", "Is", "it?", "Yes.", "The", "end."]
GAPS = [0.05, 0.05, 0.30, 0.05, 0.15, 0.05, 0.20, 0.05, 0.20, 0.30, 0.05]


def _take(words=WORDS, gaps=GAPS, word_s=0.30, lead=0.2):
    rng = np.random.default_rng(3)
    t, x, timed = lead, [np.zeros(int(lead * SR))], []
    for i, w in enumerate(words):
        n = int(word_s * SR)
        tt = np.arange(n) / SR
        x.append(0.3 * np.sin(2 * np.pi * (140 + 10 * i) * tt))
        timed.append({"word": w, "start": round(t, 3), "end": round(t + word_s, 3)})
        t += word_s
        g = gaps[i] if i < len(gaps) else 0.3
        x.append(1e-5 * rng.standard_normal(int(g * SR)))  # room tone
        t += g
    return np.concatenate(x).astype(np.float32), timed


def test_tokens_mark_what_follows_each_word() -> None:
    toks = pacing.script_tokens(cogscript.parse(SCRIPT))
    kinds = {t.word: (t.after, t.explicit_s) for t in toks}
    assert kinds["here."] == ("beat", None)
    assert kinds["words..."] == ("ellipsis", None)
    assert kinds["more."] == ("sentence", None)
    assert kinds["it?"] == ("question", 0.6)
    assert kinds["Yes."] == ("turn", None)     # next beat is a twist
    assert kinds["end."] == (None, None)       # nothing follows the last word


def test_pauses_open_to_targets_and_speech_is_untouched(monkeypatch) -> None:
    monkeypatch.setattr(pacing, "MAX_ADDED_FRACTION", 1.0)    # a 6 s test take would otherwise hit the 12 % cap
    x, words = _take()
    toks = pacing.script_tokens(cogscript.parse(SCRIPT))
    rows = pacing.gap_table(x, SR, words, toks)
    inserts, _skipped = pacing.plan(rows, len(x) / SR)
    runs = {r["insert_s"]: r["run"] for r in rows if r["insert_s"] is not None}
    y = pacing.splice(x, SR, inserts, runs)
    assert abs((len(y) - len(x)) / SR - sum(i["add_s"] for i in inserts)) < 0.002
    shifted = pacing.shift_doc(words, inserts)
    after = {r["word"]: r for r in pacing.gap_table(y, SR, shifted, toks)}
    assert after["here."]["gap_s"] == pytest.approx(pacing.TARGETS["beat"], abs=0.03)
    assert after["Yes."]["gap_s"] == pytest.approx(pacing.TARGETS["turn"], abs=0.03)
    assert after["more."]["gap_s"] == pytest.approx(pacing.TARGETS["sentence"], abs=0.03)
    assert after["it?"]["gap_s"] == pytest.approx(0.6, abs=0.03)            # [pause 0.6] wins over the question
    # every word's audio is the same samples, just later
    for w0, w1 in zip(words, shifted):
        a, b = round(w0["start"] * SR) + 100, round(w1["start"] * SR) + 100
        assert np.allclose(x[a: a + 2000], y[b: b + 2000])


def test_gaps_are_only_lengthened_and_total_is_capped() -> None:
    x, words = _take(gaps=[0.05, 0.05, 1.0, 0.05, 0.15, 0.05, 0.20, 0.05, 0.20, 0.30, 0.05])
    rows = pacing.gap_table(x, SR, words, pacing.script_tokens(cogscript.parse(SCRIPT)))
    inserts, skipped = pacing.plan(rows, len(x) / SR)
    assert not any(i["word"] == "here." for i in inserts)                      # already longer than 0.75 s
    assert any(s["word"] == "here." and s["reason"] == "already long enough" for s in skipped)
    inserts, _ = pacing.plan(rows, 2.0)                                       # a tiny take: 12 % cap applies
    assert sum(i["add_s"] for i in inserts) <= 0.12 * 2.0 + 0.01


def test_shape_episode_is_stable_on_rerun_and_resets_on_a_new_take(tmp_path: Path, monkeypatch) -> None:
    import soundfile as sf

    from cogandcode.core import episodes

    d = tmp_path / "episodes" / "2026-01-01-ep999"
    (d / "story").mkdir(parents=True)
    (d / "audio" / "voice").mkdir(parents=True)
    (d / "story" / "script.md").write_text(SCRIPT, encoding="utf-8")
    x, words = _take()
    vd = d / "audio" / "voice"
    sf.write(str(vd / "voice.wav"), x, SR, subtype="PCM_24")
    (vd / "voice_timeline.json").write_text(json.dumps({"words": words, "segments": []}), encoding="utf-8")
    (d / "audio" / "cues.json").write_text(json.dumps({"sfx": [{"name": "click", "t": 2.0}]}), encoding="utf-8")
    monkeypatch.setattr(episodes, "episode_dir", lambda eid, root=None: d)

    r1 = pacing.shape_episode("ep999", root=tmp_path)
    assert r1["added_s"] > 0.5 and (vd / "voice.raw.wav").exists() and (vd / "pacing_report.json").exists()
    cue_t = json.loads((d / "audio" / "cues.json").read_text())["sfx"][0]["t"]
    assert cue_t == pacing.shift_time(2.0, r1["inserts"]) and cue_t > 2.0
    r2 = pacing.shape_episode("ep999", root=tmp_path)                        # re-run: same result, no double shift
    assert r2["outputs"] == r1["outputs"]
    assert json.loads((d / "audio" / "cues.json").read_text())["sfx"][0]["t"] == cue_t

    sf.write(str(vd / "voice.wav"), x, SR, subtype="PCM_24")                  # audio rebuilt raw (fresh clone)
    r_clone = pacing.shape_episode("ep999", root=tmp_path)
    assert r_clone["inserts"] == r1["inserts"]
    assert json.loads((d / "audio" / "cues.json").read_text())["sfx"][0]["t"] == cue_t   # timings not shifted twice

    x2, words2 = _take(gaps=[0.05, 0.05, 0.2, 0.05, 0.1, 0.05, 0.1, 0.05, 0.1, 0.2, 0.05])   # a new take
    sf.write(str(vd / "voice.wav"), x2, SR, subtype="PCM_24")
    (vd / "voice_timeline.json").write_text(json.dumps({"words": words2, "segments": []}), encoding="utf-8")
    r3 = pacing.shape_episode("ep999", root=tmp_path)
    assert r3["duration_before_s"] == pytest.approx(len(x2) / SR, abs=0.01)
    raw, _ = sf.read(str(vd / "voice.raw.wav"))
    assert len(raw) == len(x2)


def test_delivery_check_flags_short_beat_pauses_and_passes_opened_ones(tmp_path: Path, monkeypatch) -> None:
    import soundfile as sf

    from cogandcode.audio import delivery

    monkeypatch.setattr(pacing, "MAX_ADDED_FRACTION", 1.0)
    x, words = _take()
    toks = pacing.script_tokens(cogscript.parse(SCRIPT))
    rows = pacing.gap_table(x, SR, words, toks)
    inserts, _ = pacing.plan(rows, len(x) / SR)
    y = pacing.splice(x, SR, inserts, {r["insert_s"]: r["run"] for r in rows if r["insert_s"] is not None})
    (tmp_path / "script.md").write_text(SCRIPT, encoding="utf-8")
    for name, audio, w in (("before", x, words), ("after", y, pacing.shift_doc(words, inserts))):
        sf.write(str(tmp_path / f"{name}.wav"), audio, SR)
        (tmp_path / f"{name}.json").write_text(json.dumps({"words": w}), encoding="utf-8")
    before = delivery.check_file(tmp_path / "before.wav", tmp_path / "before.json", tmp_path / "script.md")["measures"]
    after = delivery.check_file(tmp_path / "after.wav", tmp_path / "after.json", tmp_path / "script.md")["measures"]
    assert before["beat_pause_s"] < delivery.THRESHOLDS["beat_pause_s"][1] <= after["beat_pause_s"]
    assert after["wpm"] < before["wpm"]
