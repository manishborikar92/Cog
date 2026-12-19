"""performance.py: does a narration script direct a human-sounding eleven_v4 read? (0 credits, before script_lock)

eleven_v4 reads the text it is given the way a voice actor reads a page: the words, the punctuation and the
[audio tags] are the direction. A tag colours every word after it until the next tag, so a script with two tags
is read in two moods, and a script with none is read in the voice's default "announcer" delivery. This check
reads the parsed script (`cogscript.parse`) and asks for a performance that changes where the story changes:

errors (block script_lock):
  - a tag that is a stage direction or sound cue the model will not perform ([grinning], [music], [pacing] ...)
    or a hyphenated tag ([high-pitched]: write [high voice]); SSML is already refused by cog-script
  - a twist or payoff beat with no tag of its own: the turn is read in the tone of the beat before it
  - fewer tags than one per two narrated beats: the read has no direction
  - tags packed denser than one per 4 spoken words: the read turns into a list of moods

warnings (review before the lock):
  - a beat whose arc changes from the previous beat without a tag (the old mood carries over)
  - the same tag more than twice, or more than two reaction sounds ([laughs], [sighs] ...), which sound canned
  - more than three CAPITALISED emphasis words, or none in a script over 30 s
  - a sentence over 26 words (no breath) or with three or more numbers (reads as a list)
  - more than two ElevenLabs pause tags, or [slowly] more than once: pause lengths are set after the take by
    cogandcode.audio.pacing (write [pause N] where a pause must be exact), and a slowed read drags

The rules come from ElevenLabs' eleven_v4 guidance (docs/reference/voice-direction.md) and the ep004 tests.
"""
from __future__ import annotations

import re

TAG_RE = re.compile(r"\[([^\]]+)\]")
NON_PERFORMED = {
    "grinning", "smiling", "smirking", "nodding", "pacing", "standing", "sitting", "walking", "pointing",
    "leaning", "looking", "winking", "music", "beat", "pause for effect", "camera", "cut", "visual",
}
REACTIONS = {"laughs", "laughs softly", "laughs harder", "chuckles", "giggles", "sighs", "exhales", "gasps",
             "clears throat", "snorts", "scoffs"}
PAUSE_TAGS = {"short pause", "pause", "long pause"}
NUMBER_WORDS = re.compile(
    r"\b(\d[\d,.]*|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|"
    r"sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|"
    r"million|billion|half|quarter)\b", re.IGNORECASE)
TURN_ARCS = ("twist", "payoff")


def number_groups(sentence: str) -> int:
    """How many separate numbers a sentence says ("two hundred and twenty-five" is one)."""
    groups, inside = 0, False
    for tok in re.findall(r"[A-Za-z0-9,.]+", sentence.replace("-", " ")):
        t = tok.strip(",.")
        if NUMBER_WORDS.fullmatch(t):
            if not inside:
                groups += 1
            inside = True
        elif inside and t.lower() == "and":
            continue
        else:
            inside = False
    return groups


def _tags(text: str) -> list[str]:
    return [t.strip().lower() for t in TAG_RE.findall(text)]


def _spoken(text: str) -> str:
    return re.sub(r"\s{2,}", " ", TAG_RE.sub(" ", text)).strip()


def check(parsed: dict) -> dict:
    """Return {"errors", "warnings", "stats"} for a cogscript.parse() result."""
    beats = [b for b in parsed["beats"] if any(ln.speaker == "NARRATOR" and ln.speech for ln in b.lines)]
    errors: list[str] = []
    warnings: list[str] = []
    if not beats:
        return {"errors": errors, "warnings": warnings, "stats": {"narrated_beats": 0}}

    all_tags: list[str] = []
    words_total = 0
    caps = 0
    prev_arc = None
    per_beat = {}
    for b in beats:
        text = " ".join(ln.speech for ln in b.lines if ln.speaker == "NARRATOR")
        tags = _tags(text)
        spoken = _spoken(text)
        words = spoken.split()
        words_total += len(words)
        all_tags += tags
        per_beat[b.id] = tags
        caps += sum(1 for w in words if len(re.sub(r"[^A-Za-z]", "", w)) >= 2 and re.sub(r"[^A-Za-z]", "", w).isupper()
                    and re.sub(r"[^A-Za-z]", "", w) not in ("I", "OK", "TV", "US", "UK"))
        for t in tags:
            if "-" in t:
                errors.append(f"{b.id}: tag [{t}] has a hyphen; write it in plain words (e.g. [high voice])")
            if t in NON_PERFORMED or any(t.startswith(x + " ") for x in ("music", "camera")):
                errors.append(f"{b.id}: tag [{t}] is a stage direction or cue, not a way of speaking; it is not performed")
        if b.arc in TURN_ARCS and b.arc != prev_arc and b.id != beats[0].id and not tags:
            errors.append(f"{b.id} ({b.arc}): no delivery tag, so the turn is read in the previous beat's tone")
        elif prev_arc is not None and b.arc != prev_arc and not tags:
            warnings.append(f"{b.id} ({b.arc}): the arc changes from {prev_arc} but no tag changes the delivery")
        for s in re.split(r"(?<=[.?!])\s+", spoken):
            n = len(s.split())
            if n > 26:
                warnings.append(f"{b.id}: a {n}-word sentence leaves no room to breathe: '{s[:50]}...'")
            groups = number_groups(s)
            if groups >= 3:
                warnings.append(f"{b.id}: {groups} numbers in one sentence read as a list: '{s[:50]}...'")
        prev_arc = b.arc

    direction_tags = [t for t in all_tags if t not in REACTIONS and t not in PAUSE_TAGS]
    if len(beats) >= 3 and len(all_tags) * 2 < len(beats):
        errors.append(f"{len(all_tags)} tag(s) for {len(beats)} narrated beats: direct at least every other beat "
                      "where the delivery changes (see docs/reference/voice-direction.md)")
    if all_tags and words_total / len(all_tags) < 4:
        errors.append(f"{len(all_tags)} tags in {words_total} words (one per {words_total / len(all_tags):.1f}): "
                      "too dense, the read becomes a list of moods")
    for t in sorted(set(direction_tags)):
        if direction_tags.count(t) > 2:
            warnings.append(f"[{t}] is used {direction_tags.count(t)} times; vary the direction or let it carry")
    pause_tags = [t for t in all_tags if t in PAUSE_TAGS]
    if len(pause_tags) > 2:
        warnings.append(f"{len(pause_tags)} ElevenLabs pause tags; the pipeline sets pause lengths after the take, "
                        "so write [pause N] only where a pause must be exact")
    if all_tags.count("slowly") > 1:
        warnings.append(f"[slowly] is used {all_tags.count('slowly')} times; keep it for one line that must land")
    reactions = [t for t in all_tags if t in REACTIONS]
    if len(reactions) > 2:
        warnings.append(f"{len(reactions)} reaction sounds ({', '.join(reactions)}); more than two sound canned")
    if caps > 3:
        warnings.append(f"{caps} CAPITALISED emphasis words; keep it to one to three per script")
    elif caps == 0 and parsed.get("planned_s", 0) > 30:
        warnings.append("no CAPITALISED emphasis word: mark the one word each punchline turns on")

    return {
        "errors": errors,
        "warnings": warnings,
        "stats": {
            "narrated_beats": len(beats),
            "tags": len(all_tags),
            "distinct_tags": len(set(all_tags)),
            "words_per_tag": round(words_total / len(all_tags), 1) if all_tags else None,
            "reactions": len(reactions),
            "emphasis_words": caps,
            "tags_by_beat": per_beat,
        },
    }
