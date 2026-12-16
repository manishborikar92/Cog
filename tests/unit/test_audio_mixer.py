"""Audio kit contract: determinism, the registry size, and the mixer's loudness and ducking targets."""
from __future__ import annotations

import numpy as np

from cogandcode.audio import bgm, sfx
from cogandcode.audio.dsp import Bus, write_wav
from cogandcode.audio.mixer import mix
from tests.unit import _audio_helpers as standin


def test_sfx_determinism_and_registry() -> None:
    a = sfx.render("latch_click", seed=4)
    b = sfx.render("latch_click", seed=4)
    c = sfx.render("latch_click", seed=5)
    assert np.array_equal(a, b), "sfx render is not deterministic for a fixed seed"
    assert not (len(a) == len(c) and np.array_equal(a, c)), "sfx seed has no effect"
    assert len(sfx.REGISTRY) >= 30, f"registry has {len(sfx.REGISTRY)} generators, need >= 30"
    for name in sfx.REGISTRY:
        x = sfx.render(name, seed=1)
        assert np.isfinite(x).all() and np.max(np.abs(x)) >= 0.05, f"sfx {name} is silent or non-finite"


def test_voiced_and_wordless_mix_targets(tmp_path) -> None:
    dur = 16.0
    st = bgm.render(bgm.EXAMPLES["editorial_tick"], dur, [{"start": 0, "energy": 0.5}, {"start": 7, "energy": 0.85}], seed=3)
    write_wav(tmp_path / "bgm.wav", st["mix"])
    bus = Bus(dur)
    for t, name in [(1.0, "latch_click"), (6.6, "whoosh"), (7.0, "reveal_hit"), (12.0, "spring_snap")]:
        bus.add(sfx.render(name, seed=1), t - (0.35 if name == "reveal_hit" else 0), -3)
    write_wav(tmp_path / "sfx.wav", bus.x)
    write_wav(tmp_path / "voice.wav", standin.babble([(0.8, 4.0), (5.0, 8.6), (10.0, 14.5)], seed=2, total=dur))

    r = mix(tmp_path / "mix.wav", tmp_path / "bgm.wav", tmp_path / "voice.wav", tmp_path / "sfx.wav")
    f = r["master"]["final"]
    assert abs(f["I"] + 14) <= 0.5, f"integrated loudness {f['I']} LUFS, want -14 +/- 0.5"
    assert f["TP"] <= -1.0, f"true peak {f['TP']} dBTP, want <= -1"
    dk = r["ducking"]["during_voice_db"]
    assert dk is not None and dk >= 8, f"ducking {dk} dB under the voice, want >= 8"

    w = mix(tmp_path / "mix_wordless.wav", tmp_path / "bgm.wav", None, tmp_path / "sfx.wav")
    assert w["master"]["pass"], f"wordless mix failed the master targets: {w['master']['final']}"
