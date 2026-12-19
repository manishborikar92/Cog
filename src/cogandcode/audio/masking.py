r"""cogandcode.audio.masking: does an SFX mask a spoken word? (per-word check, audio build and QA)

    .venv\Scripts\python.exe -m cogandcode.audio.masking <episode_id>

For every word in audio/voice/words.json (or voice_timeline.json) it compares, over the word's window, the voice
with the SFX track in two bands: the speech band (300-4000 Hz, where vowels carry intelligibility) and the consonant
band (2-8 kHz). Both stems are read at mix level: `cog-audio render` writes the pre-master voice and SFX stems to
audio/mix/stems/. Without those stems it runs audio/voice/voice.wav and audio/sfx/sfx.wav through the mixer's
own voice and SFX chains at the mix report's levels.

  masked  (major): speech-band SNR < MASKED_DB and consonant-band SNR < CONSONANT_OK_DB
  crowded (minor): speech-band SNR < CROWDED_DB
Words with no audible SFX under them (speech-band SFX below SFX_FLOOR_DBFS) are skipped. The thresholds come
from Short #1's QA rounds: "shatters." at -4 to -8.5 dB was masked; "than" at -1 dB with consonants at +6 dB
read fine (minor); +5 dB was clear.

The QA suite imports `check_episode` (or `word_masking`) from here rather than measure it again.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from .dsp import SR, bp, db, read_wav

SPEECH_BAND = (300.0, 4000.0)
CONSONANT_BAND = (2000.0, 8000.0)
MASKED_DB = 0.0
CONSONANT_OK_DB = 6.0
CROWDED_DB = 4.0
SFX_FLOOR_DBFS = -50.0
FRAME_S = 0.05


def _mono(x: np.ndarray) -> np.ndarray:
    return x.mean(axis=1) if x.ndim == 2 else x


def _rms_db(x: np.ndarray) -> float:
    return float(10 * np.log10(np.mean(x**2) + 1e-20)) if len(x) else -200.0


def timeline_words(timeline: dict) -> list[dict]:
    """Words of a voice_timeline.json ({segments: [{words}]}) or a flat {words: [...]}."""
    if "segments" in timeline:
        return [{**w, "beat": s.get("beat")} for s in timeline["segments"] for w in s.get("words", [])]
    return list(timeline.get("words", []))


def word_masking(voice: np.ndarray, sfx: np.ndarray, words: list[dict], sfx_gain_db: float = 0.0) -> list[dict]:
    """Per-word speech- and consonant-band SNR of voice over SFX. Returns one row per word with SFX under it."""
    v, s = _mono(np.asarray(voice, float)), _mono(np.asarray(sfx, float)) * db(sfx_gain_db)
    n = max(len(v), len(s))
    v, s = np.pad(v, (0, n - len(v))), np.pad(s, (0, n - len(s)))
    vb, sb = bp(v, *SPEECH_BAND, order=4), bp(s, *SPEECH_BAND, order=4)
    vc, sc = bp(v, *CONSONANT_BAND, order=4), bp(s, *CONSONANT_BAND, order=4)
    rows = []
    for w in words:
        a, b = int(float(w["start"]) * SR), int(float(w["end"]) * SR)
        b = min(max(b, a + int(0.04 * SR)), n)
        if a >= n:
            continue
        sfx_db = _rms_db(sb[a:b])
        if sfx_db < SFX_FLOOR_DBFS:
            continue
        snr = _rms_db(vb[a:b]) - sfx_db
        cons = _rms_db(vc[a:b]) - _rms_db(sc[a:b])
        f = int(FRAME_S * SR)
        starts = range(a, max(b - f, a) + 1, f // 2)
        vf = [_rms_db(vb[i : i + f]) for i in starts]
        top = max(vf)
        frames = [x - _rms_db(sb[i : i + f]) for i, x in zip(starts, vf) if x > top - 15]  # voiced frames only
        level = "masked" if snr < MASKED_DB and cons < CONSONANT_OK_DB else "crowded" if snr < CROWDED_DB else "clear"
        rows.append(
            {
                "word": w["word"],
                "beat": w.get("beat"),
                "start": round(float(w["start"]), 2),
                "end": round(float(w["end"]), 2),
                "speech_snr_db": round(snr, 1),
                "consonant_snr_db": round(cons, 1),
                "worst_frame_snr_db": round(min(frames), 1) if frames else round(snr, 1),
                "level": level,
            }
        )
    return rows


def summarise(rows: list[dict], words_total: int) -> dict:
    masked = [r for r in rows if r["level"] == "masked"]
    crowded = [r for r in rows if r["level"] == "crowded"]
    return {
        "words": words_total,
        "words_with_sfx": len(rows),
        "masked": masked,
        "crowded": crowded,
        "min_speech_snr_db": min((r["speech_snr_db"] for r in rows), default=None),
        "thresholds": {"masked_db": MASKED_DB, "consonant_ok_db": CONSONANT_OK_DB, "crowded_db": CROWDED_DB,
                       "sfx_floor_dbfs": SFX_FLOOR_DBFS},
        "pass": not masked,
    }


def check_files(voice: Path, sfx: Path, timeline: Path, sfx_gain_db: float = 0.0) -> dict:
    words = timeline_words(json.loads(Path(timeline).read_text(encoding="utf-8")))
    rows = word_masking(read_wav(voice), read_wav(sfx), words, sfx_gain_db)
    return summarise(rows, len(words)) | {"voice": str(voice), "sfx": str(sfx), "sfx_gain_db": sfx_gain_db}


def _resolve_timeline(voice_dir: Path) -> Path:
    words = voice_dir / "words.json"
    return words if words.exists() else voice_dir / "voice_timeline.json"


def check_episode(d: Path) -> dict | None:
    """The check for an episode folder, on the mix-level stems when present. None when there is nothing to check
    (no voice timeline or no SFX track: wordless or not built yet)."""
    from cogandcode.core.episodes import STAGES
    a = Path(d) / STAGES[3]
    timeline = _resolve_timeline(a / "voice")
    stems = a / "mix" / "stems"
    if (stems / "voice.wav").exists() and (stems / "sfx.wav").exists() and timeline.exists():
        return check_files(stems / "voice.wav", stems / "sfx.wav", timeline) | {"stems": "mix-level"}
    voice, sfx = a / "voice" / "voice.wav", a / "sfx" / "sfx.wav"
    if not (timeline.exists() and voice.exists() and sfx.exists()):
        return None
    from .mixer import LEVELS, SFX_CHAIN, VOICE_CHAIN

    lv = dict(LEVELS)
    rep = a / "mix" / "mix_report.json"
    if rep.exists():
        lv.update(json.loads(rep.read_text(encoding="utf-8")).get("levels_db", {}))
    with tempfile.TemporaryDirectory(prefix="cog_mask_") as td:
        out = []
        for src, chain, name in ((voice, VOICE_CHAIN, "voice"), (sfx, SFX_CHAIN, "sfx")):
            dst = Path(td) / f"{name}.wav"
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-af",
                 f"aformat=sample_rates={SR}:channel_layouts=stereo,{chain.format(**lv)}", "-c:a", "pcm_f32le",
                 str(dst)],
                check=True,
            )
            out.append(dst)
        r = check_files(out[0], out[1], timeline)
    return r | {"voice": str(voice), "sfx": str(sfx), "stems": "voice and sfx through the mixer chains"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode", help="episode id, or a path to the episode folder")
    a = ap.parse_args()
    d = Path(a.episode)
    if not d.is_dir():
        from cogandcode.core.episodes import episode_dir

        d = episode_dir(a.episode)
    r = check_episode(d)
    if r is None:
        print("masking: nothing to check (no voice timeline, voice or SFX track)")
        return 0
    print(json.dumps(r, indent=1))
    return 0 if r["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
