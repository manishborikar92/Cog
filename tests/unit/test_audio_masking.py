"""Per-word masking check (G-19): an SFX on top of a word is caught at stage 5."""
from __future__ import annotations

import json

import numpy as np

from cogandcode.audio import sfx
from cogandcode.audio.dsp import SR, Bus, write_wav
from cogandcode.audio.masking import check_files, word_masking
from tests.unit import _audio_helpers as standin

WORDS = [
    {"word": "one", "start": 0.6, "end": 1.0},
    {"word": "two", "start": 1.4, "end": 1.8},
    {"word": "three", "start": 2.2, "end": 2.7},
]


def _voice(total: float = 3.5) -> np.ndarray:
    return standin.babble([(w["start"], w["end"]) for w in WORDS], seed=4, total=total)


def _sfx(gain_db: float, at: float, total: float = 3.5) -> np.ndarray:
    bus = Bus(total)
    bus.add(sfx.render("data_stream", seed=1, dur=0.5), at, gain_db)
    return bus.x


def test_loud_sfx_on_a_word_is_masked_and_quiet_one_is_not() -> None:
    v = _voice()
    rows = {r["word"]: r for r in word_masking(v, _sfx(0.0, 1.35), WORDS)}
    assert "two" in rows and rows["two"]["level"] == "masked", rows
    assert "one" not in rows and "three" not in rows, "words with no SFX under them must be skipped"
    quiet = {r["word"]: r for r in word_masking(v, _sfx(-40.0, 1.35), WORDS)}
    assert all(r["level"] == "clear" for r in quiet.values()), quiet


def test_check_files_reads_a_voice_timeline(tmp_path) -> None:
    write_wav(tmp_path / "voice.wav", _voice())
    write_wav(tmp_path / "sfx.wav", _sfx(0.0, 2.15))
    tl = {"segments": [{"id": "S001", "beat": "B01", "words": WORDS}]}
    (tmp_path / "voice_timeline.json").write_text(json.dumps(tl), encoding="utf-8")
    r = check_files(tmp_path / "voice.wav", tmp_path / "sfx.wav", tmp_path / "voice_timeline.json")
    assert r["words"] == 3 and not r["pass"]
    assert [m["word"] for m in r["masked"]] == ["three"] and r["masked"][0]["beat"] == "B01"
    ok = check_files(tmp_path / "voice.wav", tmp_path / "sfx.wav", tmp_path / "voice_timeline.json", sfx_gain_db=-45)
    assert ok["pass"] and not ok["masked"]
    assert len(np.zeros(SR)) == SR
