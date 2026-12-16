"""Mixer width stage (G-19): mono-compatible bed widening, and a near-mono mix still clears the AAC floor."""
from __future__ import annotations

import numpy as np

from cogandcode.audio import bgm, sfx
from cogandcode.audio.dsp import Bus, write_wav
from cogandcode.audio.mixer import AAC_FLOOR_KBPS, WIDTH_MAX_GAIN, mix, stereo_stats, widen
from tests.unit import _audio_helpers as standin


def _mono_bed(seconds: float = 6.0) -> np.ndarray:
    st = bgm.render(bgm.EXAMPLES["diorama_night"], seconds, [{"start": 0, "energy": 0.6}], seed=2)
    m = st["mix"].mean(axis=1, keepdims=True)
    return np.repeat(m, 2, axis=1)


def test_widen_is_mono_compatible_and_deterministic() -> None:
    x = _mono_bed()
    y, info = widen(x, -6.0, seed=1)
    y2, _ = widen(x, -6.0, seed=1)
    assert np.array_equal(y, y2), "width stage is not deterministic"
    assert np.allclose(y.mean(axis=1), x.mean(axis=1), atol=1e-12), "width changed the mono fold-down"
    assert info["before"]["side_mid_db"] is None or info["before"]["side_mid_db"] < -100
    assert 0 < info["gain"] <= WIDTH_MAX_GAIN
    assert info["after"]["side_mid_db"] >= -9.0, f"bed still near-mono: {info['after']}"
    assert info["after"]["correlation"] > 0.5, "width went past gentle (L/R barely correlated)"


def test_widen_leaves_a_wide_bed_alone() -> None:
    r = np.random.default_rng(0)
    x = r.standard_normal((48_000, 2)) * 0.1  # uncorrelated: already very wide
    y, info = widen(x, -6.0)
    assert info["gain"] == 0.0 and np.array_equal(x, y)
    assert stereo_stats(np.zeros((100, 2)))["side_mid_db"] is None


def test_near_mono_mix_clears_the_aac_floor(tmp_path) -> None:
    dur = 14.0
    write_wav(tmp_path / "bgm.wav", _mono_bed(dur))
    bus = Bus(dur)
    for t, name in [(1.0, "latch_click"), (5.6, "whoosh"), (9.0, "thud")]:
        bus.add(sfx.render(name, seed=1), t, -4)  # pan 0: a mono SFX bed
    write_wav(tmp_path / "sfx.wav", bus.x)
    write_wav(tmp_path / "voice.wav", standin.babble([(0.5, 6.0), (7.0, 13.5)], seed=3, total=dur))
    r = mix(tmp_path / "mix.wav", tmp_path / "bgm.wav", tmp_path / "voice.wav", tmp_path / "sfx.wav",
            stems_dir=tmp_path / "stems")
    st = r["stereo"]
    assert st["pass"] and st["aac_probe_kbps"] >= AAC_FLOOR_KBPS, f"AAC probe {st['aac_probe_kbps']} kbps"
    assert st["master"]["mono_fold_db"] > -1.0, "the mix lost level in mono"
    assert all(b["gain"] > 0 for b in st["beds"].values()), "mono beds were not widened"
    assert r["master"]["pass"], r["master"]["final"]
    assert (tmp_path / "stems" / "voice.wav").exists() and (tmp_path / "stems" / "sfx.wav").exists()
    again = mix(tmp_path / "mix2.wav", tmp_path / "bgm.wav", tmp_path / "voice.wav", tmp_path / "sfx.wav")
    assert (tmp_path / "mix2.wav").read_bytes() == (tmp_path / "mix.wav").read_bytes(), "the mix is not reproducible"
    assert again["stereo"]["probe_kbps_by_pass"] == st["probe_kbps_by_pass"]
