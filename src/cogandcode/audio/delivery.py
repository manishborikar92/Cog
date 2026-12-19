r"""cogandcode.audio.delivery: measured narration delivery (monotone, rushed, flat or metronomic reads).

    .venv\Scripts\python.exe -m cogandcode.audio.delivery --episode <episode_id>     # writes audio/voice/delivery_report.json
    .venv\Scripts\python.exe -m cogandcode.audio.delivery --file take.wav [--words words.json] [--json]

The narration is measured, not reviewed by an AI listener. It reads the voice stem and, when present, the word timings
from `cog-align`, and reports how the read moves:

  pitch       range and spread of the voiced pitch contour, in semitones, and how much the average pitch moves
              from phrase to phrase (a read where every phrase sits on the same note sounds recited)
  pauses      silences inside the read: how many, how long, how varied, and whether sentence ends get a breath
  phrasing    how much phrase lengths vary (equal-length phrases sound metronomic)
  pace        syllables per second per sentence, and how much that pace changes across the read
  dynamics    loudness spread across phrases
  pacing      with the script: words per minute over the whole read, and the pause at each change of beat and
              each sentence end (measured the same way `cogandcode.audio.pacing` opens them)

Each measure has a floor (or a ceiling) in THRESHOLDS. They are heuristics. phrase_pitch_spread_st is calibrated on
ep004: the first take, which the owner judged robotic, measured 2.28 st; directed excerpts and the second take measured
2.9 to 3.7 st. A failure is a prompt to re-direct the read (tags, punctuation, voice or stability), and a pass is not
proof that it sounds human: the measures cannot hear timbre or acting, so the owner still listens at `audio_listen`.
The pacing limits are calibrated on the same take: before pause shaping it read at 176 words a minute with about
0.37 s between beats, which the owner heard as rushed.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

SR = 16000
HOP = 160                     # 10 ms frames
WIN = 1024                    # 64 ms analysis window (covers 2 periods at 32 Hz)
FMIN, FMAX = 60.0, 420.0
YIN_THRESHOLD = 0.15
SILENCE_MIN_S = 0.12          # a gap this long inside the read counts as a pause
PHRASE_GAP_S = 0.18           # a gap this long splits phrases

# floor/ceiling per measure: (op, limit, level, what it means when it fails)
THRESHOLDS = {
    "pitch_range_st": (">=", 5.0, "major", "pitch barely moves: the read sounds monotone"),
    "pitch_std_st": (">=", 2.0, "major", "narrow pitch spread: little intonation"),
    "phrase_pitch_spread_st": (">=", 2.5, "major", "every phrase sits on the same note: recited, not told"),
    "pauses_per_min": (">=", 14.0, "major", "too few pauses: the read runs on without breathing"),
    "pause_cv": (">=", 0.35, "minor", "pauses all the same length: mechanical rhythm"),
    "long_pauses": ("<=", 1, "major", "pauses over 1.4 s: dead air inside the read"),
    "phrase_len_cv": (">=", 0.35, "minor", "phrases all the same length: metronomic phrasing"),
    "sentence_breath_ratio": (">=", 0.6, "major", "sentence ends run into the next sentence without a breath"),
    "rate_syl_s": ("<=", 5.4, "major", "too fast to follow"),
    "rate_syl_s_min": (">=", 3.0, "minor", "very slow overall: may drag"),
    "rate_cv": (">=", 0.10, "minor", "the same pace in every sentence: no acceleration or slowing for effect"),
    "phrase_db_std": (">=", 1.5, "minor", "every phrase at the same loudness: no dynamics"),
    "wpm": ("<=", 170.0, "major", "rushed: too many words a minute for a story (open the pauses or cut words)"),
    "wpm_floor": (">=", 130.0, "minor", "slow: the read may drag"),
    "beat_pause_s": (">=", 0.55, "major", "beats run into each other: no breath between parts of the story"),
    "sentence_pause_s": (">=", 0.33, "minor", "sentences run into each other"),
}


def _mono16k(x: np.ndarray, sr: int) -> np.ndarray:
    from scipy.signal import resample_poly

    x = x.mean(axis=1) if x.ndim == 2 else x
    x = np.asarray(x, dtype=np.float64)
    if sr != SR:
        g = np.gcd(int(sr), SR)
        x = resample_poly(x, SR // g, int(sr) // g)
    return x


def read_audio(path: Path) -> np.ndarray:
    import soundfile as sf

    x, sr = sf.read(str(path), dtype="float32", always_2d=False)
    return _mono16k(x, sr)


def frame_db(x: np.ndarray) -> np.ndarray:
    n = max(0, (len(x) - WIN) // HOP + 1)
    if n == 0:
        return np.zeros(0)
    idx = np.arange(WIN)[None, :] + HOP * np.arange(n)[:, None]
    fr = x[idx]
    return 10 * np.log10(np.mean(fr**2, axis=1) + 1e-12)


def yin_f0(x: np.ndarray) -> np.ndarray:
    """YIN pitch per 10 ms frame (0 where unvoiced). Vectorised difference function via FFT autocorrelation."""
    n = max(0, (len(x) - WIN) // HOP + 1)
    if n == 0:
        return np.zeros(0)
    tau_max = int(SR / FMIN)
    tau_min = int(SR / FMAX)
    idx = np.arange(WIN)[None, :] + HOP * np.arange(n)[:, None]
    fr = x[idx] - x[idx].mean(axis=1, keepdims=True)
    w = WIN - tau_max
    spec = np.fft.rfft(fr, 2 * WIN, axis=1)
    acf = np.fft.irfft(spec * np.conj(spec), axis=1)[:, : tau_max + 1]
    sq = np.cumsum(np.pad(fr**2, ((0, 0), (1, 0))), axis=1)
    energy0 = sq[:, w] - sq[:, 0]
    taus = np.arange(tau_max + 1)
    energy_tau = sq[:, np.minimum(taus + w, WIN)] - sq[:, taus]
    d = energy0[:, None] + energy_tau - 2 * acf
    d[:, 0] = 0
    cum = np.cumsum(d[:, 1:], axis=1)
    cmnd = np.ones_like(d)
    cmnd[:, 1:] = d[:, 1:] * taus[1:][None, :] / np.maximum(cum, 1e-12)
    f0 = np.zeros(n)
    loud = frame_db(x) > (np.percentile(frame_db(x), 95) - 30)
    for i in range(n):
        if not loud[i]:
            continue
        row = cmnd[i, tau_min:]
        below = np.where(row < YIN_THRESHOLD)[0]
        if len(below) == 0:
            continue
        k = below[0]
        while k + 1 < len(row) and row[k + 1] < row[k]:
            k += 1
        t = k + tau_min
        if 1 <= t < tau_max:  # parabolic refinement
            a, b, c = cmnd[i, t - 1], cmnd[i, t], cmnd[i, t + 1]
            den = a - 2 * b + c
            t = t + (0.5 * (a - c) / den if abs(den) > 1e-12 else 0.0)
        f0[i] = SR / t
    return f0


def clean_semitones(f0: np.ndarray) -> np.ndarray:
    """Semitones relative to the median voiced pitch, with octave jumps and single-frame spikes removed (NaN = unvoiced)."""
    st = np.full(len(f0), np.nan)
    v = f0 > 0
    if v.sum() < 10:
        return st
    med = np.median(f0[v])
    st[v] = 12 * np.log2(f0[v] / med)
    st[np.abs(st) > 10] = np.nan            # octave errors
    ok = ~np.isnan(st)
    for i in np.where(ok)[0]:               # isolated spikes vs a 5-frame local median
        lo, hi = max(0, i - 2), min(len(st), i + 3)
        loc = st[lo:hi][~np.isnan(st[lo:hi])]
        if len(loc) >= 3 and abs(st[i] - np.median(loc)) > 3:
            st[i] = np.nan
    return st


def silences(db_frames: np.ndarray) -> tuple[list[tuple[float, float]], tuple[float, float]]:
    """Silent runs (start, end s) inside the read, and the (start, end) of the read itself."""
    if len(db_frames) == 0:
        return [], (0.0, 0.0)
    thr = max(np.percentile(db_frames, 95) - 32.0, -60.0)
    sil = db_frames < thr
    speech = np.where(~sil)[0]
    if len(speech) == 0:
        return [], (0.0, 0.0)
    first, last = speech[0], speech[-1]
    runs, i = [], first
    while i <= last:
        if sil[i]:
            j = i
            while j <= last and sil[j]:
                j += 1
            runs.append((i * HOP / SR, j * HOP / SR))
            i = j
        else:
            i += 1
    return runs, (first * HOP / SR, (last + 1) * HOP / SR)


def _syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith(("le", "ee")) and n > 1:
        n -= 1
    return max(1, n)


def _sentences(words: list[dict]) -> list[list[dict]]:
    out, cur = [], []
    for w in words:
        if str(w.get("word", "")).startswith("["):
            continue
        cur.append(w)
        if re.search(r"[.?!][\"')\]]*$", str(w["word"])):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def measure(x: np.ndarray, words: list[dict] | None = None) -> dict:
    dbf = frame_db(x)
    f0 = yin_f0(x)
    st = clean_semitones(f0)
    voiced = st[~np.isnan(st)]
    runs, (t0, t1) = silences(dbf)
    pauses = [(a, b) for a, b in runs if b - a >= SILENCE_MIN_S]
    durs = np.array([b - a for a, b in pauses]) if pauses else np.zeros(0)
    speech_s = max(t1 - t0, 1e-6)

    # phrases between pauses >= PHRASE_GAP_S
    cuts = [t0] + [v for a, b in pauses if b - a >= PHRASE_GAP_S for v in (a, b)] + [t1]
    phrases = [(cuts[i], cuts[i + 1]) for i in range(0, len(cuts) - 1, 2) if cuts[i + 1] - cuts[i] > 0.25]
    t = np.arange(len(st)) * HOP / SR
    p_med, p_db = [], []
    for a, b in phrases:
        m = (t >= a) & (t < b)
        ps = st[m]
        ps = ps[~np.isnan(ps)]
        if len(ps) >= 8:
            p_med.append(float(np.median(ps)))
        if m.any():
            p_db.append(float(np.percentile(dbf[m[: len(dbf)]], 90)))
    plen = np.array([b - a for a, b in phrases]) if phrases else np.zeros(0)

    r: dict = {
        "duration_s": round(len(x) / SR, 2),
        "speech_s": round(speech_s, 2),
        "voiced_frames": len(voiced),
        "pitch_range_st": round(float(np.percentile(voiced, 90) - np.percentile(voiced, 10)), 2) if len(voiced) else 0.0,
        "pitch_std_st": round(float(np.std(voiced)), 2) if len(voiced) else 0.0,
        "phrase_pitch_spread_st": round(float(np.std(p_med)), 2) if len(p_med) >= 3 else None,
        "pauses": len(pauses),
        "pauses_per_min": round(len(pauses) / speech_s * 60, 1),
        "pause_mean_s": round(float(durs.mean()), 3) if len(durs) else 0.0,
        "pause_cv": round(float(durs.std() / durs.mean()), 3) if len(durs) >= 3 else None,
        "long_pauses": int((durs > 1.4).sum()),
        "phrases": len(phrases),
        "phrase_len_cv": round(float(plen.std() / plen.mean()), 3) if len(plen) >= 3 else None,
        "phrase_db_std": round(float(np.std(p_db)), 2) if len(p_db) >= 3 else None,
    }
    if words:
        sents = _sentences(words)
        rates = []
        breaths, ends = 0, 0
        for i, s in enumerate(sents):
            d = float(s[-1]["end"]) - float(s[0]["start"])
            if d > 0.6:
                rates.append(sum(_syllables(w["word"]) for w in s) / d)
            if i + 1 < len(sents):
                ends += 1
                a, b = float(s[-1]["end"]) - 0.25, float(sents[i + 1][0]["start"]) + 0.1
                if any(pa < b and pb > a and pb - pa >= PHRASE_GAP_S for pa, pb in pauses):
                    breaths += 1
        r["sentences"] = len(sents)
        r["rate_syl_s"] = round(float(np.mean(rates)), 2) if rates else None
        r["rate_syl_s_min"] = r["rate_syl_s"]
        r["rate_cv"] = round(float(np.std(rates) / np.mean(rates)), 3) if len(rates) >= 3 else None
        r["sentence_breath_ratio"] = round(breaths / ends, 2) if ends else None
    return r


def pacing_measures(x: np.ndarray, words: list[dict], parsed: dict) -> dict:
    """Words per minute and the median pause at beat changes and sentence ends (needs the script)."""
    from cogandcode.audio import pacing

    rows = pacing.gap_table(x, SR, words, pacing.script_tokens(parsed))
    beat = [r["gap_s"] for r in rows if r["kind"] in ("beat", "turn")]
    sent = [r["gap_s"] for r in rows if r["kind"] in ("sentence", "question")]
    wpm = pacing._wpm(words)
    return {
        "wpm": wpm,
        "wpm_floor": wpm,
        "beat_pause_s": round(float(np.median(beat)), 3) if beat else None,
        "sentence_pause_s": round(float(np.median(sent)), 3) if sent else None,
        "pause_points_matched": len(rows),
    }


def verdict(m: dict) -> dict:
    issues = []
    for key, (op, lim, level, what) in THRESHOLDS.items():
        v = m.get(key)
        if v is None:
            continue
        ok = v >= lim if op == ">=" else v <= lim
        if not ok:
            issues.append({"measure": key, "value": v, "limit": f"{op} {lim}", "level": level, "what": what})
    majors = sum(i["level"] == "major" for i in issues)
    return {"pass": majors == 0, "majors": majors, "minors": len(issues) - majors, "issues": issues}


def check_file(wav: Path, words_path: Path | None = None, script_path: Path | None = None) -> dict:
    words = None
    if words_path and words_path.exists():
        doc = json.loads(words_path.read_text(encoding="utf-8"))
        words = doc.get("words") or [w for s in doc.get("segments", []) for w in s.get("words", [])]
    x = read_audio(wav)
    m = measure(x, words)
    if words and script_path and script_path.exists():
        from cogandcode.cli.cogscript import parse as parse_script

        parsed = parse_script(script_path.read_text(encoding="utf-8"))
        if not parsed.get("wordless"):
            m.update(pacing_measures(x, words, parsed))
    return {"file": str(wav), "measures": m, **verdict(m), "thresholds": {k: f"{o} {v}" for k, (o, v, _, _) in THRESHOLDS.items()}}


def check_episode(eid: str, root: Path | None = None) -> dict:
    from cogandcode.core.paths import repo_root

    base = root or repo_root()
    folders = sorted(p for p in (base / "episodes").glob(f"*{eid}*") if p.is_dir())
    if len(folders) != 1:
        raise SystemExit(f"delivery: episode '{eid}' matched {len(folders)} folders")
    vd = folders[0] / "audio" / "voice"
    rep = check_file(vd / "voice.wav", vd / "words.json", folders[0] / "story" / "script.md")
    rep["file"] = "audio/voice/voice.wav"
    (vd / "delivery_report.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    return rep


def _print(rep: dict) -> None:
    m = rep["measures"]
    print(f"delivery: {'PASS' if rep['pass'] else 'FAIL'} ({rep['majors']} major, {rep['minors']} minor)")
    for k in ("pitch_range_st", "pitch_std_st", "phrase_pitch_spread_st", "pauses_per_min", "pause_cv", "long_pauses",
              "phrase_len_cv", "sentence_breath_ratio", "rate_syl_s", "rate_cv", "phrase_db_std", "wpm",
              "beat_pause_s", "sentence_pause_s"):
        if k in m:
            print(f"  {k:<24} {m[k]}")
    for i in rep["issues"]:
        print(f"  {i['level'].upper():<6} {i['measure']} = {i['value']} (want {i['limit']}): {i['what']}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Measure narration delivery (pitch movement, pauses, phrasing, pace)")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--episode")
    g.add_argument("--file", type=Path)
    ap.add_argument("--words", type=Path, help="words.json / voice_timeline.json for --file")
    ap.add_argument("--script", type=Path, help="story/script.md for --file (adds the pacing measures)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    rep = check_episode(a.episode) if a.episode else check_file(a.file, a.words, a.script)
    print(json.dumps(rep, indent=1)) if a.json else _print(rep)
    return 0 if rep["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
