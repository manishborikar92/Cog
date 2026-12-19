"""Single narrator config workflow: `cog voice add` stores exactly one active narrator in config/narrator.json."""
from __future__ import annotations

import argparse
import contextlib
import io

import pytest

from cogandcode.cli import cog
from cogandcode.core.store import CogError, load_narrator


def test_only_one_narrator_stays_active(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(cog, "ROOT", tmp_path)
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
        reason="initial",
    )
    with contextlib.redirect_stdout(io.StringIO()):
        for name in ("Fixture Narrator A", "Fixture Narrator B"):
            cog.cmd_voice(argparse.Namespace(**base, action="add", role="narrator", name=name, voice_id=f"fixture-{name[-1]}"))

    with pytest.raises(CogError, match="narrator"):
        cog.cmd_voice(argparse.Namespace(**base, action="add", role="character", name="Bad Role", voice_id="fixture-S"))

    narrator = load_narrator(tmp_path)
    assert narrator is not None
    assert narrator["name"] == "Fixture Narrator B"
    assert narrator["elevenlabs_voice_id"] == "fixture-B"
    assert narrator["active"] is True
