"""Lightweight, atomic, file-locked Git-friendly JSON store replacing PostgreSQL.

Source of truth:
  - Per-episode details: episodes/<id>/episode.json, research/claims.json, assets.json, metrics.json
  - Channel-wide index:  episodes/catalog.json (rebuildable via `cog index rebuild`)
  - Channel config:      config/narrator.json (1 active English narrator), config/learnings.json
  - Zero external dependencies (Python stdlib only).
"""
from __future__ import annotations

import contextlib
import datetime as dt
import json
import os
import re
import time
from pathlib import Path
from typing import Any, Iterator

from .paths import repo_root

SCHEMA_VERSION = 1
STALE_LOCK_S = 60.0
VALID_KINDS = ("short", "trial", "dry_run")
VALID_STATUSES = ("active", "awaiting_gate", "paused", "scheduled", "published", "abandoned")
VALID_PILLARS = ("A", "B", "C", "D")
STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "did", "do", "does",
    "for", "from", "had", "has", "have", "how", "in", "into", "is", "it", "its", "made",
    "make", "more", "most", "no", "not", "of", "on", "one", "or", "out", "over", "so",
    "than", "that", "the", "their", "them", "then", "there", "these", "they", "this",
    "to", "up", "was", "were", "what", "when", "where", "which", "who", "why", "will",
    "with", "without", "work", "works", "you", "your",
})


class CogError(Exception):
    """Domain or CLI error in Cog & Code storage/workflow operations."""


# ------------------------------------------------------------------ paths
def catalog_path(root: Path | None = None) -> Path:
    return (root or repo_root()) / "episodes" / "catalog.json"


def config_dir(root: Path | None = None) -> Path:
    return (root or repo_root()) / "config"


def narrator_path(root: Path | None = None) -> Path:
    return config_dir(root) / "narrator.json"


def learnings_path(root: Path | None = None) -> Path:
    return config_dir(root) / "learnings.json"


def episode_manifest_path(ep_dir: Path) -> Path:
    return ep_dir / "episode.json"


def claims_path(ep_dir: Path) -> Path:
    return ep_dir / "research" / "claims.json"


def assets_manifest_path(ep_dir: Path) -> Path:
    return ep_dir / "assets.json"


def metrics_file_path(ep_dir: Path) -> Path:
    return ep_dir / "metrics.json"


def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ------------------------------------------------------------------ locking & atomic I/O
@contextlib.contextmanager
def file_lock(target: Path, timeout_s: float = 10.0) -> Iterator[None]:
    """Cross-process exclusive lockfile using O_CREAT | O_EXCL with stale-lock recovery."""
    target.parent.mkdir(parents=True, exist_ok=True)
    lock_p = target.with_name(f".{target.name}.lock")
    deadline = time.monotonic() + timeout_s
    fd: int | None = None
    while fd is None:
        try:
            fd = os.open(str(lock_p), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"{os.getpid()} {time.time():.3f}\n".encode("ascii"))
        except FileExistsError:
            try:
                age = time.time() - lock_p.stat().st_mtime
                if age > STALE_LOCK_S:
                    lock_p.unlink(missing_ok=True)
                    continue
            except OSError:
                continue
            if time.monotonic() >= deadline:
                raise CogError(f"Timed out waiting for lock {lock_p.name}; remove it if no cog process is running.")
            time.sleep(0.05)
    try:
        yield
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        lock_p.unlink(missing_ok=True)


def read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CogError(f"{path} contains invalid JSON: {exc}") from exc


def write_json_atomic(path: Path, data: Any) -> Path:
    """Write UTF-8 JSON atomically (temp file + fsync + os.replace) with clean Git-friendly formatting."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)
    return path


# ------------------------------------------------------------------ validation
def validate_episode_manifest(ep: dict) -> list[str]:
    errs: list[str] = []
    if not isinstance(ep, dict):
        return ["episode manifest must be a JSON object"]
    for key in ("id", "kind", "status", "folder_path"):
        if not ep.get(key):
            errs.append(f"missing required field '{key}'")
    if ep.get("kind") and ep["kind"] not in VALID_KINDS:
        errs.append(f"invalid kind '{ep['kind']}' (expected {', '.join(VALID_KINDS)})")
    if ep.get("status") and ep["status"] not in VALID_STATUSES:
        errs.append(f"invalid status '{ep['status']}'")
    if ep.get("pillar") is not None and ep["pillar"] not in VALID_PILLARS:
        errs.append(f"invalid pillar '{ep['pillar']}' (expected A-D or null)")
    return errs


def validate_catalog(cat: dict) -> list[str]:
    errs: list[str] = []
    if not isinstance(cat, dict):
        return ["catalog.json must be a JSON object"]
    eps = cat.get("episodes")
    if not isinstance(eps, list):
        return ["catalog.json 'episodes' must be a list"]
    seen: set[str] = set()
    for i, e in enumerate(eps):
        if not isinstance(e, dict) or not e.get("id"):
            errs.append(f"catalog entry #{i} missing 'id'")
            continue
        eid = str(e["id"])
        if eid in seen:
            errs.append(f"duplicate episode id '{eid}' in catalog.json")
        seen.add(eid)
        if e.get("pillar") is not None and e["pillar"] not in VALID_PILLARS:
            errs.append(f"{eid}: invalid pillar '{e['pillar']}'")
        if e.get("status") and e["status"] not in VALID_STATUSES:
            errs.append(f"{eid}: invalid status '{e['status']}'")
    return errs


# ------------------------------------------------------------------ catalog & manifest operations
def load_catalog(root: Path | None = None) -> dict:
    p = catalog_path(root)
    if not p.exists():
        return {"schema_version": SCHEMA_VERSION, "updated_at": utc_now_iso(), "episodes": []}
    cat = read_json(p)
    errs = validate_catalog(cat)
    if errs:
        raise CogError(f"Invalid {p.name}: " + "; ".join(errs))
    return cat


def project_catalog_entry(ep: dict) -> dict:
    """Build the slim Git-friendly summary row stored in episodes/catalog.json."""
    topic = ep.get("topic") if isinstance(ep.get("topic"), dict) else {}
    vid = ep.get("video") if isinstance(ep.get("video"), dict) else {}
    vis = ep.get("visual") if isinstance(ep.get("visual"), dict) else {}
    yid = vid.get("youtube_video_id") or ep.get("youtube_video_id")
    created_raw = str(ep.get("created_at") or "")
    entry: dict[str, Any] = {
        "id": ep["id"],
        "created_at": created_raw[:10] if len(created_raw) >= 10 else created_raw,
        "kind": ep.get("kind", "short"),
        "folder": ep.get("folder_path") or ep.get("folder") or f"episodes/{ep['id']}",
        "pillar": ep.get("pillar"),
        "status": ep.get("status", "active"),
        "topic": topic.get("title") or ep.get("topic_title"),
        "title": vid.get("title") or ep.get("title"),
        "summary": topic.get("mechanism_summary") or ep.get("summary") or "",
        "keywords": list(topic.get("keywords") or ep.get("keywords") or []),
        "concepts": list(topic.get("concepts") or ep.get("concepts") or []),
        "youtube_video_id": yid,
        "youtube_url": f"https://youtube.com/shorts/{yid}" if yid else None,
        "publish_at": vid.get("publish_at") or ep.get("publish_at"),
        "metrics_7d": ep.get("metrics_7d"),
    }
    if vis.get("direction_summary"):
        entry["visual_summary"] = vis["direction_summary"]
    if vis.get("keyframe_hashes"):
        entry["keyframe_hashes"] = list(vis["keyframe_hashes"])
    if ep.get("archived"):
        entry["archived"] = True
    return entry


_SHORT_ID_RE = re.compile(r"^(?:ep|t|dry)\d{3,}$")


def resolve_episode_id(eid: str, root: Path | None = None) -> str:
    """Resolve an exact episode ID or a unique shorthand code like 'ep003'/'ep004'/'dry001'."""
    base = root or repo_root()
    if episode_manifest_path(base / "episodes" / eid).is_file():
        return eid
    cat = load_catalog(base)
    if any(e["id"] == eid for e in cat["episodes"]):
        return eid
    if _SHORT_ID_RE.fullmatch(eid):
        rx = re.compile(rf"-{re.escape(eid)}(?:-|$)")
        matches = {e["id"] for e in cat["episodes"] if rx.search(e["id"])}
        ep_root = base / "episodes"
        if ep_root.is_dir():
            for child in ep_root.iterdir():
                if child.is_dir() and rx.search(child.name) and episode_manifest_path(child).is_file():
                    matches.add(child.name)
        if len(matches) == 1:
            return next(iter(matches))
        if len(matches) > 1:
            raise CogError(f"Ambiguous episode code '{eid}': {', '.join(sorted(matches))}")
    return eid


def load_episode(eid: str, root: Path | None = None) -> tuple[dict, Path]:
    base = root or repo_root()
    canonical = resolve_episode_id(eid, base)
    ep_dir = base / "episodes" / canonical
    mp = episode_manifest_path(ep_dir)
    if mp.is_file():
        ep = read_json(mp)
        errs = validate_episode_manifest(ep)
        if errs:
            raise CogError(f"Invalid {mp}: " + "; ".join(errs))
        return ep, ep_dir
    cat = load_catalog(base)
    row = next((e for e in cat["episodes"] if e["id"] == canonical), None)
    if row is not None:
        return row, base / row["folder"]
    raise CogError(f"No episode '{eid}'. List them with: cog episode list")


def save_episode(ep: dict, ep_dir: Path, root: Path | None = None) -> dict:
    """Persist episodes/<id>/episode.json and atomically sync its slim summary into episodes/catalog.json."""
    base = root or repo_root()
    ep["updated_at"] = utc_now_iso()
    errs = validate_episode_manifest(ep)
    if errs:
        raise CogError("Refusing invalid episode manifest: " + "; ".join(errs))
    mp = episode_manifest_path(ep_dir)
    with file_lock(mp):
        write_json_atomic(mp, ep)
    sync_catalog_entry(ep, base)
    return ep


def sync_catalog_entry(ep: dict, root: Path | None = None) -> dict:
    base = root or repo_root()
    cp = catalog_path(base)
    entry = project_catalog_entry(ep)
    with file_lock(cp):
        cat = load_catalog(base)
        eps = [e for e in cat["episodes"] if e["id"] != entry["id"]]
        eps.append(entry)
        eps.sort(key=lambda e: (str(e.get("created_at") or ""), str(e["id"])))
        cat["schema_version"] = SCHEMA_VERSION
        cat["updated_at"] = utc_now_iso()
        cat["episodes"] = eps
        write_json_atomic(cp, cat)
    return entry


def remove_catalog_entry(eid: str, root: Path | None = None) -> bool:
    base = root or repo_root()
    cp = catalog_path(base)
    with file_lock(cp):
        cat = load_catalog(base)
        before = len(cat["episodes"])
        cat["episodes"] = [e for e in cat["episodes"] if e["id"] != eid]
        if len(cat["episodes"]) == before:
            return False
        cat["updated_at"] = utc_now_iso()
        write_json_atomic(cp, cat)
    return True


def rebuild_catalog(root: Path | None = None) -> dict:
    """Rebuild episodes/catalog.json from all episodes/*/episode.json while keeping archived entries."""
    base = root or repo_root()
    cp = catalog_path(base)
    ep_root = base / "episodes"
    with file_lock(cp):
        existing = load_catalog(base) if cp.exists() else {"episodes": []}
        archived_by_id = {e["id"]: e for e in existing.get("episodes", []) if e.get("archived")}
        entries_by_id: dict[str, dict] = {}
        if ep_root.is_dir():
            for child in sorted(ep_root.iterdir()):
                if not child.is_dir():
                    continue
                mp = episode_manifest_path(child)
                if mp.is_file():
                    ep = read_json(mp)
                    errs = validate_episode_manifest(ep)
                    if errs:
                        raise CogError(f"{mp}: " + "; ".join(errs))
                    entries_by_id[ep["id"]] = project_catalog_entry(ep)
        for eid, arch in archived_by_id.items():
            entries_by_id.setdefault(eid, arch)
        eps = sorted(entries_by_id.values(), key=lambda e: (str(e.get("created_at") or ""), str(e["id"])))
        cat = {"schema_version": SCHEMA_VERSION, "updated_at": utc_now_iso(), "episodes": eps}
        errs = validate_catalog(cat)
        if errs:
            raise CogError("Catalog rebuild failed validation: " + "; ".join(errs))
        write_json_atomic(cp, cat)
    return cat


# ------------------------------------------------------------------ narrator & learnings config
def load_narrator(root: Path | None = None) -> dict | None:
    p = narrator_path(root)
    if not p.is_file():
        return None
    data = read_json(p)
    return data if isinstance(data, dict) else None


def save_narrator(data: dict, root: Path | None = None) -> Path:
    p = narrator_path(root)
    with file_lock(p):
        return write_json_atomic(p, data)


def load_learnings(root: Path | None = None) -> list[dict]:
    p = learnings_path(root)
    if not p.is_file():
        return []
    data = read_json(p)
    return list(data) if isinstance(data, list) else []


def save_learnings(items: list[dict], root: Path | None = None) -> Path:
    p = learnings_path(root)
    with file_lock(p):
        return write_json_atomic(p, items)


# ------------------------------------------------------------------ pure-Python similarity (duplicate detection)
def _norm_words(text: str) -> set[str]:
    out: set[str] = set()
    for tok in re.findall(r"[a-z0-9]+", (text or "").lower()):
        if len(tok) <= 1 or tok in STOPWORDS:
            continue
        stem = tok
        for suf in ("ization", "ation", "ment", "ness", "ing", "ers", "ies", "es", "ed", "s"):
            if len(stem) > len(suf) + 2 and stem.endswith(suf):
                stem = stem[: -len(suf)]
                break
        out.add(stem)
    return out


def _trigrams(text: str) -> set[str]:
    clean = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", (text or "").lower())).strip()
    if len(clean) < 3:
        return {clean} if clean else set()
    return {clean[i : i + 3] for i in range(len(clean) - 2)}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def similar_topics(
    episodes: list[dict],
    query: str,
    exclude_episode: str | None = None,
    limit: int = 8,
) -> list[dict]:
    """Compare candidate text against the last 60 real Shorts (dry runs & abandoned excluded)."""
    q_trgm = _trigrams(query)
    q_tok = _norm_words(query)
    recent = [
        e for e in episodes
        if e.get("kind", "short") == "short"
        and e.get("status") != "abandoned"
        and e.get("id") != exclude_episode
        and (e.get("topic") or e.get("title") or e.get("summary"))
    ]
    recent = sorted(recent, key=lambda e: str(e.get("created_at") or ""), reverse=True)[:60]
    scored: list[dict] = []
    for e in recent:
        title_s = str(e.get("title") or e.get("topic") or "")
        topic_s = str(e.get("topic") or "")
        summary_s = str(e.get("summary") or "")
        kw_list = list(e.get("keywords") or []) + list(e.get("concepts") or [])
        trgm = max(
            _jaccard(q_trgm, _trigrams(f"{topic_s} {title_s}".strip())),
            _jaccard(q_trgm, _trigrams(summary_s)),
        )
        doc_tok = _norm_words(f"{topic_s} {title_s} {summary_s} {' '.join(kw_list)}")
        kw_tok = _norm_words(" ".join(kw_list))
        tok_sim = _jaccard(q_tok, doc_tok)
        kw_hits = len(q_tok & kw_tok)
        flag = (
            "too_close"
            if (trgm >= 0.40 or tok_sim >= 0.42 or kw_hits >= 3)
            else ("read_manually" if (trgm >= 0.20 or tok_sim >= 0.18 or kw_hits >= 2) else "ok")
        )
        scored.append({
            "id": e["id"],
            "title": e.get("title") or e.get("topic"),
            "topic": e.get("topic"),
            "status": e.get("status"),
            "trgm": round(trgm, 3),
            "fts": round(tok_sim, 3),
            "keyword_hits": kw_hits,
            "flag": flag,
        })
    scored.sort(key=lambda r: (r["trgm"], r["fts"], r["keyword_hits"]), reverse=True)
    return scored[:limit]
