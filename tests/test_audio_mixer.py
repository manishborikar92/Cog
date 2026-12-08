r"""Audio kit contract: determinism, the registry size, and the mixer's loudness and ducking targets.

Renders ~16 s of BGM, SFX and the procedural stand-in voice into a temporary folder (0 credits).
    .venv\Scripts\python.exe tests\test_audio_mixer.py
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from audio_kit import bgm, sfx, standin  # noqa: E402
from audio_kit.dsp import Bus, write_wav  # noqa: E402
from audio_kit.mixer import mix  # noqa: E402


def main() -> int:
    fails = []
    # determinism: same name + seed + params -> identical samples; a different seed differs
    a, b, c = sfx.render("latch_click", seed=4), sfx.render("latch_click", seed=4), sfx.render("latch_click", seed=5)
    if not np.array_equal(a, b):
        fails.append("sfx render is not deterministic for a fixed seed")
    if len(a) == len(c) and np.array_equal(a, c):
        fails.append("sfx seed has no effect")
    if len(sfx.REGISTRY) < 30:
        fails.append(f"registry has {len(sfx.REGISTRY)} generators, need >= 30")
    for name in sfx.REGISTRY:
        x = sfx.render(name, seed=1)
        if not np.isfinite(x).all() or np.max(np.abs(x)) < 0.05:
            fails.append(f"sfx {name} is silent or non-finite")
    # mix: voice present -> -14 +/- 0.5 LUFS, TP <= -1 dBTP, >= 8 dB ducking under the voice
    tmp = Path(tempfile.mkdtemp(prefix="cog_mixtest_"))
    try:
        D = 16.0
        st = bgm.render("editorial_tick", D, [{"start": 0, "energy": 0.5}, {"start": 7, "energy": 0.85}], seed=3)
        write_wav(tmp / "bgm.wav", st["mix"])
        bus = Bus(D)
        for t, n in [(1.0, "latch_click"), (6.6, "whoosh"), (7.0, "reveal_hit"), (12.0, "spring_snap")]:
            bus.add(sfx.render(n, seed=1), t - (0.35 if n == "reveal_hit" else 0), -3)
        write_wav(tmp / "sfx.wav", bus.x)
        write_wav(tmp / "voice.wav", standin.babble([(0.8, 4.0), (5.0, 8.6), (10.0, 14.5)], seed=2, total=D))
        r = mix(tmp / "mix.wav", tmp / "bgm.wav", tmp / "voice.wav", tmp / "sfx.wav")
        f = r["master"]["final"]
        if abs(f["I"] + 14) > 0.5:
            fails.append(f"integrated loudness {f['I']} LUFS, want -14 +/- 0.5")
        if f["TP"] > -1.0:
            fails.append(f"true peak {f['TP']} dBTP, want <= -1")
        dk = r["ducking"]["during_voice_db"]
        if dk is None or dk < 8:
            fails.append(f"ducking {dk} dB under the voice, want >= 8")
        w = mix(tmp / "mix_wordless.wav", tmp / "bgm.wav", None, tmp / "sfx.wav")
        if not w["master"]["pass"]:
            fails.append(f"wordless mix failed the master targets: {w['master']['final']}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for x in fails:
        print("FAIL:", x)
    if not fails:
        print(f"ok: {len(sfx.REGISTRY)} sfx deterministic and audible; mix {f['I']} LUFS / {f['TP']} dBTP, "
              f"ducking {dk} dB; wordless mix passes")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
