#!/usr/bin/env python3
"""cogscript: parse a Cog & Code English single-narrator script.md and auto-generate storyboard.json.

    cog-script episodes/<id>/story/script.md
    cog-script ... --json
    cog-script ... --speech
    cog-script ... --write-storyboard episodes/<id>/story/storyboard.json
    cog-script ... --check-storyboard episodes/<id>/story/storyboard.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

WPM = 155                     # realistic conversational TTS speaking rate for duration estimates
PACE_WPM = 165                # advisory ceiling: words per minute of planned time that still leaves room for the
                              # pauses cogandcode.audio.pacing opens (ep004's take 2 at 176 wpm read as rushed)
SHORTS_MAX_S = 180.0          # YouTube Shorts platform ceiling
BEAT_RE = re.compile(r"^##\s+(B\d{2,3})\s*[·\-|]\s*([a-z ]+?)\s*[·\-|]\s*([\d.]+)\s*s\s*$", re.I)
SPEAKER_RE = re.compile(r"^(NARRATOR|NONE)\s*:\s*(.*)$")
DIRECTION_RE = re.compile(r"^(ON-SCREEN|VISUAL|SFX|CAMERA|NOTE|CLAIMS)\s*:\s*(.*)$", re.I)
PAUSE_RE = re.compile(r"\[pause\s+([\d.]+)\]", re.I)
TAG_RE = re.compile(r"\[[a-z][a-z \-]*\]", re.I)
ARCS = ("hook", "stakes", "obstacle", "twist", "payoff", "loop")


@dataclass
class Line:
    speaker: str
    raw: str
    speech: str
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
    warnings: list[str] = []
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
            errors.append(f"{b.id}: SSML <break> is not allowed; use punctuation (—, ..., ,) or inline [audio tags]")
    if not beats:
        errors.append("no beats found")
    elif beats[0].duration_s > 2.0:
        errors.append(f"hook beat {beats[0].id} is {beats[0].duration_s}s; hook must open within <= 2.0s")

    words = sum(b.words for b in beats)
    planned = sum(b.duration_s for b in beats)
    pause_total = sum(p for b in beats for ln in b.lines for p in ln.pauses)
    speech_s = words / WPM * 60 + pause_total
    if speech_s > SHORTS_MAX_S or planned > SHORTS_MAX_S:
        errors.append(
            f"estimated duration ({max(speech_s, planned):.1f}s) exceeds YouTube Shorts 180s ceiling"
        )
    if planned and words and words / planned * 60 > PACE_WPM:
        warnings.append(
            f"{words} words in {planned:g} s ({words / planned * 60:.0f} wpm) leaves little room for pauses "
            f"(aim for <= {PACE_WPM} wpm): cut words or give the beats more time"
        )

    return {
        "header": header,
        "beats": beats,
        "errors": errors,
        "warnings": warnings,
        "words": words,
        "wordless": words == 0,
        "planned_s": round(planned, 2),
        "speech_s": round(speech_s, 2),
        "wpm": round(words / planned * 60, 1) if planned and words else 0.0,
        "speakers": sorted({ln.speaker for b in beats for ln in b.lines if ln.speaker != "NONE"}),
    }


def speech_text(parsed: dict, speaker: str | None = None) -> str:
    """Plain text TTS will receive: one line per spoken line, and a blank line between beats.

    eleven_v4 takes its pacing from text structure, so each beat goes as its own paragraph. The exact pause lengths
    are set after the take by cogandcode.audio.pacing, which also honours [pause N] (stripped from this text).
    """
    paras = []
    for b in parsed["beats"]:
        lines = [ln.speech for ln in b.lines if ln.speech and (speaker is None or ln.speaker == speaker)]
        if lines:
            paras.append("\n".join(lines))
    return "\n\n".join(paras)


def to_storyboard(parsed: dict, episode: str = "") -> dict:
    """Build deterministic storyboard.json structure directly from parsed script.md beats."""
    out_beats = []
    for b in parsed["beats"]:
        spks = [ln.speaker for ln in b.lines if ln.speaker != "NONE"]
        speaker = spks[0] if len(set(spks)) == 1 else ("MIXED" if spks else "NONE")
        text = " ".join(TAG_RE.sub("", ln.speech).strip() for ln in b.lines if ln.speech).strip()
        ost = b.directions.get("ON-SCREEN", "")
        if ost.lower() in ("(none)", "none", "-"):
            ost = ""
        sfx_raw = b.directions.get("SFX", "")
        sfx_list = [s.strip() for s in sfx_raw.split(",") if s.strip() and s.strip().lower() not in ("(none)", "none", "-")]
        claims_raw = b.directions.get("CLAIMS", "")
        claims = [int(c) for c in re.findall(r"\d+", claims_raw)]
        out_beats.append(
            {
                "id": b.id,
                "arc": b.arc,
                "speaker": speaker,
                "text": text,
                "duration_s": b.duration_s,
                "visual": b.directions.get("VISUAL", ""),
                "on_screen_text": ost,
                "sfx": sfx_list,
                "claims": claims,
                "start_s": None,
            }
        )
    return {
        "episode": episode,
        "fps": 30,
        "planned_s": parsed["planned_s"],
        "beats": out_beats,
    }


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
        spoken = " ".join(TAG_RE.sub("", ln.speech) for ln in b.lines if ln.speech).split()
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
    ap.add_argument("--write-storyboard", help="auto-generate storyboard.json from script.md")
    ap.add_argument("--episode", default="", help="episode id embedded into generated storyboard.json")
    ap.add_argument("--check-storyboard")
    a = ap.parse_args()
    p = parse(Path(a.script).read_text(encoding="utf-8"))
    if not p["wordless"]:
        from cogandcode.core import performance

        perf = performance.check(p)
        p["performance"] = perf["stats"]
        p["errors"] += [f"performance: {x}" for x in perf["errors"]]
        p["warnings"] += [f"performance: {x}" for x in perf["warnings"]]
    if a.write_storyboard:
        sb_path = Path(a.write_storyboard)
        sb_path.parent.mkdir(parents=True, exist_ok=True)
        sb = to_storyboard(p, episode=a.episode)
        sb_path.write_text(json.dumps(sb, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    if a.check_storyboard:
        p["errors"] += check_storyboard(p, json.loads(Path(a.check_storyboard).read_text(encoding="utf-8")))
    if a.speech:
        print(speech_text(p))
    elif a.json:
        print(json.dumps({**p, "beats": [asdict(b) | {"words": b.words} for b in p["beats"]]}, indent=1, ensure_ascii=False))
    else:
        print(
            f"{p['header'].get('title', '?')}: {len(p['beats'])} beats, {p['words']} words ({p['wpm']} wpm), "
            f"planned {p['planned_s']} s, speech estimate {p['speech_s']} s; "
            f"speakers: {', '.join(p['speakers']) or 'none (wordless)'}"
        )
        for w in p["warnings"]:
            print("  WARN ", w)
        for e in p["errors"]:
            print("  ERROR", e)
    return 1 if p["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
