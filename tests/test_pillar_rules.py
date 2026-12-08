"""Stage 2 pillar rules, checked in a rolled-back transaction (database left untouched).
    .venv\Scripts\python.exe tests\test_pillar_rules.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import cog  # noqa: E402


def seed(cur, pillars: list[str]) -> None:
    """Insert committed Shorts oldest first (the last item is the most recent)."""
    cur.execute("DELETE FROM episodes WHERE id LIKE '1999-%%-pillar-fixture'")
    for i, p in enumerate(pillars):
        eid = f"1999-02-{i + 1:02d}-ep{800 + i}-pillar-fixture"
        cur.execute("INSERT INTO episodes (id, slug, kind, status, pillar, folder_path, created_at) VALUES "
                    "(%s,'fixture','short','active',%s,%s, now() - make_interval(days => %s))",
                    (eid, p, f"episodes/{eid}", 100 - i))


def main() -> int:
    conn = cog.connect()
    fails = []
    try:
        with conn.cursor() as cur:
            # Real Shorts would skew the history, so hide them inside this transaction; the rollback restores them.
            cur.execute("UPDATE episodes SET status = 'abandoned' WHERE kind = 'short' "
                        "AND id NOT LIKE '1999-%%-pillar-fixture' AND status <> 'abandoned'")
            hidden = cur.rowcount
            if hidden:
                print(f"note: {hidden} real Short(s) hidden for this test (rolled back afterwards)")
            cases = [
                ([], "A", "empty history picks the biggest target (A 40%)"),
                (["A", "A"], "B", "A twice in a row is blocked; next deficit is B"),
                (["A", "B", "A", "B", "A", "C"], "D", "D missing from the last 6 is forced"),
                (["A", "B", "C", "D", "A", "B", "C", "D"], "A", "balanced history follows the deficit (A)"),
            ]
            for hist, want, why in cases:
                seed(cur, hist)
                got = cog.pillar_table(cur)["suggested"]
                print(f"{'ok ' if got == want else 'BAD'} {hist} -> {got} (want {want}): {why}")
                if got != want:
                    fails.append(why)
    finally:
        conn.rollback()
        conn.close()
    print("PASS" if not fails else "FAIL: " + "; ".join(fails))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
