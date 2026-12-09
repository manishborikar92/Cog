"""Stage 2 pillar rules, checked in a rolled-back transaction (database left untouched)."""
from __future__ import annotations

import pytest

from cogandcode.cli import cog


def _seed(cur, pillars: list[str]) -> None:
    cur.execute("DELETE FROM episodes WHERE id LIKE '1999-%%-pillar-fixture'")
    for i, p in enumerate(pillars):
        eid = f"1999-02-{i + 1:02d}-ep{800 + i}-pillar-fixture"
        cur.execute(
            "INSERT INTO episodes (id, slug, kind, status, pillar, folder_path, created_at) VALUES "
            "(%s,'fixture','short','active',%s,%s, now() - make_interval(days => %s))",
            (eid, p, f"episodes/{eid}", 100 - i),
        )


@pytest.mark.db
def test_pillar_deficit_blocking_and_forcing_rules(db_conn) -> None:
    with db_conn.cursor() as cur:
        cur.execute(
            "UPDATE episodes SET status = 'abandoned' WHERE kind = 'short' "
            "AND id NOT LIKE '1999-%%-pillar-fixture' AND status <> 'abandoned'"
        )
        cases = [
            ([], "A", "empty history picks the biggest target (A 40%)"),
            (["A", "A"], "B", "A twice in a row is blocked; next deficit is B"),
            (["A", "B", "A", "B", "A", "C"], "D", "D missing from the last 6 is forced"),
            (["A", "B", "C", "D", "A", "B", "C", "D"], "A", "balanced history follows the deficit (A)"),
        ]
        for hist, want, why in cases:
            _seed(cur, hist)
            got = cog.pillar_table(cur)["suggested"]
            assert got == want, f"{why}: got {got}, want {want}"
