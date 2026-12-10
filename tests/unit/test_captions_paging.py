"""Caption paging (G-19): render/brand/captions.js keeps phrases on one cue, within the layout limits.

Runs the component's grouping in Node (CC.groupWords) on timed word lists like a voice timeline."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CAPTIONS = ROOT / "render" / "brand" / "captions.js"
MAX_LINE, GAP_BREAK = 18, 0.6

HARNESS = r"""
const fs = require("fs");
global.window = {};
eval(fs.readFileSync(process.argv[1], "utf8"));
const runs = JSON.parse(fs.readFileSync(0, "utf8"));
const out = runs.map((words) => window.CC.groupWords(words).map((cue) => cue.map((line) => line.map((w) => w.word))));
process.stdout.write(JSON.stringify(out));
"""


def timed(text: str, t0: float = 0.0, pauses: dict[int, float] | None = None) -> list[dict]:
    """Words at 0.3 s each with 0.08 s gaps; pauses = {word index: extra gap before it}."""
    out, t = [], t0
    for i, w in enumerate(text.split()):
        t += (pauses or {}).get(i, 0.0)
        out.append({"word": w, "start": round(t, 3), "end": round(t + 0.3, 3)})
        t += 0.38
    return out


def page(*runs: list[dict]) -> list[list[list[str]]]:
    p = subprocess.run(["node", "-e", HARNESS, str(CAPTIONS)], input=json.dumps(list(runs)), capture_output=True,
                       text=True, timeout=60, check=False)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


def cue_texts(cues) -> list[str]:
    return [" ".join(w for line in cue for w in line) for cue in cues]


def same_cue(cues, phrase: str) -> bool:
    return any(phrase in t for t in cue_texts(cues))


PHRASES = [
    ("But it sagged above minus fifteen degrees.", "minus fifteen degrees."),
    ("Against bullets it was nearly as strong as concrete.", "nearly as strong as concrete."),
    ("In twenty twenty-six, scientists in Jerusalem rebuilt it: nano cellulose, plus a protein.", "twenty twenty-six,"),
    ("Ten times stronger than plain ice.", "stronger than plain ice."),
    ("The ice held at minus fifteen degrees for six hundred days.", "six hundred days."),
    ("The deck sagged by nearly two metres in the summer heat.", "by nearly two metres"),
    ("A protein that glues every fibre to the ice.", "every fibre"),
]

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js not installed")


@needs_node
def test_phrases_stay_on_one_cue_within_the_limits() -> None:
    runs = [timed(s) for s, _ in PHRASES]
    for (sentence, phrase), cues in zip(PHRASES, page(*runs)):
        assert same_cue(cues, phrase), f"{phrase!r} split across cues: {cue_texts(cues)}"
        assert " ".join(cue_texts(cues)) == sentence, "words lost or reordered"
        for cue in cues:
            assert 1 <= len(cue) <= 2, f"cue with {len(cue)} lines: {cue}"
            for line in cue:
                assert len(" ".join(line)) <= MAX_LINE or len(line) == 1, f"line over {MAX_LINE} chars: {line}"


@needs_node
def test_no_orphan_after_a_colon_and_breaks_prefer_punctuation() -> None:
    (cues,) = page(timed("In twenty twenty-six, scientists in Jerusalem rebuilt it: nano cellulose, plus a protein."))
    texts = cue_texts(cues)
    assert not any(t.startswith("it:") for t in texts), texts
    assert all(not t.split()[-1] in {"a", "the", "of", "minus", "nearly", "plus"} for t in texts), texts


@needs_node
def test_sentence_ends_and_pauses_still_break_and_paging_is_deterministic() -> None:
    words = timed("This ice won't shatter. Watch the crack.") + timed("It bends.", t0=10.0)
    pause = timed("So they froze wood pulp into it", pauses={3: GAP_BREAK + 0.1})
    a, b = page(words, pause)
    assert cue_texts(a) == ["This ice won't shatter.", "Watch the crack.", "It bends."]
    assert cue_texts(b)[0] == "So they froze", cue_texts(b)
    assert page(words, pause) == [a, b], "paging is not deterministic"
