"""Unit tests for the atomic, locked Git-friendly JSON store (`cogandcode.core.store`) and clean episode IDs."""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import re
import time

import pytest

from cogandcode.cli import cog, thumb
from cogandcode.core import store


def test_atomic_write_and_stale_lock_recovery(tmp_path) -> None:
    target = tmp_path / "episodes" / "catalog.json"
    store.write_json_atomic(target, {"schema_version": 1, "episodes": []})
    assert target.read_text(encoding="utf-8").endswith("\n")
    assert not list(target.parent.glob("*.tmp"))

    lock_p = target.with_name(f".{target.name}.lock")
    lock_p.write_text("99999 0\n", encoding="ascii")
    old = time.time() - (store.STALE_LOCK_S + 5.0)
    os.utime(lock_p, (old, old))
    with store.file_lock(target, timeout_s=1.0):
        assert lock_p.exists()
    assert not lock_p.exists()


def test_lock_timeout_when_fresh_lock_held(tmp_path) -> None:
    target = tmp_path / "data.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    lock_p = target.with_name(f".{target.name}.lock")
    lock_p.write_text("12345 1\n", encoding="ascii")
    with pytest.raises(store.CogError, match="Timed out waiting for lock"):
        with store.file_lock(target, timeout_s=0.15):
            pass


def test_validate_catalog_rejects_duplicates_and_rebuild_preserves_archived(tmp_path) -> None:
    dup = {
        "schema_version": 1,
        "episodes": [
            {"id": "ep1", "pillar": "A", "status": "published"},
            {"id": "ep1", "pillar": "B", "status": "active"},
        ],
    }
    assert any("duplicate episode id" in e for e in store.validate_catalog(dup))

    archived_entry = {
        "id": "2026-12-09-ep001-next-short",
        "created_at": "2026-12-09",
        "kind": "short",
        "folder": "episodes/2026-12-09-ep001-next-short",
        "pillar": "A",
        "status": "published",
        "topic": "Project Habakkuk",
        "title": "Ice ship",
        "summary": "Pykrete carrier",
        "keywords": ["pykrete"],
        "concepts": ["composites"],
        "youtube_video_id": "CXWieqcIYZE",
        "youtube_url": "https://youtube.com/shorts/CXWieqcIYZE",
        "publish_at": "2026-12-09T16:00:00Z",
        "metrics_7d": None,
        "archived": True,
    }
    store.write_json_atomic(
        store.catalog_path(tmp_path),
        {"schema_version": 1, "updated_at": "2026-12-19T00:00:00Z", "episodes": [archived_entry]},
    )

    ep_dir = tmp_path / "episodes" / "2026-12-20-ep004"
    ep = {
        "schema_version": 1,
        "id": "2026-12-20-ep004",
        "kind": "short",
        "folder_path": "episodes/2026-12-20-ep004",
        "pillar": "A",
        "status": "active",
        "created_at": "2026-12-20T00:00:00Z",
        "topic": {"title": "Gas pump shut-off", "mechanism_summary": "Venturi vacuum trips diaphragm", "keywords": ["venturi"]},
    }
    store.save_episode(ep, ep_dir, tmp_path)

    store.write_json_atomic(
        store.catalog_path(tmp_path),
        {"schema_version": 1, "updated_at": "2026-12-19T00:00:00Z", "episodes": [archived_entry]},
    )
    rebuilt = store.rebuild_catalog(tmp_path)
    ids = [e["id"] for e in rebuilt["episodes"]]
    assert ids == ["2026-12-09-ep001-next-short", "2026-12-20-ep004"]
    assert rebuilt["episodes"][0].get("archived") is True


def test_real_catalog_valid_and_shorthand_lookup(root_dir) -> None:
    cat = store.load_catalog(root_dir)
    ids = [e["id"] for e in cat["episodes"]]
    assert "2026-12-09-ep001-next-short" in ids
    assert "2026-12-10-ep002-next-short" in ids
    assert "2026-12-13-ep003-next-short" in ids
    assert all(e.get("archived") for e in cat["episodes"][:3])

    # Shorthand code resolves archived ep003 cleanly without renaming archive folder
    ep3, ep3_dir = store.load_episode("ep003", root_dir)
    assert ep3["id"] == "2026-12-13-ep003-next-short"
    assert ep3_dir.name == "2026-12-13-ep003-next-short"

    # Duplicate detection catches archived ep001 topic
    hits = store.similar_topics(cat["episodes"], "WWII ice aircraft carrier made with wood pulp pykrete")
    assert hits and hits[0]["id"] == "2026-12-09-ep001-next-short"
    assert hits[0]["flag"] in ("too_close", "read_manually")


def test_clean_episode_id_creation_sequencing_and_title_stability(root_dir, tmp_path, monkeypatch) -> None:
    cat = store.load_catalog(root_dir)
    store.write_json_atomic(store.catalog_path(tmp_path), cat)
    monkeypatch.setattr(cog, "ROOT", tmp_path)

    def _new(kind: str = "short") -> dict:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            cog.cmd_episode_new(
                argparse.Namespace(json=True, kind=kind, prompt="test prompt", options=None, duration=None, pillar=None)
            )
        return json.loads(buf.getvalue())

    ep4 = _new("short")
    ep5 = _new("short")
    dry1 = _new("dry_run")
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}-ep004", ep4["id"])
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}-ep005", ep5["id"])
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}-dry001", dry1["id"])
    assert "slug" not in json.loads((tmp_path / ep4["folder"] / "episode.json").read_text(encoding="utf-8"))

    # Shorthand resolution finds ep004 and updating title/topic leaves folder & ID untouched
    loaded, ep4_dir = store.load_episode("ep004", tmp_path)
    assert loaded["id"] == ep4["id"]
    loaded["topic"] = {"title": "Gas pump shut-off", "mechanism_summary": "Venturi vacuum trips valve", "keywords": ["venturi"]}
    loaded["video"] = {"title": "Revised Packaging Title"}
    store.save_episode(loaded, ep4_dir, tmp_path)
    assert ep4_dir.exists() and ep4_dir.name == ep4["id"]

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cog.cmd_episode_list(argparse.Namespace(json=False, all=False))
    listed = buf.getvalue()
    assert ep4["id"] in listed and "Revised Packaging Title" in listed

    # thumb.other_thumbnails must exclude self even when called with shorthand 'ep004'
    monkeypatch.setattr(thumb, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(thumb, "episode_dir", lambda eid: ep4_dir)
    t4 = ep4_dir / "thumbnail" / "thumbnail.jpg"
    t5 = tmp_path / ep5["folder"] / "thumbnail" / "thumbnail.jpg"
    t4.parent.mkdir(parents=True, exist_ok=True)
    t5.parent.mkdir(parents=True, exist_ok=True)
    t4.write_bytes(b"a")
    t5.write_bytes(b"b")
    others = [p.resolve() for p in thumb.other_thumbnails("ep004")]
    assert t4.resolve() not in others and t5.resolve() in others
