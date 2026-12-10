"""Voices table workflow: `cog voice add` keeps exactly one active narrator."""
from __future__ import annotations

import argparse
import contextlib
import io

import pytest

from cogandcode.cli import cog


class _NoCommit:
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


@pytest.mark.db
def test_only_one_narrator_stays_active(db_conn, monkeypatch) -> None:
    monkeypatch.setattr(cog, "connect", lambda: _NoCommit(db_conn))
    base = dict(
        json=True,
        model="eleven_v4",
        settings=None,
        dictionary=None,
        episode=None,
        voice_db_id=None,
        characters=None,
        credits=None,
        lock_hash=None,
        reason=None,
    )
    with contextlib.redirect_stdout(io.StringIO()):
        for name in ("Fixture Narrator A", "Fixture Narrator B"):
            cog.cmd_voice(argparse.Namespace(**base, action="add", role="narrator", name=name, voice_id=f"fixture-{name[-1]}"))
        cog.cmd_voice(argparse.Namespace(**base, action="add", role="character", name="Fixture Strip", voice_id="fixture-S"))

    with db_conn.cursor() as cur:
        cur.execute("SELECT name FROM voices WHERE role='narrator' AND active")
        active = [r["name"] for r in cur.fetchall()]
        cur.execute("SELECT count(*) AS n FROM voices WHERE role='character' AND active")
        chars = cur.fetchone()["n"]

    assert active == ["Fixture Narrator B"]
    assert chars >= 1
