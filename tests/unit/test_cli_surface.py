"""The YouTube and ElevenLabs CLIs keep their full command surface (owner, 2026-12-10: simplification applies to the
video-creation workflow, not to these tools), plus the read-only additions: search and retention."""
from __future__ import annotations

import argparse
import datetime as dt

from cogandcode.cli import elevenlabs, yt


def _commands(parser: argparse.ArgumentParser, prefix: str = "") -> set[str]:
    out = set()
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            for name, sub in action.choices.items():
                full = f"{prefix} {name}".strip()
                inner = _commands(sub, full)
                out |= inner or {full}
    return out


def test_cog_yt_keeps_every_command() -> None:
    have = _commands(yt.build_parser())
    want = {
        "auth login", "auth status", "auth revoke", "channel info", "channel update",
        "videos list", "videos search", "videos get", "videos upload", "videos update", "videos schedule",
        "videos thumbnail", "videos caption", "videos delete",
        "playlists list", "playlists create", "playlists update", "playlists delete", "playlists items",
        "playlists add-video", "playlists remove-video",
        "analytics summary", "analytics videos", "analytics retention", "analytics countries",
    }
    assert want <= have, f"missing: {sorted(want - have)}"


def test_cog_voice_keeps_every_command() -> None:
    have = _commands(elevenlabs.build_parser())
    want = {
        "auth set-key", "auth status", "auth clear", "account status", "models list", "voices list",
        "voices design", "voices save-design", "cast", "preflight", "generate", "history list", "history download",
        "dict list", "dict create", "dict add-rules",
    }
    assert want <= have, f"missing: {sorted(want - have)}"


def test_destructive_commands_still_need_yes() -> None:
    p = yt.build_parser()
    for argv in (["videos", "delete", "abc"], ["playlists", "delete", "abc"]):
        args = p.parse_args(argv)
        assert getattr(args, "yes", False) is False   # without --yes the handler asks for confirmation first


def test_search_helpers() -> None:
    assert yt.iso_duration_s("PT1M5S") == 65 and yt.iso_duration_s("PT45S") == 45 and yt.iso_duration_s("x") is None
    now = dt.datetime(2026, 12, 10, tzinfo=dt.timezone.utc)
    items = [
        {"id": "a", "snippet": {"publishedAt": "2026-12-01T00:00:00Z"}, "statistics": {"viewCount": "900000"},
         "contentDetails": {"duration": "PT50S"}},
        {"id": "b", "snippet": {"publishedAt": "2026-11-10T00:00:00Z"}, "statistics": {"viewCount": "1500000"},
         "contentDetails": {"duration": "PT58S"}},
        {"id": "c", "snippet": {"publishedAt": "2026-12-05T00:00:00Z"}, "statistics": {"viewCount": "5"},
         "contentDetails": {"duration": "PT8M"}},
    ]
    rows = yt.search_rows(items, now, 180)
    assert [r["id"] for r in rows] == ["a", "b"]                # sorted by views/day; the 8-minute video dropped
    assert rows[0]["views_per_day"] == 100000 and rows[0]["url"].endswith("/shorts/a")
    assert len(yt.search_rows(items, now, None)) == 3           # --any-length keeps everything


def test_env_local_load_and_upsert(tmp_path, monkeypatch) -> None:
    import os
    from cogandcode.core.env import load_env, upsert_env_var

    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    monkeypatch.delenv("YT_TOKEN_JSON", raising=False)
    upsert_env_var("ELEVENLABS_API_KEY", "test-key-1", root=tmp_path)
    upsert_env_var("YT_TOKEN_JSON", '{"token":"abc","refresh_token":"xyz"}', root=tmp_path)
    os.environ.pop("ELEVENLABS_API_KEY", None)
    os.environ.pop("YT_TOKEN_JSON", None)

    load_env(root=tmp_path)
    assert os.environ["ELEVENLABS_API_KEY"] == "test-key-1"
    assert os.environ["YT_TOKEN_JSON"] == '{"token":"abc","refresh_token":"xyz"}'

    upsert_env_var("ELEVENLABS_API_KEY", None, root=tmp_path)
    assert "ELEVENLABS_API_KEY" not in os.environ
    assert "ELEVENLABS_API_KEY=" not in (tmp_path / ".env.local").read_text(encoding="utf-8")
