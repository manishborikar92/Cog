r"""cogandcode.audio.mixer: voice + BGM + SFX into a mastered mix (48 kHz stereo, -14 LUFS, <= -1 dBTP).

    .venv\Scripts\python.exe -m cogandcode.audio.mixer --bgm bgm.wav [--voice voice.wav] [--sfx sfx.wav] --out mix.wav

FFmpeg filtergraph:
  voice: high-pass 90 Hz, gentle compressor  ─────────────┬──────────────────────────────┐
  bgm:   level ── sidechaincompress (keyed by voice, ~10 dB ducking) ───────────────────┤
  bgm width (pure side): level ── gentle sidechaincompress (ratio 1.6) ─────────────────┼─ amix ─ master
  sfx:   width ── level ── limiter (SFX bus) ───────────────────────────────────────────┘
Width (numpy, before ffmpeg; music and SFX beds only, never the voice): a seeded velvet-noise decorrelation of
the bed's mid above 300 Hz is added to its side, just enough to bring the bed to WIDTH_TARGET_DB side/mid
(gain capped at WIDTH_MAX_GAIN). L+R is untouched, so the mono fold-down is bit-identical. The BGM's added width
is a separate pure-side stream that ducks more gently than the bed (mid-side ducking: the centre stays clear
for the voice). Why: a near-mono master lets the AAC encoder drop below the export spec's 340 kbps floor
(Short #1 round 1: 325 kbps). So every master is probe-encoded like cog-finalize; under AAC_TARGET_KBPS the
mix re-runs with the next WIDTH_PASSES step (3 dB wider, then the added width left unducked), at most twice.
Master: 4x-oversampled limiter with iterated make-up gain, then a linear trim to exactly -14 LUFS.
Every run writes a report with measured loudness, true peak, ducking depth, stereo width and the AAC probe.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve

from .dsp import SR, db, hp, read_wav

TARGET_I = -14.0
TARGET_TP = -1.0
LEVELS = {"voice": 0.0, "bgm": -9.0, "sfx": -5.0}
LEVELS_WORDLESS = {"bgm": -2.0, "sfx": -3.0}
DUCK = "threshold=0.05:ratio=3:attack=12:release=380:knee=3:makeup=1"
WIDTH_TARGET_DB = -6.0      # bed side/mid after the width stage: an ordinary music image (the BGM engine gives about -7.5)
WIDTH_MAX_GAIN = 0.8        # cap on the decorrelated side added (x mid above 300 Hz): stays gentle
WIDTH_HP_HZ = 300           # the decorrelated side stays above this, so the low end remains mono
BGM_SIDE_DUCK = "threshold=0.05:ratio=1.6:attack=12:release=380:knee=3:makeup=1"  # the added width ducks gently
# (bed side/mid target dB, how the BGM's added width ducks): pass 1, then the escalations if the AAC probe is short
WIDTH_PASSES = ((WIDTH_TARGET_DB, "gentle"), (WIDTH_TARGET_DB + 3.0, "gentle"), (WIDTH_TARGET_DB + 3.0, "none"))
VOICE_CHAIN = "highpass=f=90,acompressor=threshold=-24dB:ratio=3:attack=5:release=120:makeup=3,volume={voice}dB"
SFX_CHAIN = "volume={sfx}dB,alimiter=limit=0.7:attack=1:release=40:level=disabled"
AAC_FLOOR_KBPS = 340        # export spec / check_spec.AUDIO_KBPS lower bound
AAC_TARGET_KBPS = 352       # the probe must clear the floor with this margin, or the beds widen and re-mix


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


def _velvet(seed: int, ms: float = 25.0, density: int = 1500) -> np.ndarray:
    """A sparse, seeded +/-1 impulse train with a decaying envelope: a flat-ish, short decorrelation filter."""
    r = np.random.default_rng(seed)
    n = int(ms / 1000 * SR)
    step = SR / density
    h = np.zeros(n)
    for i in range(int(n / step)):
        pos = int(i * step + r.uniform(0, step - 1))
        if pos < n:
            h[pos] = r.choice((-1.0, 1.0)) * np.exp(-3.0 * pos / n)
    return h / np.sqrt(np.sum(h**2))


def stereo_stats(x: np.ndarray) -> dict:
    """side/mid energy (dB), L/R correlation and the mono fold-down level vs the stereo level (dB)."""
    m, s = (x[:, 0] + x[:, 1]) / 2, (x[:, 0] - x[:, 1]) / 2
    em, es = float(np.mean(m**2)), float(np.mean(s**2))
    el, er = float(np.mean(x[:, 0] ** 2)), float(np.mean(x[:, 1] ** 2))
    corr = float(np.sum(x[:, 0] * x[:, 1]) / (np.sqrt(np.sum(x[:, 0] ** 2) * np.sum(x[:, 1] ** 2)) + 1e-20))
    return {
        "side_mid_db": round(10 * np.log10((es + 1e-20) / (em + 1e-20)), 2) if em > 1e-12 else None,
        "correlation": round(corr, 3),
        "mono_fold_db": round(10 * np.log10((em + 1e-20) / ((el + er) / 2 + 1e-20)), 2) if em > 1e-12 else None,
    }


def widen(x: np.ndarray, target_db: float = WIDTH_TARGET_DB, seed: int = 1) -> tuple[np.ndarray, dict]:
    """Mono-compatible width for a music or SFX bed (never the voice): side += g * D(highpass(mid)), with D a
    seeded velvet-noise decorrelator and g just large enough to reach target_db side/mid (capped). The mid,
    and so the mono fold-down, is unchanged."""
    m, s = (x[:, 0] + x[:, 1]) / 2, (x[:, 0] - x[:, 1]) / 2
    em, es = float(np.mean(m**2)), float(np.mean(s**2))
    info = {"before": stereo_stats(x), "gain": 0.0}
    if em < 1e-12:
        info["after"] = info["before"]
        return x, info
    d = fftconvolve(hp(m, WIDTH_HP_HZ, 2), _velvet(seed))[: len(m)]
    ed = float(np.mean(d**2))
    need = db(target_db) ** 2 * em - es
    g = min(np.sqrt(need / ed), WIDTH_MAX_GAIN) if need > 0 and ed > 1e-20 else 0.0
    y = np.stack([m + s + g * d, m - s - g * d], axis=1) if g else x
    info.update(gain=round(float(g), 3), after=stereo_stats(y))
    return y, info


def aac_probe_kbps(path: Path) -> float:
    """Encode like cog-finalize (AAC-LC 384k, 48 kHz stereo) and return the stream bitrate in kbps."""
    with tempfile.TemporaryDirectory(prefix="cog_aac_") as td:
        out = Path(td) / "probe.m4a"
        _run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(path), "-c:a", "aac", "-profile:a",
              "aac_low", "-b:a", "384k", "-ar", str(SR), "-ac", "2", str(out)])
        p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=bit_rate",
                            "-of", "csv=p=0", str(out)], capture_output=True, text=True, check=False)
        return round(float(p.stdout.strip() or 0) / 1000, 1)


def _bed(src: Path, dst: Path, target_db: float, seed: int, side: Path | None = None) -> dict:
    """Resample a bed to 48 kHz stereo float, widen it and write it unclipped (float32) for the filtergraph.
    With side, dst keeps the bed as it was and the added width goes to side as a pure-side stream (+d, -d),
    so the filtergraph can duck it more gently than the bed (BGM_SIDE_DUCK)."""
    flt = dst.with_name(dst.stem + "_in.wav")
    _run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-ar", str(SR), "-ac", "2",
          "-c:a", "pcm_f32le", str(flt)])
    x = read_wav(flt)
    y, info = widen(x, target_db, seed)
    if side is None:
        wavfile.write(str(dst), SR, y.astype(np.float32))
    else:
        wavfile.write(str(dst), SR, x.astype(np.float32))
        wavfile.write(str(side), SR, (y - x).astype(np.float32))
    flt.unlink(missing_ok=True)
    return info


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
    stems_dir: Path | None = None,
) -> dict:
    """Mix and master. stems_dir, when given, receives the mix-level (pre-master) voice.wav and sfx.wav,
    which the per-word masking check (cogandcode.audio.masking) reads."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    lv = dict(LEVELS if voice else LEVELS_WORDLESS)
    lv.update(levels or {})
    tmp = Path(tempfile.mkdtemp(prefix="cog_mix_"))
    raw = tmp / "mix_raw.wav"
    passes = []
    for target, side_duck in WIDTH_PASSES:
        if passes and side_duck == passes[-1]["bgm_width_ducking"] and all(
            b["gain"] >= WIDTH_MAX_GAIN for b in passes[-1]["beds"].values()
        ):
            continue  # the beds are already at the width cap: a wider target would give the same mix
        beds = {"bgm": _bed(Path(bgm), tmp / "bgm_w.wav", target, seed=101, side=tmp / "bgm_side.wav")}
        if sfx:
            beds["sfx"] = _bed(Path(sfx), tmp / "sfx_w.wav", target, seed=202)
        side = tmp / "bgm_side.wav" if beds["bgm"]["gain"] else None
        _render_graph(tmp, raw, tmp / "bgm_w.wav", voice, tmp / "sfx_w.wav" if sfx else None, lv, stems_dir, side,
                      BGM_SIDE_DUCK if side_duck == "gentle" else None)
        m = master(raw, out)
        kbps = aac_probe_kbps(out)
        passes.append({"target_side_mid_db": target, "bgm_width_ducking": side_duck, "beds": beds,
                       "aac_probe_kbps": kbps})
        if kbps >= AAC_TARGET_KBPS:
            break
    kbps = passes[-1]["aac_probe_kbps"]
    res = {
        "levels_db": lv,
        "inputs": {"voice": str(voice) if voice else None, "bgm": str(bgm), "sfx": str(sfx) if sfx else None},
        "master": m,
        "stereo": {
            "master": stereo_stats(read_wav(out)),
            "beds": passes[-1]["beds"],
            "target_side_mid_db": passes[-1]["target_side_mid_db"],
            "bgm_width_ducking": passes[-1]["bgm_width_ducking"],
            "passes": len(passes),
            "probe_kbps_by_pass": [q["aac_probe_kbps"] for q in passes],
            "aac_probe_kbps": kbps,
            "aac_floor_kbps": AAC_FLOOR_KBPS,
            "aac_target_kbps": AAC_TARGET_KBPS,
            "pass": kbps >= AAC_FLOOR_KBPS,
        },
    }
    if voice:
        res["ducking"] = ducking_depth(Path(voice), tmp / "bgm_dry.wav", tmp / "bgm_ducked.wav")
    res["out"] = str(out)
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()
    if report:
        Path(report).write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


def _keyed(main: str, key: str, params: str, n: int) -> str:
    """sidechaincompress, made reproducible. In ffmpeg 7 its output length depends on which input's EOF the
    scheduler delivers first, so a run drops a random number of the bed's last frames (and the AAC probe of the
    same mix moved by +/-10 kbps). Padding both inputs past the end and trimming to n samples fixes the length."""
    t = key.strip("[]")
    return (f"{key}apad=pad_dur=2[{t}p];{main}apad=pad_dur=1[{t}m];[{t}m][{t}p]sidechaincompress={params},"
            f"atrim=end_sample={n}")


def _samples(path: Path) -> int:
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=False)
    return round(float(p.stdout.strip() or 0) * SR)


def _render_graph(tmp: Path, raw: Path, bgm: Path, voice: Path | None, sfx: Path | None, lv: dict,
                  stems_dir: Path | None, bgm_side: Path | None = None, side_duck: str | None = BGM_SIDE_DUCK) -> None:
    inputs, fc, labels, extra = [], [], [], []
    n = _samples(bgm)  # each ducked stream keeps the bed's own length; amix runs to the longest input
    idx = 0
    if voice:
        inputs += ["-i", str(voice)]
        fc.append(
            f"[{idx}:a]aformat=sample_rates={SR}:channel_layouts=stereo,{VOICE_CHAIN.format(voice=lv['voice'])},"
            f"asplit=4[v][vk][vk2][vout]"
        )
        idx += 1
        labels.append("[v]")
        extra.append(("[vout]", "voice.wav"))
    inputs += ["-i", str(bgm)]
    fc.append(f"[{idx}:a]aformat=sample_rates={SR}:channel_layouts=stereo,volume={lv['bgm']}dB,asplit=2[b][bdry]")
    if voice:
        fc.append(f"{_keyed('[b]', '[vk]', DUCK, n)},asplit=2[bd][bdout]")
    else:
        fc.append("[b]anull,asplit=2[bd][bdout]")
    labels.append("[bd]")
    idx += 1
    side_keyed = bool(bgm_side and voice and side_duck)
    if bgm_side:
        inputs += ["-i", str(bgm_side)]
        duck = f"{_keyed('[bs]', '[vk2]', side_duck, n)}[bsd]" if side_keyed else "[bs]anull[bsd]"
        fc.append(f"[{idx}:a]aformat=sample_rates={SR}:channel_layouts=stereo,volume={lv['bgm']}dB[bs];{duck}")
        labels.append("[bsd]")
        idx += 1
    if voice and not side_keyed:
        fc.append("[vk2]anullsink")
    if sfx:
        inputs += ["-i", str(sfx)]
        fc.append(
            f"[{idx}:a]aformat=sample_rates={SR}:channel_layouts=stereo,{SFX_CHAIN.format(sfx=lv['sfx'])},"
            f"asplit=2[s][sout]"
        )
        labels.append("[s]")
        extra.append(("[sout]", "sfx.wav"))
        idx += 1
    fc.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=longest[m]")
    outs = []
    for label, name in extra:
        dst = Path(stems_dir) / name if stems_dir else tmp / f"stem_{name}"
        dst.parent.mkdir(parents=True, exist_ok=True)
        outs += ["-map", label, "-c:a", "pcm_s24le", "-ar", str(SR), str(dst)]
    _run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *inputs,
            "-filter_complex", ";".join(fc),
            "-map", "[m]", "-c:a", "pcm_s24le", "-ar", str(SR), str(raw),
            "-map", "[bdry]", "-c:a", "pcm_s24le", str(tmp / "bgm_dry.wav"),
            "-map", "[bdout]", "-c:a", "pcm_s24le", str(tmp / "bgm_ducked.wav"),
            *outs,
        ]
    )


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
    return 0 if r["master"]["pass"] and r["stereo"]["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
