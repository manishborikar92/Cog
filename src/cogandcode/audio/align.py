"""cog-align: verify English ElevenLabs voice audio with faster-whisper base.en and emit canonical timings.

    cog-align <episode_id> [--episode-dir DIR] [--language en] [--min-match 0.72] [--json]

Reads:
  audio/voice/voice.wav               (or single-narrator voiceover.mp3/wav)
  audio/voice/voice_timeline.json     (optional; ElevenLabs native with-timestamps words + beat segments)
  audio/voice/voice_timings.json      (optional; ElevenLabs generate --with-timestamps output)
  story/script.md                     (expected English spoken lines)
  story/storyboard.json               (fallback beat boundaries)
Writes:
  audio/voice/words.json              canonical words, aligned beat windows, and transcript check
  audio/voice/captions.srt            clean SRT subtitles matched to word timings
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

from ..cli.cogscript import TAG_RE
from ..cli.cogscript import parse as parse_script
from ..core.episodes import STAGES, episode_dir
from ..core.paths import repo_root

DEFAULT_MIN_MATCH = 0.72
MIN_VOICE_RMS = 1e-4
# Unexpected non-English script blocks (allows ASCII + common typography/currency/science symbols).
NON_ENGLISH_SCRIPT_RE = re.compile(
    r"[\u0400-\u04FF\u0590-\u05FF\u0600-\u06FF\u0900-\u0D7F\u0E00-\u0E7F\u3040-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF]"
)


def _norm_tokens(text: str) -> list[str]:
    clean = re.sub(r"\[[^\]]*\]", " ", text or "")
    raw = re.findall(r"[a-z0-9]+", clean.lower())
    return [t for t in raw if t]


def _fmt_srt_time(seconds: float) -> str:
    ms_total = max(0, round(float(seconds) * 1000))
    ms = ms_total % 1000
    sec_total = ms_total // 1000
    s = sec_total % 60
    m = (sec_total // 60) % 60
    h = sec_total // 3600
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _write_srt(words: list[dict], out_path: Path) -> None:
    """Group words into concise 1-7 word caption blocks and write SRT."""
    lines: list[str] = []
    idx = 1
    chunk: list[dict] = []
    for w in words:
        chunk.append(w)
        char_len = sum(len(x["word"]) + 1 for x in chunk)
        ended_sentence = str(w["word"]).rstrip().endswith((".", "!", "?"))
        if len(chunk) >= 6 or char_len >= 34 or ended_sentence:
            t0 = _fmt_srt_time(chunk[0]["start"])
            t1 = _fmt_srt_time(max(chunk[-1]["end"], chunk[0]["start"] + 0.1))
            text = " ".join(x["word"] for x in chunk)
            lines.append(f"{idx}\n{t0} --> {t1}\n{text}\n")
            idx += 1
            chunk = []
    if chunk:
        t0 = _fmt_srt_time(chunk[0]["start"])
        t1 = _fmt_srt_time(max(chunk[-1]["end"], chunk[0]["start"] + 0.1))
        text = " ".join(x["word"] for x in chunk)
        lines.append(f"{idx}\n{t0} --> {t1}\n{text}\n")
    out_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def _extract_expected_words(ep_dir: Path) -> tuple[list[str], bool]:
    script_path = ep_dir / STAGES[2] / "script.md"
    if not script_path.exists():
        return [], False
    parsed = parse_script(script_path.read_text(encoding="utf-8"))
    if parsed.get("wordless"):
        return [], True
    tokens: list[str] = []
    for beat in parsed.get("beats", []):
        for ln in beat.lines:
            if ln.speaker != "NONE" and ln.speech:
                clean = TAG_RE.sub(" ", ln.speech)
                tokens.extend(_norm_tokens(clean))
    return tokens, False


def transcribe_whisper(wav_path: Path, language: str = "en", model_size: str = "base.en") -> tuple[list[dict], str]:
    """Run local faster-whisper word-level transcription (prefers offline HF cache)."""
    from faster_whisper import WhisperModel

    try:
        model = WhisperModel(model_size, device="cpu", compute_type="int8", local_files_only=True)
    except (OSError, RuntimeError, ValueError):
        model = WhisperModel(model_size, device="cpu", compute_type="int8", local_files_only=False)

    segments, _ = model.transcribe(str(wav_path), language=language, word_timestamps=True, vad_filter=False)
    heard_words: list[dict] = []
    texts: list[str] = []
    for seg in segments:
        if seg.text:
            texts.append(seg.text.strip())
        for w in seg.words or []:
            tok = (w.word or "").strip()
            if tok:
                heard_words.append({
                    "word": tok,
                    "start": round(float(w.start), 3),
                    "end": round(float(max(w.end, w.start + 0.04)), 3),
                })
    return heard_words, " ".join(texts).strip()


def _unexpected_scripts(text: str) -> list[str]:
    return sorted(set(NON_ENGLISH_SCRIPT_RE.findall(text or "")))


def _compare_transcript(expected: list[str], heard: list[str], min_match: float, *, raw_expected: str = "", raw_heard: str = "", is_wordless: bool = False) -> dict:
    if is_wordless:
        return {
            "ok": True,
            "matched_ratio": 1.0,
            "expected_count": 0,
            "heard_count": len(heard),
            "missing_sample": [],
            "unexpected_script_chars": [],
        }
    bad_script = _unexpected_scripts(raw_expected) + _unexpected_scripts(raw_heard)
    if bad_script:
        return {
            "ok": False,
            "reason": "unexpected_non_english_script",
            "matched_ratio": 0.0,
            "expected_count": len(expected),
            "heard_count": len(heard),
            "missing_sample": expected[:12],
            "unexpected_script_chars": sorted(set(bad_script))[:12],
        }
    if not expected:
        return {
            "ok": False,
            "reason": "empty_normalized_expected_script",
            "matched_ratio": 0.0,
            "expected_count": 0,
            "heard_count": len(heard),
            "missing_sample": [],
            "unexpected_script_chars": [],
        }
    if not heard:
        return {
            "ok": False,
            "reason": "empty_normalized_transcript",
            "matched_ratio": 0.0,
            "expected_count": len(expected),
            "heard_count": 0,
            "missing_sample": expected[:12],
            "unexpected_script_chars": [],
        }
    sm = difflib.SequenceMatcher(None, expected, heard, autojunk=False)
    ratio = round(sm.ratio(), 3)
    heard_set = set(heard)
    missing = [tok for tok in expected if tok not in heard_set and not tok.isdigit()]
    recall = round(1.0 - (len(missing) / max(len(expected), 1)), 3)
    effective = round(max(ratio, 0.55 * ratio + 0.45 * recall), 3)
    return {
        "ok": effective >= min_match,
        "matched_ratio": effective,
        "sequence_ratio": ratio,
        "token_recall": recall,
        "expected_count": len(expected),
        "heard_count": len(heard),
        "missing_sample": missing[:12],
        "unexpected_script_chars": [],
    }


def _recompute_beats(ep_dir: Path, vt: dict, words: list[dict], wav_dur: float) -> list[dict]:
    sb_path = ep_dir / STAGES[2] / "storyboard.json"
    sb_beats = []
    if sb_path.exists():
        sb_beats = list(json.loads(sb_path.read_text(encoding="utf-8")).get("beats") or [])

    vt_beats = vt.get("beats") or {}
    if isinstance(vt_beats, dict) and vt_beats:
        out = []
        for idx, (bid, info) in enumerate(vt_beats.items(), 1):
            sb_row = sb_beats[idx - 1] if idx - 1 < len(sb_beats) else {}
            start = round(float(info.get("start", 0.0)), 3)
            end = round(float(info.get("end", start)), 3)
            out.append({
                "id": str(bid),
                "start": start,
                "end": max(end, start),
                "text": str(sb_row.get("text") or "").strip(),
            })
        return out

    segs = vt.get("segments") or []
    if isinstance(segs, list) and segs:
        out = []
        for idx, seg in enumerate(segs, 1):
            sb_row = sb_beats[idx - 1] if idx - 1 < len(sb_beats) else {}
            s_words = seg.get("words") or []
            start = float(seg.get("start", s_words[0]["start"] if s_words else 0.0))
            end = float(seg.get("end", s_words[-1]["end"] if s_words else start))
            bid = str(seg.get("beat") or seg.get("id") or sb_row.get("id") or f"B{idx:02d}")
            out.append({
                "id": bid,
                "start": round(start, 3),
                "end": round(max(end, start), 3),
                "text": str(sb_row.get("text") or seg.get("text") or "").strip(),
            })
        return out

    if sb_beats:
        sb_total = sum(max(float(b.get("duration_s", 1.0)), 0.1) for b in sb_beats)
        target = max(wav_dur, words[-1]["end"] if words else 0.0, sb_total)
        scale = target / sb_total if sb_total > 0 else 1.0
        cur = 0.0
        out = []
        for b in sb_beats:
            dur = round(max(float(b.get("duration_s", 1.0)) * scale, 0.2), 3)
            out.append({
                "id": str(b["id"]),
                "start": round(cur, 3),
                "end": round(cur + dur, 3),
                "text": str(b.get("text") or "").strip(),
            })
            cur += dur
        return out

    return [{"id": "B01", "start": 0.0, "end": round(max(wav_dur, 0.5), 3), "text": " ".join(w["word"] for w in words)}]


def align_episode(
    ep_dir: Path,
    *,
    language: str = "en",
    min_match: float = DEFAULT_MIN_MATCH,
    transcriber=None,
) -> dict:
    """Validate voice WAV audio against script, emit canonical words.json and captions.srt."""
    voice_dir = ep_dir / STAGES[3] / "voice"
    wav_path = voice_dir / "voice.wav"
    if not wav_path.exists():
        raise SystemExit(f"cog-align: missing {wav_path} (run cog-voice generate first)")

    samples, sr = sf.read(str(wav_path), dtype="float32")
    wav_dur = round(len(samples) / max(sr, 1), 3)
    mono = samples.mean(axis=1) if samples.ndim == 2 else samples
    rms = float(np.sqrt(np.mean(mono ** 2))) if len(mono) else 0.0

    expected_tokens, is_wordless = _extract_expected_words(ep_dir)
    script_path = ep_dir / STAGES[2] / "script.md"
    raw_expected = script_path.read_text(encoding="utf-8") if script_path.exists() else ""
    if rms < MIN_VOICE_RMS and not is_wordless:
        raise SystemExit(f"cog-align: {wav_path.name} appears silent (rms={rms:.6f}); check voice output before proceeding")

    vt_path = voice_dir / "voice_timeline.json"
    if not vt_path.exists():
        alt = voice_dir / "voice_timings.json"
        vt_path = alt if alt.exists() else vt_path
    vt = json.loads(vt_path.read_text(encoding="utf-8")) if vt_path.exists() else {}
    vt_words: list[dict] = []
    if isinstance(vt.get("words"), list):
        vt_words = [
            {"word": str(w["word"]), "start": round(float(w["start"]), 3), "end": round(float(w["end"]), 3)}
            for w in vt["words"]
            if str(w.get("word", "")).strip()
        ]
    elif isinstance(vt.get("segments"), list):
        vt_words = [
            {"word": str(w["word"]), "start": round(float(w["start"]), 3), "end": round(float(w["end"]), 3)}
            for seg in vt["segments"]
            for w in (seg.get("words") or [])
            if str(w.get("word", "")).strip()
        ]

    if is_wordless:
        heard_words, heard_text, heard_tokens = [], "", []
    else:
        fn = transcriber or (lambda p: transcribe_whisper(p, language=language, model_size="base.en"))
        heard_words, heard_text = fn(wav_path)
        heard_tokens = _norm_tokens(" ".join(w["word"] for w in heard_words) if heard_words else heard_text)
    check = _compare_transcript(
        expected_tokens,
        heard_tokens,
        min_match,
        raw_expected=raw_expected,
        raw_heard=heard_text,
        is_wordless=is_wordless,
    )
    check["heard_text"] = heard_text

    # Prefer ElevenLabs native with-timestamps timing when present; otherwise use faster-whisper base.en timings.
    words = vt_words if vt_words else heard_words
    engine = "wordless" if is_wordless else ("elevenlabs+faster-whisper-base.en" if vt_words else "faster-whisper-base.en")
    beats = _recompute_beats(ep_dir, vt, words, wav_dur)

    out_doc = {
        "version": 1,
        "engine": engine,
        "duration": wav_dur,
        "rms": round(rms, 5),
        "words": words,
        "beats": beats,
        "transcript_check": check,
    }
    words_out = voice_dir / "words.json"
    words_out.write_text(json.dumps(out_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    _write_srt(words, voice_dir / "captions.srt")
    return out_doc


def _resolve_ep(episode: str, episode_dir_arg: str | None) -> Path:
    if episode_dir_arg:
        return Path(episode_dir_arg).resolve()
    root = repo_root()
    try:
        return episode_dir(episode, root=root)
    except Exception:
        candidate = root / "episodes" / episode
        if candidate.is_dir():
            return candidate
        raise


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="cog-align", description=__doc__)
    ap.add_argument("episode", help="Episode id (e.g. ep004).")
    ap.add_argument("--episode-dir", help="Explicit episode directory (for offline tests).")
    ap.add_argument("--language", default="en")
    ap.add_argument("--min-match", type=float, default=DEFAULT_MIN_MATCH, help="Minimum transcript similarity (0..1).")
    ap.add_argument("--json", action="store_true")
    ns = ap.parse_args(argv)

    ep = _resolve_ep(ns.episode, ns.episode_dir)
    doc = align_episode(ep, language=ns.language, min_match=ns.min_match)
    ok = bool(doc["transcript_check"]["ok"]) and (bool(doc["words"]) or doc.get("engine") == "wordless")
    if ns.json:
        print(json.dumps(doc, indent=2, ensure_ascii=False))
    else:
        tc = doc["transcript_check"]
        print(
            f"cog-align {'PASS' if ok else 'FAIL'} ({ns.episode}): "
            f"{len(doc['words'])} words, {len(doc['beats'])} beats, duration={doc['duration']}s, "
            f"transcript_match={tc['matched_ratio']:.2%}"
        )
        if not ok:
            print(
                f"CRITICAL TRANSCRIPT MISMATCH: missing sample={tc['missing_sample']}. "
                "Stop and obtain owner approval before regenerating voice.",
                file=sys.stderr,
            )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
