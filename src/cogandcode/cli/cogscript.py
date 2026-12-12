#!/usr/bin/env python3
"""cogscript: parse a Cog & Code script.md (.agents/skills/writer/SKILL.md, step 6).

Used by cogandcode.cli.elevenlabs (preflight --cog-script, cast) and the writer's checks, so every tool
reads the same beats. Standard library only.

    cog-script episodes/<id>/04_script/script.md            # summary
    cog-script … --json                                      # beats as JSON
    cog-script … --speech                                    # only what TTS will say
    cog-script … --check-storyboard episodes/<id>/04_script/storyboard.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

WPM = 155          # how fast the narrator actually speaks; used for the speech estimate
BUDGET_WPM = 130   # word budget per planned minute (plan C-9): the gap to WPM is written-in silence
# v5 pacing A/B (plan of record D13): the script header's `pace:` names the arm. `current` keeps the 130 budget;
# `fast` allows 150-165 wpm (about 150 words for 60 s). The retros decide which arm becomes the rule.
PACE_BUDGETS = {"current": BUDGET_WPM, "fast": 165}
BEAT_RE = re.compile(r"^##\s+(B\d{2,3})\s*[·\-|]\s*([a-z ]+?)\s*[·\-|]\s*([\d.]+)\s*s\s*$", re.I)
SPEAKER_RE = re.compile(r"^(NARRATOR|NONE|CHARACTER:[A-Za-z][\w .'-]*?)\s*:\s*(.*)$")
DIRECTION_RE = re.compile(r"^(ON-SCREEN|VISUAL|SFX|CAMERA|NOTE)\s*:\s*(.*)$", re.I)
PAUSE_RE = re.compile(r"\[pause\s+([\d.]+)\]", re.I)
TAG_RE = re.compile(r"\[[a-z][a-z \-]*\]", re.I)        # audio tags like [curious]; pauses handled first
ARCS = ("hook", "stakes", "obstacle", "twist", "payoff", "loop")


@dataclass
class Line:
    speaker: str
    raw: str
    speech: str            # text sent to TTS (pauses removed, audio tags kept)
    pauses: list[float] = field(default_factory=list)


@dataclass
class Beat:
    id: str
    arc: str
    duration_s: float
    lines: list[Line] = field(default_factory=list)
    directions: dict[str, str] = field(default_factory=dict)

    @property
    def words(self) -> int:
        return sum(len(TAG_RE.sub("", ln.speech).split()) for ln in self.lines)


def parse(text: str) -> dict:
    header: dict[str, str] = {}
    beats: list[Beat] = []
    errors: list[str] = []
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("# "):
            header["title"] = line[2:].replace("Script:", "").strip()
            continue
        if not beats and "·" in line and ":" in line and not line.startswith("##"):
            for part in line.split("·"):
                if ":" in part:
                    k, v = part.split(":", 1)
                    header[k.strip()] = v.strip()
            continue
        m = BEAT_RE.match(line)
        if m:
            beats.append(Beat(m.group(1).upper(), m.group(2).strip().lower(), float(m.group(3))))
            continue
        if line.startswith("##"):
            errors.append(f"line {n}: beat heading not in '## B01 · hook · 2.0 s' form: {line}")
            continue
        if not beats:
            continue
        m = SPEAKER_RE.match(line)
        if m:
            spk, body = m.group(1), m.group(2).strip()
            pauses = [float(p) for p in PAUSE_RE.findall(body)]
            speech = re.sub(r"\s{2,}", " ", PAUSE_RE.sub(" ", body)).strip()
            beats[-1].lines.append(Line(spk, body, "" if spk == "NONE" else speech, pauses))
            continue
        m = DIRECTION_RE.match(line)
        if m:
            beats[-1].directions[m.group(1).upper()] = m.group(2).strip()
            continue
        errors.append(f"line {n}: not a speaker, direction or beat line: {line[:60]}")
    for b in beats:
        if b.arc not in ARCS:
            errors.append(f"{b.id}: arc '{b.arc}' is not one of {', '.join(ARCS)}")
        if "VISUAL" not in b.directions:
            errors.append(f"{b.id}: missing VISUAL line (mute test needs it)")
        if "<break" in " ".join(ln.raw for ln in b.lines):
            errors.append(f"{b.id}: SSML <break> is not allowed; use [pause N]")
    if not beats:
        errors.append("no beats found")
    elif beats[0].duration_s > 2.0:
        errors.append(f"hook beat {beats[0].id} is {beats[0].duration_s}s; it must be <= 2.0s")
    words = sum(b.words for b in beats)
    planned = sum(b.duration_s for b in beats)
    pause_total = sum(p for b in beats for ln in b.lines for p in ln.pauses)
    speech_s = words / WPM * 60
    pace = header.get("pace", "current").lower()
    budget = PACE_BUDGETS.get(pace)
    if budget is None:
        errors.append(f"pace '{pace}' is not one of {', '.join(PACE_BUDGETS)} (the pacing A/B arm)")
        budget = BUDGET_WPM
    if planned and words and words / planned * 60 > budget + 0.5:
        errors.append(f"{words} words in {planned:g} s is {words / planned * 60:.0f} wpm; the budget is "
                      f"{budget} wpm for pace '{pace}' (about {int(planned * budget / 60)} words), with silences on the "
                      "big moments")
    return {"header": header, "beats": beats, "errors": errors, "words": words,
            "planned_s": round(planned, 2), "speech_s": round(speech_s + pause_total, 2),
            "speakers": sorted({ln.speaker for b in beats for ln in b.lines if ln.speaker != "NONE"})}


def speech_text(parsed: dict, speaker: str | None = None) -> str:
    """Plain text TTS will receive, one line per spoken line (optionally for one speaker)."""
    return "\n".join(ln.speech for b in parsed["beats"] for ln in b.lines
                     if ln.speech and (speaker is None or ln.speaker == speaker))


def check_storyboard(parsed: dict, storyboard: dict) -> list[str]:
    errs = []
    sb = {b.get("id"): b for b in storyboard.get("beats", [])}
    for b in parsed["beats"]:
        s = sb.get(b.id)
        if not s:
            errs.append(f"{b.id} is in script.md but not in storyboard.json")
            continue
        if abs(float(s.get("duration_s", 0)) - b.duration_s) > 0.05:
            errs.append(f"{b.id}: duration differs (script {b.duration_s}, storyboard {s.get('duration_s')})")
        spoken = " ".join(TAG_RE.sub("", ln.speech) for ln in b.lines).split()
        if " ".join(spoken) != " ".join(TAG_RE.sub("", str(s.get("text", ""))).split()):
            errs.append(f"{b.id}: storyboard text differs from the script's spoken text")
    for k in sb:
        if k not in {b.id for b in parsed["beats"]}:
            errs.append(f"{k} is in storyboard.json but not in script.md")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--speech", action="store_true")
    ap.add_argument("--check-storyboard")
    a = ap.parse_args()
    p = parse(Path(a.script).read_text(encoding="utf-8"))
    if a.check_storyboard:
        p["errors"] += check_storyboard(p, json.loads(Path(a.check_storyboard).read_text(encoding="utf-8")))
    if a.speech:
        print(speech_text(p))
    elif a.json:
        print(json.dumps({**p, "beats": [asdict(b) | {"words": b.words} for b in p["beats"]]}, indent=1))
    else:
        print(f"{p['header'].get('title', '?')}: {len(p['beats'])} beats, {p['words']} words, "
              f"planned {p['planned_s']} s, speech estimate {p['speech_s']} s at {WPM} wpm; "
              f"speakers: {', '.join(p['speakers']) or 'none (wordless)'}")
        for e in p["errors"]:
            print("  ERROR", e)
    return 1 if p["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
