"""Synthetic speech-shaped signal helper for offline audio DSP, mixer, and masking unit tests."""
from __future__ import annotations

import numpy as np

from cogandcode.audio.dsp import SR, bp, env_adsr, lp, norm, rng

_VOWELS = [
    (730, 1090, 2440),
    (530, 1840, 2480),
    (270, 2290, 3010),
    (570, 840, 2410),
    (300, 870, 2240),
    (660, 1720, 2410),
    (490, 1350, 1690),
]


def babble(lines: list[tuple[float, float]], seed: int = 0, f0: float = 125.0, total: float | None = None) -> np.ndarray:
    """Synthesize speech-band formant pulses across [(start, end), ...] for offline mixer/masking tests."""
    r = rng(seed)
    end = total or (max(b for _, b in lines) + 0.5 if lines else 1.0)
    out = np.zeros(int(end * SR))
    for a, b in lines:
        pos = a
        while pos < b - 0.08:
            syl = min(r.uniform(0.12, 0.26), b - pos)
            n = int(round(syl * SR))
            t = np.arange(n) / SR
            pitch = f0 * (1 + 0.08 * np.sin(2 * np.pi * r.uniform(0.5, 2) * t + r.random() * 6)) * r.uniform(0.92, 1.1)
            phase = np.cumsum(pitch) / SR
            glottal = (phase % 1.0) ** 3 - 0.25 + r.normal(0, 0.02, n)
            v = _VOWELS[r.integers(0, len(_VOWELS))]
            s = sum(bp(glottal, f * 0.9, f * 1.1) * g for f, g in zip(v, (1.0, 0.6, 0.25)))
            s += bp(r.uniform(-1, 1, n), 3000, 7000) * 0.05
            s *= env_adsr(syl, 0.02, 0.04, 0.8, 0.05)
            i = int(pos * SR)
            out[i : i + n] += s[: len(out) - i]
            pos += syl + (r.uniform(0.08, 0.2) if r.random() < 0.18 else r.uniform(0.0, 0.03))
    return norm(lp(out, 9000), 0.8)
