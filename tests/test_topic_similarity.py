"""Anti-repetition test: `cog topic similar` must flag a planted near-duplicate and clear a distinct topic.

Runs inside one transaction that is rolled back, so the database is left untouched.
    .venv\\Scripts\\python.exe tests\\test_topic_similarity.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import cog  # noqa: E402

HISTORY = [
    ("How a mechanical watch keeps time without batteries",
     "A wound mainspring stores energy; the escapement and balance wheel release it in tiny equal ticks so "
     "the gear train advances at a steady rate."),
    ("Why gas pump nozzles shut off by themselves",
     "A venturi in the nozzle pulls air through a small sensing tube; when fuel covers the tube tip the "
     "vacuum trips a diaphragm that snaps the valve shut."),
    ("Why progress bars lie to you",
     "Progress bars estimate from completed steps, not time, and designers add easing and fake pauses so "
     "waiting feels shorter."),
]
NEAR_DUPLICATE = ("The trick that stops a fuel nozzle from overflowing your tank",
                  "When gasoline covers a tiny sensing tube in the nozzle, suction from a venturi pulls a "
                  "diaphragm that closes the valve automatically.")
PARAPHRASE = ("Why the pump clicks off when your tank is full",
              "Fuel rising in the tank blocks a little air hole near the spout tip; the resulting suction flips "
              "a valve closed.")
DISTINCT = ("How noise-cancelling headphones erase sound",
            "Microphones sample incoming sound and the speaker plays an inverted wave so pressure peaks and "
            "troughs cancel out.")


def main() -> int:
    conn = cog.connect()
    failures = []
    try:
        with conn.cursor() as cur:
            for i, (title, summary) in enumerate(HISTORY):
                eid = f"1999-01-0{i + 1}-ep90{i}-similarity-fixture"
                cur.execute("INSERT INTO episodes (id, slug, kind, status, folder_path) "
                            "VALUES (%s,'fixture','short','published',%s)", (eid, f"episodes/{eid}"))
                cur.execute("INSERT INTO topics (title, mechanism_summary, status, episode_id) "
                            "VALUES (%s,%s,'used',%s)", (title, summary, eid))
            # A dry-run topic identical to the near-duplicate must NOT count as channel history.
            cur.execute("INSERT INTO episodes (id, slug, kind, folder_path) VALUES "
                        "('1999-01-09-dry900-fixture','fixture','dry_run','episodes/x')")
            cur.execute("INSERT INTO topics (title, mechanism_summary, status, episode_id) "
                        "VALUES (%s,%s,'selected','1999-01-09-dry900-fixture')", DISTINCT)

            near = cog.similar_topics(cur, NEAR_DUPLICATE[0] + ". " + NEAR_DUPLICATE[1])
            para = cog.similar_topics(cur, PARAPHRASE[0] + ". " + PARAPHRASE[1])
            dist = cog.similar_topics(cur, DISTINCT[0] + ". " + DISTINCT[1])
            for label, rows in (("near-duplicate", near), ("paraphrase", para), ("distinct", dist)):
                print(f"{label}:")
                for r in rows:
                    print(f"  [{r['flag']}] {r['title']}  trgm={r['trgm']} fts={r['fts']}")
            top = near[0] if near else None
            if not top or top["title"] != HISTORY[1][0] or top["flag"] != "too_close":
                failures.append("near-duplicate was not flagged too_close against the gas-pump topic")
            if not para or para[0]["title"] != HISTORY[1][0] or para[0]["flag"] == "ok":
                failures.append("loose paraphrase of the gas-pump topic was not flagged for a manual read")
            if any(r["flag"] != "ok" for r in dist):
                failures.append("distinct topic was flagged")
            if any("noise" in r["title"].lower() for r in dist):
                failures.append("a dry_run topic leaked into channel history")
    finally:
        conn.rollback()
        conn.close()
    print("PASS" if not failures else "FAIL:\n  - " + "\n  - ".join(failures))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
