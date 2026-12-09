r"""cogandcode.audio.mixer: voice + BGM + SFX into a mastered mix (48 kHz stereo, -14 LUFS, <= -1 dBTP).

    .venv\Scripts\python.exe -m cogandcode.audio.mixer --bgm bgm.wav [--voice voice.wav] [--sfx sfx.wav] --out mix.wav

FFmpeg filtergraph:
  voice: high-pass 90 Hz, gentle compressor  ──┬─────────────────────────────┐
  bgm:   level ── sidechaincompress (keyed by voice, ~10 dB ducking) ──────────┼─ amix ─ master
  sfx:   level ── limiter (SFX bus) ──────────────────────────────────────────┘
Master: 4x-oversampled limiter with iterated make-up gain, then a linear
trim to exactly -14 LUFS. Every run writes a report with measured loudness, true peak and ducking depth.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from .dsp import SR, db, read_wav

TARGET_I = -14.0
TARGET_TP = -1.0
LEVELS = {"voice": 0.0, "bgm": -9.0, "sfx": -5.0}
LEVELS_WORDLESS = {"bgm": -2.0, "sfx": -3.0}
DUCK = "threshold=0.05:ratio=3:attack=12:release=380:knee=3:makeup=1"


def _run(args):
    p = subprocess.run(args, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(f"ffmpeg failed: {' '.join(args[:6])}…\n{p.stderr[-1500:]}")
    return p


def loudness(path) -> dict:
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "loudnorm=I=-14:TP=-1:LRA=11:print_format=json", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    t = p.stderr
    d = json.loads(t[t.rfind("{") : t.rfind("}") + 1])
    return {"I": float(d["input_i"]), "TP": float(d["input_tp"]), "LRA": float(d["input_lra"])}


def master(raw: Path, out: Path) -> dict:
    """Limiter with iterated make-up gain, then a linear trim to TARGET_I (keeps TP <= TARGET_TP)."""
    m0 = loudness(raw)
    gain = TARGET_I - m0["I"]
    pre = out.with_name(out.stem + "_limited.wav")
    m = m0
    for _ in range(5):
        limit = db(-3.2 - gain)
        limit = min(max(limit, 0.0625), 1.0)
        _run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(raw),
                "-af",
                f"aresample=192000,alimiter=limit={limit:.5f}:attack=2:release=80:asc=1:level=disabled,"
                f"aresample=48000,volume={gain:.2f}dB",
                "-ar",
                str(SR),
                "-ac",
                "2",
                "-c:a",
                "pcm_s24le",
                str(pre),
            ]
        )
        m = loudness(pre)
        err = TARGET_I - m["I"]
        if abs(err) < 0.15:
            break
        gain += err
    trim = TARGET_I - m["I"]
    _run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(pre),
            "-af",
            f"volume={trim:.2f}dB",
            "-ar",
            str(SR),
            "-ac",
            "2",
            "-c:a",
            "pcm_s24le",
            str(out),
        ]
    )
    pre.unlink(missing_ok=True)
    final = loudness(out)
    return {
        "raw": m0,
        "makeup_db": round(gain, 2),
        "trim_db": round(trim, 2),
        "final": final,
        "pass": abs(final["I"] - TARGET_I) <= 0.5 and final["TP"] <= TARGET_TP,
    }


def ducking_depth(voice: Path, bgm_dry: Path, bgm_ducked: Path, win=0.05) -> dict:
    """Mean BGM attenuation (dB) in windows where the voice is active, vs windows where it is not."""
    v, b0, b1 = (read_wav(p).mean(axis=1) for p in (voice, bgm_dry, bgm_ducked))
    n = min(len(v), len(b0), len(b1))
    w = int(win * SR)
    k = n // w
    rms = lambda x: np.sqrt(np.mean(x[: k * w].reshape(k, w) ** 2, axis=1) + 1e-12)
    rv, r0, r1 = rms(v), rms(b0), rms(b1)
    active = rv > np.max(rv) * db(-30)
    audible = r0 > np.max(r0) * db(-40)
    on = active & audible
    off = (~active) & audible
    red = 20 * np.log10(r0 / r1)
    return {
        "during_voice_db": round(float(np.median(red[on])), 2) if on.any() else None,
        "between_lines_db": round(float(np.median(red[off])), 2) if off.any() else None,
        "voiced_fraction": round(float(on.mean()), 3),
    }


def mix(
    out: Path,
    bgm: Path,
    voice: Path | None = None,
    sfx: Path | None = None,
    levels: dict | None = None,
    report: Path | None = None,
) -> dict:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    lv = dict(LEVELS if voice else LEVELS_WORDLESS)
    lv.update(levels or {})
    tmp = Path(tempfile.mkdtemp(prefix="cog_mix_"))
    raw = tmp / "mix_raw.wav"
    inputs, fc, labels = [], [], []
    idx = 0
    if voice:
        inputs += ["-i", str(voice)]
        fc.append(
            f"[{idx}:a]aformat=sample_rates={SR}:channel_layouts=stereo,highpass=f=90,"
            f"acompressor=threshold=-24dB:ratio=3:attack=5:release=120:makeup=3,volume={lv['voice']}dB,asplit=2[v][vk]"
        )
        idx += 1
        labels.append("[v]")
    inputs += ["-i", str(bgm)]
    fc.append(f"[{idx}:a]aformat=sample_rates={SR}:channel_layouts=stereo,volume={lv['bgm']}dB,asplit=2[b][bdry]")
    if voice:
        fc.append(f"[b][vk]sidechaincompress={DUCK},asplit=2[bd][bdout]")
        labels.append("[bd]")
    else:
        fc.append("[b]anull,asplit=2[bd][bdout]")
        labels.append("[bd]")
    idx += 1
    if sfx:
        inputs += ["-i", str(sfx)]
        fc.append(
            f"[{idx}:a]aformat=sample_rates={SR}:channel_layouts=stereo,volume={lv['sfx']}dB,"
            f"alimiter=limit=0.7:attack=1:release=40:level=disabled[s]"
        )
        labels.append("[s]")
        idx += 1
    fc.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=longest[m]")
    graph = ";".join(fc)
    _run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            *inputs,
            "-filter_complex",
            graph,
            "-map",
            "[m]",
            "-c:a",
            "pcm_s24le",
            "-ar",
            str(SR),
            str(raw),
            "-map",
            "[bdry]",
            "-c:a",
            "pcm_s24le",
            str(tmp / "bgm_dry.wav"),
            "-map",
            "[bdout]",
            "-c:a",
            "pcm_s24le",
            str(tmp / "bgm_ducked.wav"),
        ]
    )
    res = {
        "levels_db": lv,
        "inputs": {"voice": str(voice) if voice else None, "bgm": str(bgm), "sfx": str(sfx) if sfx else None},
    }
    res["master"] = master(raw, out)
    if voice:
        res["ducking"] = ducking_depth(Path(voice), tmp / "bgm_dry.wav", tmp / "bgm_ducked.wav")
    res["out"] = str(out)
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()
    if report:
        Path(report).write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bgm", required=True)
    ap.add_argument("--voice")
    ap.add_argument("--sfx")
    ap.add_argument("--out", required=True)
    ap.add_argument("--report")
    ap.add_argument("--levels", help='JSON, e.g. {"bgm": -10}')
    a = ap.parse_args()
    r = mix(
        Path(a.out),
        Path(a.bgm),
        Path(a.voice) if a.voice else None,
        Path(a.sfx) if a.sfx else None,
        json.loads(a.levels) if a.levels else None,
        Path(a.report) if a.report else None,
    )
    print(json.dumps(r, indent=1))
    return 0 if r["master"]["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
