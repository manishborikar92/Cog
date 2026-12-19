"""Delivery measures: a monotone, unbroken read fails; a read that moves and breathes passes."""
from __future__ import annotations

import numpy as np

from cogandcode.audio import delivery

SR = delivery.SR


def _tone(semitones: list[float], seg_s: float = 0.9, gaps: list[float] | None = None, base: float = 120.0) -> np.ndarray:
    out = []
    rng = np.random.default_rng(1)
    for i, st in enumerate(semitones):
        t = np.arange(int(seg_s * SR)) / SR
        f = base * 2 ** ((st + 0.8 * np.sin(2 * np.pi * 1.3 * t)) / 12)
        ph = 2 * np.pi * np.cumsum(f) / SR
        amp = 0.25 * (1 + 0.3 * rng.standard_normal())
        out.append(abs(amp) * (np.sin(ph) + 0.4 * np.sin(2 * ph)))
        g = (gaps or [0.3] * len(semitones))[i % len(gaps or [1])]
        out.append(np.zeros(int(g * SR)))
    return np.concatenate(out)


def test_yin_tracks_a_known_pitch() -> None:
    t = np.arange(SR) / SR
    f0 = delivery.yin_f0(0.3 * np.sin(2 * np.pi * 150 * t))
    v = f0[f0 > 0]
    assert len(v) > 50 and abs(np.median(v) - 150) < 3


def test_flat_read_fails_and_moving_read_passes() -> None:
    flat = delivery.measure(_tone([0.0] * 12, gaps=[0.4]))
    moving = delivery.measure(_tone([0, 4, -3, 6, -1, 3, -4, 5, 1, -2, 4, -3], gaps=[0.4, 0.7, 0.5, 1.0]))
    vf, vm = delivery.verdict(flat), delivery.verdict(moving)
    assert not vf["pass"] and any(i["measure"] == "phrase_pitch_spread_st" for i in vf["issues"]), vf
    assert vm["pass"], vm
    assert moving["phrase_pitch_spread_st"] > flat["phrase_pitch_spread_st"] + 2
    assert flat["pause_cv"] < 0.1 < moving["pause_cv"]
