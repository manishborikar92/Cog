"""Unit tests for the atomic, locked Git-friendly JSON store (`cogandcode.core.store`)."""
from __future__ import annotations

import json
import os
import time

import pytest

from cogandcode.cli import cog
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

    ep_dir = tmp_path / "episodes" / "2026-12-20-ep004-venturi"
    ep = {
        "schema_version": 1,
        "id": "2026-12-20-ep004-venturi",
        "slug": "venturi",
        "kind": "short",
        "folder_path": "episodes/2026-12-20-ep004-venturi",
        "pillar": "A",
        "status": "active",
        "created_at": "2026-12-20T00:00:00Z",
        "topic": {"title": "Gas pump shut-off", "mechanism_summary": "Venturi vacuum trips diaphragm", "keywords": ["venturi"]},
    }
    store.save_episode(ep, ep_dir, tmp_path)

    # Corrupt/truncate catalog entry, then rebuild
    store.write_json_atomic(
        store.catalog_path(tmp_path),
        {"schema_version": 1, "updated_at": "2026-12-19T00:00:00Z", "episodes": [archived_entry]},
    )
    rebuilt = store.rebuild_catalog(tmp_path)
    ids = [e["id"] for e in rebuilt["episodes"]]
    assert ids == ["2026-12-09-ep001-next-short", "2026-12-20-ep004-venturi"]
    assert rebuilt["episodes"][0].get("archived") is True


def test_real_catalog_valid_and_next_episode_is_ep004(root_dir, tmp_path, monkeypatch) -> None:
    cat = store.load_catalog(root_dir)
    ids = [e["id"] for e in cat["episodes"]]
    assert "2026-12-09-ep001-next-short" in ids
    assert "2026-12-10-ep002-next-short" in ids
    assert "2026-12-13-ep003-next-short" in ids
    assert all(e.get("archived") for e in cat["episodes"][:3])

    # Confirm next Short created after seeded ep001-ep003 gets ep004
    store.write_json_atomic(store.catalog_path(tmp_path), cat)
    monkeypatch.setattr(cog, "ROOT", tmp_path)
    assert cog._next_episode_number("short") == 4

    # Verify duplicate detection catches archived ep001 topic
    hits = store.similar_topics(cat["episodes"], "WWII ice aircraft carrier made with wood pulp pykrete")
    assert hits and hits[0]["id"] == "2026-12-09-ep001-next-short"
    assert hits[0]["flag"] in ("too_close", "read_manually")
    assert json.loads(store.catalog_path(tmp_path).read_text(encoding="utf-8"))["schema_version"] == 1
