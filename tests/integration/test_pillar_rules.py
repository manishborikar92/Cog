"""Pillar rules checked against the JSON catalog store (no database required)."""
from __future__ import annotations

from cogandcode.cli import cog


def _entries(pillars: list[str]) -> list[dict]:
    return [
        {
            "id": f"1999-02-{i + 1:02d}-ep{800 + i}-pillar-fixture",
            "created_at": f"1999-02-{i + 1:02d}",
            "publish_at": f"1999-02-{len(pillars) - i + 1:02d}T12:00:00Z",
            "kind": "short",
            "status": "published",
            "pillar": p,
            "metrics_7d": None,
        }
        for i, p in enumerate(pillars)
    ]


def test_pillar_deficit_blocking_and_forcing_rules() -> None:
    cases = [
        ([], "A", "empty history picks the biggest target (A 40%)"),
        (["A", "A"], "B", "A twice in a row is blocked; next deficit is B"),
        (["A", "B", "A", "B", "A", "C"], "D", "D missing from the last 6 is forced"),
        (["A", "B", "C", "D", "A", "B", "C", "D"], "A", "balanced history follows the deficit (A)"),
    ]
    for hist, want, why in cases:
        got = cog.pillar_table(episodes=_entries(hist))["suggested"]
        assert got == want, f"{why}: got {got}, want {want}"
