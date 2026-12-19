r"""cogandcode.audio.pacing: give the narration the pauses a storyteller takes (0 credits, after the take).

    .venv\Scripts\python.exe -m cogandcode.audio.pacing --episode <episode_id>     # shapes audio/voice in place
    .venv\Scripts\python.exe -m cogandcode.audio.pacing --episode <episode_id> --dry-run

Why it exists: `eleven_v4` has no speed setting and no `<break>` tag. Its pauses come from punctuation and pause tags,
which ElevenLabs itself calls less consistent. Measured on ep004's second take, sentence ends got about 0.2 to 0.35 s
and a change of beat got the same, so the read felt rushed even though each phrase was spoken at a normal rate
(about 3.9 syllables a second). A human narration edit fixes this by opening up the gaps, not by re-recording, and
this module does the same.

What it does, after the take and before `cog-align`, cues and the mix:

  1. Reads the script (`story/script.md`) to know what follows each spoken word: a change of beat, a turn into a
     twist / payoff / loop beat, a sentence end, a question, an ellipsis, or an explicit `[pause N]` marker.
  2. Finds each of those gaps in the take from the word timings and the audio itself (the quiet frames between the
     word and the next one, breath included).
  3. Where a gap is shorter than its target (TARGETS, or N seconds for `[pause N]`), it inserts the take's own room
     tone into the silent part of that gap, before the next breath. Gaps are only lengthened, never shortened. The
     voice itself is never stretched, pitched or re-synthesised, so the speech and its timbre are untouched.
  4. Shifts every timing that depends on the take: `voice_timeline.json`, `words.json` (words and beats),
     `captions.srt` and the absolute SFX times in `audio/cues.json`.
  5. Keeps the untouched originals beside them (`voice.raw.wav`, `voice_timeline.raw.json`, `words.raw.json`,
     `cues.raw.json`) and writes `audio/voice/pacing_report.json`, which `cog validate <id> 3` requires.

Re-running is safe: when `voice.wav` is still the shaped file recorded in the report, it starts again from
`voice.raw.wav`; when `voice.wav` is a new take, the new take becomes the raw file. Commas, dashes and the voice's own
phrasing inside a sentence are left to ElevenLabs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

# target gap (end of one word to the start of the next, breath included) by what follows the word
TARGETS = {
    "turn": 0.90,       # last word of a beat, next beat is a twist, payoff or loop of a different arc
    "beat": 0.75,       # last word of a beat
    "question": 0.50,   # a sentence ending in ?
    "sentence": 0.45,   # a sentence ending in . or !
    "ellipsis": 0.35,   # ... or … inside a line (a held beat before a reveal)
}
TURN_ARCS = ("twist", "payoff", "loop")
MAX_GAP_S = 1.25            # no gap grows past this (the delivery check calls 1.4 s of silence dead air)
MIN_ADD_S = 0.04            # smaller additions are not worth a splice
MAX_ADDED_FRACTION = 0.12   # all additions together stay under 12 % of the take's length
FRAME_S = 0.01
MIN_SILENT_RUN_S = 0.04     # a quiet run this long can take inserted room tone
SILENCE_BELOW_P95_DB = 32.0  # same silence floor as the delivery check
XFADE_S = 0.005
GAP_SEARCH_S = (0.35, 0.25)  # look this far before the word's end and after the next word's start
BREATH_MAX_S = 0.25          # a sound this short between two quiet runs is a breath inside the same pause
REPORT_VERSION = 1

PAUSE_MARK_RE = re.compile(r"^\[pause\s+([\d.]+)\]$", re.IGNORECASE)
TOKEN_RE = re.compile(r"\[pause\s+[\d.]+\]|\[[^\]]*\]|[^\s\[]+", re.IGNORECASE)


def _norm(word: str) -> str:
    return re.sub(r"[^a-z0-9]", "", word.lower())


@dataclass
class Token:
    word: str
    beat: str
    after: str | None = None          # kind of gap that follows this word, or None for a plain word gap
    explicit_s: float | None = None   # [pause N] written after this word


def script_tokens(parsed: dict) -> list[Token]:
    """Spoken words of a cogscript.parse() result, each marked with the kind of pause that should follow it."""
    toks: list[Token] = []
    beats = [b for b in parsed["beats"] if any(ln.speaker != "NONE" and ln.speech for ln in b.lines)]
    for bi, b in enumerate(beats):
        first_in_beat = len(toks)
        for ln in b.lines:
            if ln.speaker == "NONE" or not ln.speech:
                continue
            for raw in TOKEN_RE.findall(ln.raw):
                m = PAUSE_MARK_RE.match(raw)
                if m:
                    if toks:
                        toks[-1].explicit_s = float(m.group(1))
                    continue
                if raw.startswith("["):
                    continue          # an audio tag: performed by ElevenLabs, not spoken
                if not _norm(raw):
                    continue          # a lone dash or other punctuation
                tail = raw.rstrip("\"')]”’")
                kind = None
                if tail.endswith(("...", "…")):
                    kind = "ellipsis"
                elif tail.endswith("?"):
                    kind = "question"
                elif tail.endswith((".", "!")):
                    kind = "sentence"
                toks.append(Token(raw, b.id, kind))
        if len(toks) > first_in_beat and bi + 1 < len(beats):
            nxt = beats[bi + 1]
            toks[-1].after = "turn" if nxt.arc in TURN_ARCS and nxt.arc != b.arc else "beat"
    if toks and toks[-1].after in ("beat", "turn", "sentence", "question", "ellipsis"):
        toks[-1].after = None             # nothing follows the last word
    return toks


def match_words(tokens: list[Token], words: list[dict]) -> dict[int, int]:
    """Script token index -> timed word index, for words that line up exactly."""
    import difflib

    a = [_norm(t.word) for t in tokens]
    b = [_norm(str(w.get("word", ""))) for w in words]
    out: dict[int, int] = {}
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            out[blk.a + k] = blk.b + k
    return out


def _mono(x: np.ndarray) -> np.ndarray:
    return x.mean(axis=1) if x.ndim == 2 else x


def frame_db(x: np.ndarray, sr: int) -> np.ndarray:
    hop = max(1, int(sr * FRAME_S))
    m = _mono(np.asarray(x, dtype=np.float64))
    n = len(m) // hop
    if n == 0:
        return np.zeros(0)
    fr = m[: n * hop].reshape(n, hop)
    return 10 * np.log10(np.mean(fr**2, axis=1) + 1e-12)


def _silent_runs(quiet: np.ndarray, lo: int, hi: int) -> list[tuple[int, int]]:
    runs, i, min_len = [], lo, max(1, round(MIN_SILENT_RUN_S / FRAME_S))
    while i < hi:
        if quiet[i]:
            j = i
            while j < hi and quiet[j]:
                j += 1
            if j - i >= min_len:
                runs.append((i, j))
            i = j
        else:
            i += 1
    return runs


def measure_gap(db: np.ndarray, threshold: float, end_s: float, next_s: float) -> dict:
    """The quiet gap between a word ending near end_s and the next starting near next_s.

    Word timings from speech-to-text often end late and start early, so the search reaches GAP_SEARCH_S either
    side. The longest quiet run there is the pause; quiet runs split by a short sound (a breath, a lip noise) of
    up to BREATH_MAX_S are counted with it. Returns {"gap_s", "insert_s" (middle of the longest quiet run, where
    room tone can go, or None), "run": (start_s, end_s) of that run}.
    """
    lo = max(0, int((min(end_s, next_s) - GAP_SEARCH_S[0]) / FRAME_S))
    hi = min(len(db), int((max(end_s, next_s) + GAP_SEARCH_S[1]) / FRAME_S) + 1)
    runs = _silent_runs(db < threshold, lo, hi)
    if not runs:
        return {"gap_s": round(max(0.0, next_s - end_s), 3), "insert_s": None, "run": None}
    k = max(range(len(runs)), key=lambda i: runs[i][1] - runs[i][0])
    a, b = runs[k]
    join = round(BREATH_MAX_S / FRAME_S)
    i = k
    while i > 0 and a - runs[i - 1][1] <= join:
        i -= 1
        a = runs[i][0]
    i = k
    while i + 1 < len(runs) and runs[i + 1][0] - b <= join:
        i += 1
        b = runs[i][1]
    r0 = runs[k]
    return {"gap_s": round((b - a) * FRAME_S, 3), "insert_s": round((r0[0] + r0[1]) / 2 * FRAME_S, 3),
            "run": (r0[0] * FRAME_S, r0[1] * FRAME_S)}


def silence_threshold(db: np.ndarray) -> float:
    return float(max(np.percentile(db, 95) - SILENCE_BELOW_P95_DB, -70.0)) if len(db) else -70.0


def gap_table(x: np.ndarray, sr: int, words: list[dict], tokens: list[Token]) -> list[dict]:
    """Every scripted pause point found in the take: kind, word, measured gap and where room tone could go."""
    db = frame_db(x, sr)
    thr = silence_threshold(db)
    pairs = match_words(tokens, words)
    rows = []
    for ti, tok in enumerate(tokens):
        if tok.after is None and tok.explicit_s is None:
            continue
        wi = pairs.get(ti)
        if wi is None or wi + 1 >= len(words):
            continue
        g = measure_gap(db, thr, float(words[wi]["end"]), float(words[wi + 1]["start"]))
        rows.append({"word_index": wi, "word": str(words[wi]["word"]), "beat": tok.beat,
                     "kind": "explicit" if tok.explicit_s is not None else tok.after,
                     "explicit_s": tok.explicit_s, **g})
    return rows


def plan(rows: list[dict], duration_s: float) -> tuple[list[dict], list[dict]]:
    """Insertions (at_s, add_s) that bring each gap up to its target, within MAX_GAP_S and MAX_ADDED_FRACTION."""
    inserts, skipped = [], []
    for r in rows:
        target = r["explicit_s"] if r["kind"] == "explicit" else TARGETS[r["kind"]]
        target = min(max(float(target), 0.0), MAX_GAP_S)
        add = target - r["gap_s"]
        row = {**{k: r[k] for k in ("word", "beat", "kind")}, "before_s": r["gap_s"], "target_s": round(target, 3)}
        if add < MIN_ADD_S:
            skipped.append({**row, "reason": "already long enough"})
        elif r["insert_s"] is None:
            skipped.append({**row, "reason": "no silence in the gap to extend; re-direct the line if it runs on"})
        else:
            inserts.append({**row, "at_s": r["insert_s"], "add_s": round(add, 3)})
    total = sum(i["add_s"] for i in inserts)
    cap = MAX_ADDED_FRACTION * duration_s
    if total > cap > 0:
        k = cap / total
        for i in inserts:
            i["add_s"] = round(i["add_s"] * k, 3)
    for i in inserts:
        i["after_s"] = round(i["before_s"] + i["add_s"], 3)
    inserts.sort(key=lambda i: i["at_s"])
    return inserts, skipped


def _room_tone(x: np.ndarray, sr: int, run: tuple[float, float], n: int) -> np.ndarray:
    """n samples of the take's own quiet, tiled forwards and backwards from the quiet run (no loop clicks)."""
    a, b = int(run[0] * sr), int(run[1] * sr)
    edge = int(0.01 * sr)
    core = x[a + edge: b - edge] if b - a > 4 * edge else x[a:b]
    if len(core) < 2:
        return np.zeros((n,) + x.shape[1:], dtype=x.dtype)
    reps, out, fwd = -(-n // len(core)), [], True
    for _ in range(reps):
        out.append(core if fwd else core[::-1])
        fwd = not fwd
    return np.concatenate(out)[:n]


def splice(x: np.ndarray, sr: int, inserts: list[dict], runs: dict[float, tuple[float, float]]) -> np.ndarray:
    """Insert room tone at each insertion point, with short crossfades into and out of it."""
    xf = max(1, int(XFADE_S * sr))
    ramp = np.linspace(0.0, 1.0, xf)
    if x.ndim == 2:
        ramp = ramp[:, None]
    parts, prev = [], 0
    for ins in inserts:
        p = round(ins["at_s"] * sr)
        n = round(ins["add_s"] * sr)
        if n <= 2 * xf or p - xf < prev or p + xf > len(x):
            continue
        fill = _room_tone(x, sr, runs[ins["at_s"]], n).astype(np.float64)
        fill[:xf] = fill[:xf] * ramp + x[p: p + xf] * (1 - ramp)              # from what would have followed
        fill[-xf:] = fill[-xf:] * (1 - ramp) + x[p - xf: p] * ramp            # back into what came before p
        parts += [x[prev:p], fill.astype(x.dtype)]
        prev = p
    parts.append(x[prev:])
    return np.concatenate(parts)


def shift_time(t: float, inserts: list[dict]) -> float:
    return round(float(t) + sum(i["add_s"] for i in inserts if i["at_s"] <= float(t)), 3)


def _shift_word(w: dict, inserts: list[dict]) -> dict:
    """Shift one timed word. Speech-to-text timings can run into a pause: a word that straddles an insertion point
    is the word before the pause (its end ran late) when its middle is before the point, else the word after it (its
    start ran early). The first ends at the insertion point; the second starts after the inserted room tone."""
    s0, e0 = float(w["start"]), float(w["end"])
    s1, e1 = shift_time(s0, inserts), shift_time(e0, inserts)
    for i in inserts:
        a = i["at_s"]
        if s0 < a < e0:
            if (s0 + e0) / 2 < a:
                e1 = shift_time(a - 1e-6, inserts)
            else:
                s1 = shift_time(a, inserts)
    return {**w, "start": s1, "end": max(e1, s1)}


def shift_doc(doc, inserts: list[dict], _edges: dict | None = None):
    """Shift every start / end / t number in a timing document (lists and dicts, any depth).

    Words go through _shift_word. A beat or segment that starts or ends exactly where a word does keeps that word's
    shifted edge, so a beat ends with its last word and not inside the pause opened after it.
    """
    if _edges is None:
        _edges = {"start": {}, "end": {}}
        words = doc.get("words") if isinstance(doc, dict) else doc if isinstance(doc, list) else None
        for w in (words or []) + [w for sg in (doc.get("segments", []) if isinstance(doc, dict) else [])
                                  for w in sg.get("words", [])]:
            if isinstance(w, dict) and "word" in w and "start" in w and "end" in w:
                sw = _shift_word(w, inserts)
                _edges["start"].setdefault(float(w["start"]), sw["start"])
                _edges["end"].setdefault(float(w["end"]), sw["end"])
    if isinstance(doc, dict):
        if "word" in doc and isinstance(doc.get("start"), (int, float)) and isinstance(doc.get("end"), (int, float)):
            return _shift_word(doc, inserts)
        out = {}
        for k, v in doc.items():
            if k in ("start", "end") and isinstance(v, (int, float)):
                out[k] = _edges[k].get(float(v), shift_time(v, inserts))
            elif k == "t" and isinstance(v, (int, float)):
                out[k] = shift_time(v, inserts)
            else:
                out[k] = shift_doc(v, inserts, _edges)
        return out
    if isinstance(doc, list):
        return [shift_doc(v, inserts, _edges) for v in doc]
    return doc


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _words_of(doc: dict) -> list[dict]:
    return doc.get("words") or [w for s in doc.get("segments", []) for w in s.get("words", [])]


def _wpm(words: list[dict]) -> float | None:
    spoken = [w for w in words if not str(w.get("word", "")).startswith("[")]
    if len(spoken) < 2:
        return None
    span = float(spoken[-1]["end"]) - float(spoken[0]["start"])
    return round(len(spoken) / span * 60, 1) if span > 0 else None


def _prepare(cur: Path, raw: Path, voice_is_ours: bool, recorded_out_sha: str | None) -> bool:
    """Put the untouched original in place and say whether `cur` should be shifted.

    A file still equal to our own earlier output is on the paced clock: it is restored from its raw copy and shifted
    again (this also covers a voice.wav rebuilt from the tracked voice.mp3, so a fresh clone never shifts twice).
    Otherwise, on a re-run of the same paced take, the file was written after pacing (re-aligned words, cues authored
    on the paced timing) and is left alone; with a new take, the file belongs to that take and becomes the raw copy.
    """
    if not cur.exists():
        return False
    if raw.exists() and recorded_out_sha and _sha(cur) == recorded_out_sha:
        shutil.copyfile(raw, cur)
        return True
    if voice_is_ours:
        return False
    shutil.copyfile(cur, raw)
    return True


def shape_episode(eid: str, root: Path | None = None, dry_run: bool = False) -> dict:
    import soundfile as sf

    from cogandcode.audio.align import _write_srt
    from cogandcode.cli.cogscript import parse as parse_script
    from cogandcode.core.episodes import STAGES, episode_dir
    from cogandcode.core.paths import repo_root

    d = episode_dir(eid, root=root or repo_root())
    audio = d / STAGES[3]
    vd = audio / "voice"
    parsed = parse_script((d / STAGES[2] / "script.md").read_text(encoding="utf-8"))
    if parsed.get("wordless"):
        raise SystemExit("pacing: wordless episode, nothing to pace")

    rep_path = vd / "pacing_report.json"
    old = json.loads(rep_path.read_text(encoding="utf-8")) if rep_path.exists() else {}
    outs = old.get("outputs", {}) if old.get("version") == REPORT_VERSION else {}
    files = {
        "voice.wav": (vd / "voice.wav", vd / "voice.raw.wav"),
        "voice_timeline.json": (vd / "voice_timeline.json", vd / "voice_timeline.raw.json"),
        "words.json": (vd / "words.json", vd / "words.raw.json"),
        "cues.json": (audio / "cues.json", audio / "cues.raw.json"),
    }
    if not files["voice.wav"][0].exists():
        raise SystemExit(f"pacing: {files['voice.wav'][0]} not found")
    voice_is_ours = bool(outs.get("voice.wav")) and _sha(files["voice.wav"][0]) == outs.get("voice.wav")
    shift_these: list[str] = []
    if dry_run:
        src = {k: (raw if voice_is_ours and raw.exists() else cur) for k, (cur, raw) in files.items()}
    else:
        if voice_is_ours and files["voice.wav"][1].exists():
            shutil.copyfile(files["voice.wav"][1], files["voice.wav"][0])
        else:
            shutil.copyfile(files["voice.wav"][0], files["voice.wav"][1])
        for name in ("voice_timeline.json", "words.json", "cues.json"):
            cur, raw = files[name]
            if _prepare(cur, raw, voice_is_ours, outs.get(name)):
                shift_these.append(name)
        # plan from the take's own timings: the raw copies now hold them in every case
        src = {k: (raw if raw.exists() else cur) for k, (cur, raw) in files.items()}

    x, sr = sf.read(str(src["voice.wav"]), dtype="float32", always_2d=False)
    info = sf.info(str(src["voice.wav"]))
    timing_src = src["voice_timeline.json"] if src["voice_timeline.json"].exists() else src["words.json"]
    words = _words_of(json.loads(timing_src.read_text(encoding="utf-8")))
    tokens = script_tokens(parsed)
    rows = gap_table(x, sr, words, tokens)
    inserts, skipped = plan(rows, len(x) / sr)
    runs = {r["insert_s"]: r["run"] for r in rows if r["insert_s"] is not None}
    y = splice(x, sr, inserts, runs)
    added = round((len(y) - len(x)) / sr, 3)

    report = {
        "version": REPORT_VERSION,
        "targets_s": TARGETS,
        "max_gap_s": MAX_GAP_S,
        "max_added_fraction": MAX_ADDED_FRACTION,
        "matched_pause_points": len(rows),
        "inserts": inserts,
        "skipped": skipped,
        "added_s": added,
        "duration_before_s": round(len(x) / sr, 3),
        "duration_after_s": round(len(y) / sr, 3),
        "wpm_before": _wpm(words),
        "wpm_after": _wpm(shift_doc(words, inserts)),
        "note": "voice.mp3 stays the untouched ElevenLabs take; voice.wav is the paced narration used downstream.",
    }
    if dry_run:
        return report

    sf.write(str(vd / "voice.wav"), y, sr, subtype=info.subtype, format=info.format)
    outputs = {"voice.wav": _sha(vd / "voice.wav")}
    for name in shift_these:
        p = files[name][0]
        doc = shift_doc(json.loads(p.read_text(encoding="utf-8")), inserts)
        if name == "words.json" and "duration" in doc:
            doc["duration"] = round(len(y) / sr, 3)
        p.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        outputs[name] = _sha(p)
    cap_words = vd / "words.json" if (vd / "words.json").exists() else vd / "voice_timeline.json"
    if cap_words.exists():
        _write_srt([w for w in _words_of(json.loads(cap_words.read_text(encoding="utf-8")))
                    if not str(w.get("word", "")).startswith("[")], vd / "captions.srt")
    report["shifted"] = shift_these
    report["raw"] = {k: raw.name for k, (cur, raw) in files.items() if raw.exists()}
    report["outputs"] = outputs
    rep_path.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    return report


def _print(rep: dict) -> None:
    print(f"pacing: {len(rep['inserts'])} pause(s) opened, +{rep['added_s']} s "
          f"({rep['duration_before_s']} s -> {rep['duration_after_s']} s; "
          f"{rep['wpm_before']} -> {rep['wpm_after']} words/min)")
    for i in rep["inserts"]:
        print(f"  {i['beat']} after '{i['word']}' ({i['kind']}): {i['before_s']} -> {i['after_s']} s")
    for s in rep["skipped"]:
        if s["reason"] != "already long enough":
            print(f"  skipped {s['beat']} after '{s['word']}' ({s['kind']}): {s['reason']}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Open the narration's pauses to the script's targets (no re-synthesis)")
    ap.add_argument("--episode", required=True)
    ap.add_argument("--dry-run", action="store_true", help="report what would change; write nothing")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    rep = shape_episode(a.episode, dry_run=a.dry_run)
    print(json.dumps(rep, indent=1)) if a.json else _print(rep)
    return 0


if __name__ == "__main__":
    sys.exit(main())
