"""Preflight's narrator check: the active narrator voice (and its dictionary) must exist on the current account."""
from __future__ import annotations

from cogandcode.cli.conductor import narrator_problems


def _api(known: set[str]):
    def get(path: str) -> dict:
        if path.rsplit("/", 1)[-1] not in known:
            raise RuntimeError("ElevenLabs API error (HTTP 404 / voice_not_found)")
        return {}
    return get


VOICES = [
    {"role": "narrator", "name": "Old", "elevenlabs_voice_id": "old1", "active": False},
    {"role": "narrator", "name": "Archel", "elevenlabs_voice_id": "arch1", "dictionary_id": None, "active": True},
]


def test_active_narrator_found() -> None:
    assert narrator_problems(VOICES, _api({"arch1"})) == []


def test_account_without_the_voice_fails_with_a_fix() -> None:
    problems = narrator_problems(VOICES, _api({"old1"}))
    assert len(problems) == 1 and "Archel" in problems[0] and "not on this ElevenLabs account" in problems[0]


def test_missing_dictionary_and_no_narrator() -> None:
    v = [dict(VOICES[1], dictionary_id="d9:v1")]
    assert "pronunciation dictionary d9" in narrator_problems(v, _api({"arch1"}))[0]
    assert "no active narrator" in narrator_problems(VOICES[:1], _api(set()))[0]
