r"""Voices table workflow: `cog voice add` keeps exactly one active narrator. Rolled back (nothing persists).
    .venv\Scripts\python.exe tests\test_voice_table.py
"""
from __future__ import annotations

import argparse
import contextlib
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import cog  # noqa: E402


class _NoCommit:
    """Wraps the real connection: commit() is a no-op and the context exit never commits."""

    def __init__(self, conn):
        self.c = conn

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def cursor(self):
        return self.c.cursor()

    def commit(self):
        pass


def main() -> int:
    conn = cog.connect()
    real = cog.connect
    cog.connect = lambda: _NoCommit(conn)
    fails = []
    try:
        base = dict(json=True, model="eleven_v4", settings=None, dictionary=None, episode=None, voice_db_id=None,
                    characters=None, credits=None, lock_hash=None, reason=None)
        with contextlib.redirect_stdout(io.StringIO()):
            for name in ("Fixture Cog A", "Fixture Cog B"):
                cog.cmd_voice(argparse.Namespace(**base, action="add", role="narrator", name=name,
                                                 voice_id=f"fixture-{name[-1]}"))
            cog.cmd_voice(argparse.Namespace(**base, action="add", role="character", name="Fixture Strip",
                                             voice_id="fixture-S"))
        with conn.cursor() as cur:
            cur.execute("SELECT name FROM voices WHERE role='narrator' AND active")
            active = [r["name"] for r in cur.fetchall()]
            cur.execute("SELECT count(*) AS n FROM voices WHERE role='character' AND active")
            chars = cur.fetchone()["n"]
        if active != ["Fixture Cog B"]:
            fails.append(f"active narrators {active}, want only the newest")
        if chars < 1:
            fails.append("character voice was not added as active")
    finally:
        conn.rollback()
        conn.close()
        cog.connect = real
    for f in fails:
        print("FAIL:", f)
    if not fails:
        print("PASS: adding a narrator deactivates the previous one; characters stay active")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
