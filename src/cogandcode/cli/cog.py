#!/usr/bin/env python3
"""cog — the Cog & Code episode, manifest, and catalog manager.

Stores channel history in the Git-tracked JSON index `episodes/catalog.json` and per-episode
details in `episodes/<id>/{episode.json,research/claims.json,assets.json,metrics.json,...}`.
Channel narrator and learnings live in `config/{narrator.json,learnings.json}`.
Zero external database dependencies; atomic writes + cross-process lockfiles live in `core/store.py`.

Run from the repo root with the project venv:
    .venv\\Scripts\\cog.exe <group> <command> [options]
    .venv\\Scripts\\python.exe -m cogandcode.cli.cog <group> <command> [options]
Add --json for machine-readable output. See docs/reference/cog-cli.md for every command.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from cogandcode.core.env import load_env
from cogandcode.core.episodes import (
    CLAUDE_ONLY,
    GATES,
    PUBLISH_STAGE,
    RETRO_STAGE,
    STAGE_NAMES,
    STAGES,
    THUMBNAIL_DIR,
    episode_readme,
)
from cogandcode.core.paths import repo_root
from cogandcode.core.store import (
    SCHEMA_VERSION,
    CogError,
    assets_manifest_path,
    catalog_path,
    claims_path,
    config_dir,
    episode_manifest_path,
    file_lock,
    learnings_path,
    load_catalog,
    load_episode,
    load_learnings,
    load_narrator,
    metrics_file_path,
    narrator_path,
    project_catalog_entry,
    read_json,
    rebuild_catalog,
    remove_catalog_entry,
    save_episode,
    save_learnings,
    save_narrator,
    similar_topics as store_similar_topics,
    utc_now_iso,
    validate_catalog,
    validate_episode_manifest,
    write_json_atomic,
)

ROOT = repo_root()
IST = dt.timezone(dt.timedelta(hours=5, minutes=30), "IST")

load_env(ROOT)

# Gate required before internal step N starts (final_approval is also checked before upload)
GATE_BEFORE_STAGE = {2: "topic_pick", 3: "script_lock", 4: "audio_listen", 6: "final_approval"}
RUBRIC = {
    "story": 20,
    "clarity": 20,
    "curiosity": 15,
    "spectacle": 10,
    "demand": 10,
    "visual": 10,
    "evidence": 5,
    "originality": 5,
    "feasibility": 3,
    "policy": 2,
}
PILLAR_TARGET = {"A": 0.40, "B": 0.25, "C": 0.20, "D": 0.15}
DEFAULT_NARRATOR = {
    "role": "narrator",
    "name": "",
    "elevenlabs_voice_id": "",
    "model": "eleven_v4",
    "settings": {"stability": 0.48, "similarity_boost": 0.8},
    "dictionary_id": None,
    "active": False,
}


def now_ist() -> dt.datetime:
    return dt.datetime.now(IST)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def jdefault(o):
    if isinstance(o, (dt.datetime, dt.date)):
        return o.isoformat()
    return str(o)


def out(args, data, text: str | None = None) -> None:
    if args.json:
        print(json.dumps(data, default=jdefault, indent=1, ensure_ascii=False))
    else:
        print(text if text is not None else json.dumps(data, default=jdefault, indent=1, ensure_ascii=False))


def episode_dir(ep: dict) -> Path:
    fp = Path(ep.get("folder_path") or ep.get("folder") or f"episodes/{ep['id']}")
    return fp if fp.is_absolute() else ROOT / fp


def _parse_iso(val: str | None) -> dt.datetime | None:
    if not val:
        return None
    s = str(val).strip()
    if len(s) == 10 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        s += "T00:00:00+00:00"
    elif s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=dt.timezone.utc)


def _parse_str_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    text = raw.strip()
    if text.startswith("["):
        vals = json.loads(text)
        return [str(v).strip() for v in vals if str(v).strip()]
    return [part.strip() for part in text.split(",") if part.strip()]


def _ensure_gates(ep: dict) -> dict[str, dict]:
    gates = ep.get("gates")
    if not isinstance(gates, dict):
        gates = {}
        ep["gates"] = gates
    for g in GATES:
        gates.setdefault(
            g,
            {
                "gate": g,
                "mode": "auto" if g == "topic_pick" else "pause",
                "status": "pending",
                "decided_by": None,
                "decided_at": None,
                "note": None,
                "script_hash": None,
            },
        )
    return gates


def _gates_list(ep: dict) -> list[dict]:
    gates = _ensure_gates(ep)
    return [dict(gates[g], gate=g) for g in GATES]


def _topics_path(ep_dir: Path) -> Path:
    return ep_dir / STAGES[1] / "topics.json"


def _backlog_topics_path() -> Path:
    return config_dir(ROOT) / "topic_backlog.json"


def _shared_assets_path() -> Path:
    return config_dir(ROOT) / "assets.json"


def _voice_generations_path(ep_dir: Path) -> Path:
    return ep_dir / STAGES[3] / "voice" / "generations.json"


def _qa_history_path(ep_dir: Path) -> Path:
    return ep_dir / STAGES[5] / "history.json"


def _load_list(path: Path) -> list[dict]:
    data = read_json(path, default=[])
    if not isinstance(data, list):
        raise CogError(f"{path} must be a JSON list")
    return data


def _append_list(path: Path, item: dict) -> dict:
    with file_lock(path):
        items = _load_list(path)
        items.append(item)
        write_json_atomic(path, items)
    return item


def _next_id(items: list[dict], key: str = "id") -> int:
    return max((int(x.get(key) or 0) for x in items), default=0) + 1


def _require_writable_episode(eid: str) -> tuple[dict, Path]:
    ep, d = load_episode(eid, ROOT)
    if ep.get("archived"):
        raise CogError(f"{eid} is a read-only archive entry (folder left untouched).")
    if not episode_manifest_path(d).is_file():
        raise CogError(f"{eid} has no episode.json manifest at {episode_manifest_path(d)}.")
    return ep, d


def _load_claims(d: Path) -> list[dict]:
    return _load_list(claims_path(d))


def _load_assets(d: Path | None) -> list[dict]:
    return _load_list(assets_manifest_path(d) if d else _shared_assets_path())


def _load_qa_history(d: Path) -> list[dict]:
    return _load_list(_qa_history_path(d))


def _load_voice_generations(d: Path) -> list[dict]:
    return _load_list(_voice_generations_path(d))


def _all_topic_files() -> list[tuple[Path, str | None]]:
    files: list[tuple[Path, str | None]] = [(_backlog_topics_path(), None)]
    ep_root = ROOT / "episodes"
    if ep_root.is_dir():
        for child in sorted(ep_root.iterdir()):
            if child.is_dir():
                tp = _topics_path(child)
                if tp.is_file():
                    files.append((tp, child.name))
    return files


def _global_next_topic_id() -> int:
    mx = 0
    for tp, _ in _all_topic_files():
        for t in _load_list(tp):
            mx = max(mx, int(t.get("id") or 0))
    return mx + 1


def _find_topic(topic_id: int, episode: str | None = None) -> tuple[Path, list[dict], int, str | None]:
    targets = [(_topics_path(load_episode(episode, ROOT)[1]), episode)] if episode else _all_topic_files()
    for tp, eid in targets:
        if not tp.is_file():
            continue
        items = _load_list(tp)
        for i, t in enumerate(items):
            if int(t.get("id") or -1) == topic_id:
                return tp, items, i, eid
    raise CogError(f"no topic {topic_id}" + (f" in {episode}" if episode else ""))


def _narrator_rows() -> list[dict]:
    n = load_narrator(ROOT)
    if not n or not (n.get("elevenlabs_voice_id") or n.get("name")):
        return []
    return [dict(n, id=1)]


def _update_catalog_metrics(eid: str, summary_7d: dict) -> None:
    cp = catalog_path(ROOT)
    with file_lock(cp):
        cat = load_catalog(ROOT)
        found = False
        for row in cat["episodes"]:
            if row["id"] == eid:
                row["metrics_7d"] = summary_7d
                found = True
                break
        if found:
            cat["updated_at"] = utc_now_iso()
            write_json_atomic(cp, cat)


# ============================================================================ index (replaces db)
def cmd_index_rebuild(args):
    cat = rebuild_catalog(ROOT)
    archived = sum(1 for e in cat["episodes"] if e.get("archived"))
    out(
        args,
        {"path": str(catalog_path(ROOT)), "total": len(cat["episodes"]), "archived": archived},
        f"rebuilt {catalog_path(ROOT)}: {len(cat['episodes'])} episode(s) ({archived} archived)",
    )


def cmd_index_check(args):
    errors: list[str] = []
    cp = catalog_path(ROOT)
    if not cp.is_file():
        errors.append("missing episodes/catalog.json (run cog index rebuild)")
        cat = {"episodes": []}
    else:
        try:
            cat = read_json(cp)
            errors.extend(validate_catalog(cat))
        except CogError as exc:
            errors.append(str(exc))
            cat = {"episodes": []}

    by_id = {e["id"]: e for e in cat.get("episodes", []) if isinstance(e, dict) and e.get("id")}
    ep_root = ROOT / "episodes"
    manifests = 0
    if ep_root.is_dir():
        for child in sorted(ep_root.iterdir()):
            if not child.is_dir():
                continue
            mp = episode_manifest_path(child)
            if mp.is_file():
                manifests += 1
                try:
                    ep = read_json(mp)
                    errs = validate_episode_manifest(ep)
                    errors.extend(f"{mp.relative_to(ROOT)}: {m}" for m in errs)
                    if not errs:
                        expected = project_catalog_entry(ep)
                        if by_id.get(ep["id"]) != expected:
                            errors.append(f"catalog drift for {ep['id']} (run cog index rebuild)")
                except CogError as exc:
                    errors.append(str(exc))

    np_ = narrator_path(ROOT)
    if np_.is_file():
        try:
            n = read_json(np_)
            if not isinstance(n, dict) or n.get("role", "narrator") != "narrator":
                errors.append("config/narrator.json must be a single narrator object")
        except CogError as exc:
            errors.append(str(exc))
    else:
        errors.append("missing config/narrator.json")

    lp = learnings_path(ROOT)
    if lp.is_file():
        try:
            items = read_json(lp)
            if not isinstance(items, list):
                errors.append("config/learnings.json must be a JSON list")
        except CogError as exc:
            errors.append(str(exc))
    else:
        errors.append("missing config/learnings.json")

    ok = not errors
    data = {"ok": ok, "catalog_entries": len(by_id), "manifests": manifests, "errors": errors}
    text = f"index check: {'PASS' if ok else 'FAIL'} ({len(by_id)} catalog entries, {manifests} manifests)" + (
        "" if ok else "\n  - " + "\n  - ".join(errors)
    )
    out(args, data, text)
    if not ok:
        sys.exit(1)


# ============================================================================ preflight
def cmd_preflight(args):
    load_env(ROOT)
    checks = {}

    def run(name, argv, ok=lambda p: p.returncode == 0, show=lambda p: (p.stdout or p.stderr).strip()[:120]):
        try:
            p = subprocess.run(argv, capture_output=True, text=True, timeout=60)
            checks[name] = {"ok": ok(p), "detail": show(p)}
        except (OSError, subprocess.TimeoutExpired) as e:
            checks[name] = {"ok": False, "detail": str(e)}

    try:
        cat = load_catalog(ROOT)
        cp_ok = catalog_path(ROOT).is_file()
        checks["catalog"] = {
            "ok": cp_ok,
            "detail": f"episodes/catalog.json ({len(cat['episodes'])} episodes)"
            if cp_ok
            else "missing episodes/catalog.json (run cog index rebuild)",
        }
    except CogError as exc:
        checks["catalog"] = {"ok": False, "detail": str(exc)[:120]}

    try:
        nar = load_narrator(ROOT)
        has_vid = bool(nar and nar.get("active") and nar.get("elevenlabs_voice_id"))
        checks["config_narrator"] = {
            "ok": nar is not None,
            "detail": f"active voice '{nar.get('name') or nar.get('elevenlabs_voice_id')}'"
            if has_vid
            else "placeholder ready (set voice via `cog voice add --role narrator ...`)",
        }
    except CogError as exc:
        checks["config_narrator"] = {"ok": False, "detail": str(exc)[:120]}

    try:
        lr = load_learnings(ROOT)
        checks["config_learnings"] = {"ok": True, "detail": f"config/learnings.json ({len(lr)} items)"}
    except CogError as exc:
        checks["config_learnings"] = {"ok": False, "detail": str(exc)[:120]}

    run(
        "ffmpeg",
        ["ffmpeg", "-hide_banner", "-buildconf"],
        ok=lambda p: "libx264" in p.stdout,
        show=lambda p: "libx264 " + ("yes" if "libx264" in p.stdout else "MISSING"),
    )
    run("node", ["node", "--version"])
    run("agy", ["agy", "--version"], ok=lambda p: p.returncode == 0)
    run(
        "agy_models",
        ["agy", "models"],
        ok=lambda p: bool(p.stdout.strip()),
        show=lambda p: (p.stdout.strip().splitlines() or ["(no models listed — see SETUP.md, Antigravity)"])[0],
    )
    raw_tok = os.environ.get("YT_TOKEN_JSON", "").strip()
    if raw_tok:
        try:
            tok_data = json.loads(raw_tok)
            exp = tok_data.get("expiry")
            has_refresh = bool(tok_data.get("refresh_token"))
            checks["youtube_token"] = {
                "ok": bool(tok_data.get("token") or has_refresh),
                "detail": f"YT_TOKEN_JSON configured in .env.local (expiry {exp or 'unknown'})",
            }
        except json.JSONDecodeError:
            checks["youtube_token"] = {"ok": False, "detail": "YT_TOKEN_JSON in .env.local is invalid JSON"}
    else:
        checks["youtube_token"] = {"ok": False, "detail": "YT_TOKEN_JSON not set in .env.local (run cog-yt auth login)"}
    sk = ROOT / ".claude" / "skills"
    checks["skills_junction"] = {
        "ok": sk.exists() and (sk / "producer" / "SKILL.md").is_file(),
        "detail": str(sk.resolve()) if sk.exists() else "missing: run cmd /c mklink /J .claude\\skills .agents\\skills",
    }
    required = ["catalog", "ffmpeg", "node"]
    ok = all(checks.get(k, {}).get("ok") for k in required)
    if args.json:
        out(args, {"ok": ok, "checks": checks})
    else:
        for k, v in checks.items():
            flag = "ok " if v["ok"] else ("WARN" if k not in required else "FAIL")
            print(f"[{flag}] {k}: {v['detail']}")
        print("preflight:", "PASS" if ok else "FAIL (the producer stops here)")
    if not ok:
        sys.exit(1)


# ============================================================================ episodes
def _next_episode_number(kind: str) -> int:
    prefix = {"short": "ep", "trial": "t", "dry_run": "dry"}[kind]
    rx = re.compile(rf"-{prefix}(\d+)(?:-|$)")
    cat = load_catalog(ROOT)
    nums = [int(m.group(1)) for e in cat["episodes"] if e.get("kind") == kind and (m := rx.search(e["id"]))]
    count_same = sum(1 for e in cat["episodes"] if e.get("kind") == kind)
    return max(max(nums, default=0), count_same) + 1


def cmd_episode_new(args):
    today = now_ist().date()
    prefix = {"short": "ep", "trial": "t", "dry_run": "dry"}[args.kind]
    n = _next_episode_number(args.kind)
    eid = f"{today.isoformat()}-{prefix}{n:03d}"
    folder = Path("episodes") / eid
    d = ROOT / folder
    opts = json.loads(args.options) if args.options else {}
    modes = {
        "topic_pick": "pause" if opts.get("pick_topic") else "auto",
        "script_lock": "auto" if opts.get("no_review") else "pause",
        "audio_listen": "auto" if (opts.get("no_review") or opts.get("wordless")) else "pause",
        "final_approval": "auto" if opts.get("no_review") else "pause",
    }
    modes.update({g: m for g, m in (opts.get("gates") or {}).items() if g in modes and m in ("auto", "pause")})
    now = utc_now_iso()
    ep = {
        "schema_version": SCHEMA_VERSION,
        "id": eid,
        "kind": args.kind,
        "folder_path": folder.as_posix(),
        "prompt": args.prompt,
        "options": opts,
        "duration_target_s": args.duration,
        "pillar": args.pillar,
        "status": "active",
        "current_stage": 1,
        "created_at": now,
        "updated_at": now,
        "gates": {
            g: {
                "gate": g,
                "mode": modes[g],
                "status": "pending",
                "decided_by": None,
                "decided_at": None,
                "note": None,
                "script_hash": None,
            }
            for g in GATES
        },
        "stage_runs": [],
        "topic": None,
        "visual": None,
        "video": None,
        "retro_due": {},
        "metrics_7d": None,
    }
    for s in (*STAGES.values(), THUMBNAIL_DIR, "render"):
        (d / s).mkdir(parents=True, exist_ok=True)
    (d / "README.md").write_text(episode_readme(eid), encoding="utf-8", newline="\n")
    save_episode(ep, d, ROOT)
    out(args, {"id": eid, "folder": folder.as_posix(), "gates": modes}, f"episode created: {eid}\nfolder: {folder}")


def episode_summary(eid: str) -> dict:
    ep, _ = load_episode(eid, ROOT)
    if ep.get("archived"):
        ep_view = {
            **ep,
            "folder_path": ep.get("folder") or f"episodes/{ep['id']}",
            "current_stage": RETRO_STAGE,
            "options": {},
            "retro_due": {},
        }
        return {
            "episode": ep_view,
            "topic": {"id": None, "title": ep.get("topic"), "total_score": None} if ep.get("topic") else None,
            "gates": [],
            "runs": [],
            "next": "none (archived read-only episode)",
        }
    gates = _gates_list(ep)
    runs = list(ep.get("stage_runs") or [])
    topic = ep.get("topic")
    topic_brief = (
        {"id": topic.get("id"), "title": topic.get("title"), "total_score": topic.get("total_score")}
        if isinstance(topic, dict)
        else None
    )
    return {"episode": ep, "topic": topic_brief, "gates": gates, "runs": runs, "next": next_action(ep, gates, runs)}


def next_action(ep: dict, gates: list[dict], runs: list[dict]) -> str:
    if ep["status"] in ("published", "abandoned"):
        return "none (episode closed)" + ("; retro due" if ep.get("retro_due") else "")
    s = int(ep.get("current_stage") or 1)
    if s >= RETRO_STAGE:
        return "published/scheduled; consolidated +7d retro due: cog stage start <id> 7 --runner antigravity|claude"
    opts = ep.get("options") or {}
    stop = opts.get("stop_after")
    if stop and s > int(stop):
        return (
            f"stopped after stage {stop} ({STAGE_NAMES[int(stop)]}) as requested; to continue: "
            f"cog episode set {ep['id']} --options '{{\"stop_after\": null}}'"
        )
    g = {x["gate"]: x for x in gates}
    need = GATE_BEFORE_STAGE.get(s)
    if need and not (s == PUBLISH_STAGE and opts.get("publish") == "none") and not (need == "audio_listen" and opts.get("wordless")):
        cur_gate = g.get(need)
        if not cur_gate or cur_gate["status"] != "passed":
            return f"gate '{need}' must pass before {STAGE_NAMES[s]}: cog gate pass {ep['id']} {need}"
    running = [r for r in runs if r["stage"] == s and r["status"] == "running"]
    if running:
        return f"{STAGE_NAMES[s]} is running"
    return f"start {STAGE_NAMES[s]}: cog stage start {ep['id']} {s} --runner claude|antigravity"


def cmd_episode_status(args):
    data = episode_summary(args.id)
    if args.json:
        return out(args, data)
    ep = data["episode"]
    st_num = int(ep.get("current_stage") or 1)
    print(
        f"{ep['id']}  [{ep['kind']}]  status {ep['status']}, stage {st_num} "
        f"({STAGE_NAMES.get(st_num, 'done')}), pillar {ep.get('pillar') or '-'}"
    )
    if data["topic"]:
        print(f"topic: {data['topic']['title']} (score {data['topic']['total_score']})")
    if data["gates"]:
        print("gates: " + ", ".join(f"{g['gate']}={g['status']}({g['mode']})" for g in data["gates"]))
    for r in data["runs"]:
        print(
            f"  stage {r['stage']} {STAGE_NAMES.get(r['stage'], '?'):<9} {r['runner']:<11} {r['status']:<9} "
            f"{r.get('notes') or ''}"
        )
    print("next:", data["next"])


def cmd_episode_list(args):
    cat = load_catalog(ROOT)
    rows = []
    for e in cat["episodes"]:
        if not args.all and e.get("status") in ("published", "abandoned"):
            continue
        cur_stage = RETRO_STAGE if e.get("status") == "published" else 1
        ep_mp = episode_manifest_path(ROOT / e["folder"])
        if ep_mp.is_file():
            try:
                cur_stage = int(read_json(ep_mp).get("current_stage") or cur_stage)
            except CogError:
                pass
        rows.append(
            {
                "id": e["id"],
                "kind": e.get("kind", "short"),
                "status": e.get("status", "active"),
                "current_stage": cur_stage,
                "pillar": e.get("pillar"),
                "topic": e.get("topic") or e.get("title"),
                "title": e.get("title"),
                "created_at": e.get("created_at"),
                "archived": bool(e.get("archived")),
            }
        )
    out(
        args,
        rows,
        "\n".join(
            f"{r['id']}  {r['kind']:<10} {r['status']:<13} stage {r['current_stage']}"
            + (f"  {r['title'] or r['topic']}" if (r["title"] or r["topic"]) else "")
            + (" [archived]" if r["archived"] else "")
            for r in rows
        )
        or "no episodes",
    )


def cmd_episode_set(args):
    ep, d = _require_writable_episode(args.id)
    eid = ep["id"]
    changed: list[str] = []
    if args.pillar:
        ep["pillar"] = args.pillar
        changed.append("pillar")
    if args.duration is not None:
        ep["duration_target_s"] = args.duration
        changed.append("duration_target_s")
    if args.status:
        ep["status"] = args.status
        changed.append("status")
    if args.options:
        merged = {**(ep.get("options") or {}), **json.loads(args.options)}
        ep["options"] = merged
        changed.append("options")
    if not changed:
        raise CogError("nothing to set")
    save_episode(ep, d, ROOT)
    out(args, {"id": eid, "set": changed}, f"updated {eid}")


def cmd_episode_delete(args):
    ep, d = load_episode(args.id, ROOT)
    eid = ep["id"]
    if ep.get("archived"):
        raise CogError(f"{eid} is an archived published episode and is never deleted")
    if ep.get("kind") == "short" and ep.get("status") != "abandoned":
        raise CogError(f"{eid} is a live Short ({ep['status']}); set --status abandoned first if it is really obsolete")
    if ep.get("video") or ep.get("youtube_video_id"):
        raise CogError(f"{eid} has a registered upload; it is part of the channel's history and is never deleted")
    tp = _topics_path(d)
    topics = len(_load_list(tp)) if tp.is_file() else 0
    if not args.yes:
        raise CogError(f"would delete {eid} ({ep['kind']}, {ep['status']}) from catalog ({topics} topic(s)); add --yes")
    remove_catalog_entry(eid, ROOT)
    mp = episode_manifest_path(d)
    if mp.is_file():
        mp.unlink()
    out(
        args,
        {"deleted": eid, "topics": topics},
        f"removed {eid} from catalog ({topics} topic(s)); creative folder {ep.get('folder_path')} was left in place",
    )


def cmd_episode_resume(args):
    data = episode_summary(args.id)
    ep = data["episode"]
    d = episode_dir(ep)
    dirs = {**{STAGES[s]: d / f for s, f in STAGES.items()}, THUMBNAIL_DIR: d / THUMBNAIL_DIR}
    present = {k: sorted(p.name for p in pdir.iterdir()) if pdir.exists() else [] for k, pdir in dirs.items()}
    payload = {
        "id": ep["id"],
        "next": data["next"],
        "options": ep.get("options") or {},
        "files": present,
        "prompt": ep.get("prompt"),
    }
    out(
        args,
        payload,
        f"resume {ep['id']}\nnext: {data['next']}\noptions: {json.dumps(payload['options'])}\n"
        + "\n".join(f"  {k}: {', '.join(v) or '-'}" for k, v in present.items()),
    )


# ============================================================================ stages
def cmd_stage_start(args):
    stage = args.stage
    if args.runner == "antigravity" and stage in CLAUDE_ONLY:
        raise CogError(
            f"{STAGE_NAMES[stage]} ({CLAUDE_ONLY[stage]}) is Claude Code only; "
            "Antigravity runs research, retro, thumbnail-designer, publisher metadata, or video-reviewer."
        )
    ep, d = _require_writable_episode(args.id)
    opts = ep.get("options") or {}
    gates = _ensure_gates(ep)
    if stage <= PUBLISH_STAGE and not args.force:
        if stage > int(ep.get("current_stage") or 1):
            raise CogError(
                f"stage {stage} can't start: episode is at stage {ep['current_stage']}. "
                "Validate earlier stages first (cog stage finish ...)."
            )
        need = GATE_BEFORE_STAGE.get(stage)
        if need and not (stage == PUBLISH_STAGE and opts.get("publish") == "none") and not (need == "audio_listen" and opts.get("wordless")):
            if gates[need]["status"] != "passed":
                raise CogError(f"gate '{need}' has not passed; {STAGE_NAMES[stage]} can't start.")
    runs = ep.setdefault("stage_runs", [])
    now = utc_now_iso()
    for r in runs:
        if r.get("stage") == stage and r.get("status") == "running":
            r["status"] = "superseded"
            r["finished_at"] = now
    attempt = max((int(r.get("attempt") or 0) for r in runs if r.get("stage") == stage), default=0) + 1
    rid = _next_id(runs)
    runs.append(
        {
            "id": rid,
            "stage": stage,
            "runner": args.runner,
            "status": "running",
            "attempt": attempt,
            "started_at": now,
            "finished_at": None,
            "agy_conversation_id": args.conversation,
            "notes": args.notes,
            "validation": None,
            "tokens": None,
            "cost_usd": None,
        }
    )
    if ep["status"] != "scheduled":
        ep["status"] = "active"
    save_episode(ep, d, ROOT)
    if stage in STAGES:
        (d / STAGES[stage]).mkdir(parents=True, exist_ok=True)
    out(
        args,
        {"run_id": rid, "attempt": attempt},
        f"stage {stage} ({STAGE_NAMES[stage]}) started, attempt {attempt}, runner {args.runner}",
    )


def cmd_stage_finish(args):
    ep, d = _require_writable_episode(args.id)
    opts = ep.get("options") or {}
    runs = ep.setdefault("stage_runs", [])
    run = next((r for r in reversed(runs) if r.get("stage") == args.stage and r.get("status") == "running"), None)
    if not run:
        raise CogError(f"no running stage {args.stage} for {args.id}; start it with cog stage start")
    if args.failed:
        result, status = {"ok": False, "errors": [args.notes or "reported failed by runner"]}, "failed"
    else:
        result = validate(ep, args.stage)
        status = "validated" if result["ok"] else "invalid"
    run["status"] = status
    run["finished_at"] = utc_now_iso()
    run["validation"] = result
    if args.tokens is not None:
        run["tokens"] = args.tokens
    if args.cost is not None:
        run["cost_usd"] = args.cost
    if args.conversation is not None:
        run["agy_conversation_id"] = args.conversation
    if args.notes is not None:
        run["notes"] = args.notes
    if status == "validated" and args.stage <= PUBLISH_STAGE and int(ep.get("current_stage") or 1) == args.stage:
        nxt = args.stage + 1
        ep["current_stage"] = nxt
        gate_name = GATE_BEFORE_STAGE.get(nxt)
        if gate_name and not (nxt == PUBLISH_STAGE and opts.get("publish") == "none") and not (gate_name == "audio_listen" and opts.get("wordless")):
            g = _ensure_gates(ep)[gate_name]
            if g["status"] != "passed" and g["mode"] == "pause":
                ep["status"] = "awaiting_gate"
    elif status == "validated" and args.stage == RETRO_STAGE:
        ep["status"] = "published"
        ep["retro_due"] = {}
    save_episode(ep, d, ROOT)
    out(
        args,
        {"status": status, **result},
        f"stage {args.stage} ({STAGE_NAMES[args.stage]}): {status.upper()}"
        + ("" if result["ok"] else "\n  - " + "\n  - ".join(result["errors"])),
    )
    if status != "validated":
        sys.exit(2)


# ============================================================================ contracts
def _need_file(d: Path, rel: str, errors: list):
    p = d / rel
    if not p.exists():
        errors.append(f"missing {rel}")
        return None
    if p.stat().st_size == 0:
        errors.append(f"{rel} is empty")
    return p


def _need_json(d: Path, rel: str, errors: list):
    p = _need_file(d, rel, errors)
    if p is None:
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        errors.append(f"{rel} is not valid JSON: {e}")
        return None


def _need_thumbnail(d: Path, errors: list, final: bool = False):
    _need_file(d, f"{THUMBNAIL_DIR}/thumbnail.jpg", errors)
    rep = _need_json(d, f"{THUMBNAIL_DIR}/thumbnail_report.json", errors)
    if rep is not None and rep.get("verdict") != "pass":
        errors.append(f"{THUMBNAIL_DIR}/thumbnail_report.json is not 'pass' (cog-thumb check)")
    if final and rep is not None and rep.get("deferred"):
        errors.append(
            f"thumbnail checks still deferred ({', '.join(rep['deferred'])}): "
            "re-run cog-thumb check against render/final.mp4"
        )


def _need_thumbnail_stage(d: Path, errors: list, final: bool = False):
    """Single-design coded HTML/SVG thumbnail contract inside animation."""
    _need_file(d, f"{THUMBNAIL_DIR}/brief.md", errors)
    spec = _need_json(d, f"{THUMBNAIL_DIR}/thumbnail.json", errors)
    if spec is not None:
        designs = spec.get("designs") or []
        if len(designs) < 1:
            errors.append("thumbnail.json needs at least 1 design ('main')")
        for v in designs:
            if not (d / THUMBNAIL_DIR / "designs" / v.get("name", "main") / "index.html").exists():
                errors.append(f"design '{v.get('name', 'main')}' missing designs/{v.get('name', 'main')}/index.html")
    _need_thumbnail(d, errors, final=final)


def _title_repeats_thumbnail(d: Path, title: str) -> list:
    p = d / THUMBNAIL_DIR / "thumbnail.json"
    if not p.exists() or not title:
        return []
    spec = json.loads(p.read_text(encoding="utf-8"))
    pick = next((v for v in spec.get("designs", []) if v.get("name") == spec.get("pick", "main")), None)
    head = " ".join((pick or {}).get("headline", [])).lower()
    norm = lambda x: " ".join(re.sub(r"[^a-z0-9 ]", " ", x.lower()).split())
    if head and norm(head) and norm(head) in norm(title):
        return [f"the title repeats the thumbnail text ('{head}'); make them complement each other"]
    return []


def _check_metadata(d: Path, md: dict, e: list) -> None:
    t = md.get("title", "")
    if not t or len(t) > 55:
        e.append(f"title must be 1-55 characters (got {len(t)})")
    if "#" in t:
        e.append("title must not contain hashtags")
    if md.get("made_for_kids") is not False:
        e.append("made_for_kids must be false")
    if "synthetic_media" not in md:
        e.append("metadata needs the synthetic_media flag")
    if not md.get("thumbnail"):
        e.append(f"metadata needs the thumbnail path ({THUMBNAIL_DIR}/thumbnail.jpg)")
    e.extend(_title_repeats_thumbnail(d, t))


def lock_problems(d: Path, owner: bool = False) -> list[str]:
    """Story gate check: narrative, script, direction, auto-generated storyboard, and 1x cold viewer_read."""
    errs: list[str] = []
    story_dir = STAGES[2]
    _need_file(d, f"{story_dir}/story.md", errs)
    _need_file(d, f"{story_dir}/script.md", errs)
    _need_file(d, f"{story_dir}/direction.md", errs)
    _need_json(d, f"{story_dir}/storyboard.json", errs)
    rev = _need_json(d, f"{story_dir}/viewer_read.json", errs)
    if rev is not None:
        verdict = str(rev.get("verdict", "")).lower() if isinstance(rev, dict) else ""
        if verdict not in ("pass", "fail"):
            errs.append(f"{story_dir}/viewer_read.json: verdict must be 'pass' or 'fail'")
        elif verdict == "fail" and not owner:
            errs.append(
                f"{story_dir}/viewer_read.json flagged issues: halt and report viewer findings + fix plan to the owner "
                "(owner may still pass lock with --by user)"
            )
    return errs


def _check_video_review(d: Path, e: list[str]) -> None:
    """Enforce exactly one AI video reviewer per review run (antigravity native_video OR claude sampled_frames)."""
    qa_dir = STAGES[5]
    vr_path = d / qa_dir / "video_review.json"
    legacy_path = d / qa_dir / "frame_review.json"
    if vr_path.exists() and legacy_path.exists():
        e.append(f"both {qa_dir}/video_review.json and {qa_dir}/frame_review.json exist; only one AI video reviewer is allowed per run")
        return
    fr = _need_json(d, f"{qa_dir}/video_review.json", e)
    if not isinstance(fr, dict):
        return
    reviewer = str(fr.get("reviewer", "")).lower()
    mode = str(fr.get("inspection_mode", "")).lower()
    expected_mode = {"antigravity": "native_video", "claude": "sampled_frames"}
    if reviewer not in expected_mode:
        e.append(f"{qa_dir}/video_review.json: reviewer must be 'antigravity' or 'claude'")
    elif mode != expected_mode[reviewer]:
        e.append(f"{qa_dir}/video_review.json: reviewer '{reviewer}' must use inspection_mode '{expected_mode[reviewer]}'")
    fv = str(fr.get("verdict", "")).lower()
    if fv not in ("pass", "fail"):
        e.append(f"{qa_dir}/video_review.json verdict must be 'pass' or 'fail'")
    elif fv == "fail":
        e.append(f"{qa_dir}/video_review.json flagged issues (halt and report findings to owner)")


def validate(ep: dict, stage: int) -> dict:
    d = episode_dir(ep)
    e: list[str] = []
    opts = ep.get("options") or {}
    gates = _ensure_gates(ep)
    r_dir, st_dir, au_dir, an_dir, qa_dir, pu_dir = (STAGES[i] for i in range(1, 7))

    if stage == 1:
        _need_file(d, f"{r_dir}/channel_brief.md", e)
        _need_file(d, f"{r_dir}/pillar_decision.md", e)
        if not ep.get("pillar"):
            e.append("episode pillar is not set (cog episode set <id> --pillar X)")
        _need_file(d, f"{r_dir}/topic_candidates.md", e)
        _need_file(d, f"{r_dir}/research_dossier.md", e)
        if not ep.get("topic"):
            e.append("no topic selected (cog topic select <topic_id> <episode>)")
        if gates["topic_pick"]["status"] != "passed":
            e.append("topic_pick gate has not passed")
        claims = _load_claims(d)
        if len(claims) < 3:
            e.append(f"only {len(claims)} claims recorded; dossier claims must be in research/claims.json (cog claim add)")
        unsourced = [c.get("id") for c in claims if not (c.get("sources") or [])]
        if unsourced:
            e.append(f"claims without a source: {unsourced}")
        distinct_urls = {
            str(s.get("url") if isinstance(s, dict) else s).strip()
            for c in claims
            for s in (c.get("sources") or [])
            if str(s.get("url") if isinstance(s, dict) else s).strip()
        }
        if len(distinct_urls) < 2:
            e.append("fewer than 2 independent sources (two-source rule)")

    elif stage == 2:
        _need_file(d, f"{st_dir}/story.md", e)
        sp = _need_file(d, f"{st_dir}/script.md", e)
        _need_file(d, f"{st_dir}/direction.md", e)
        sb = _need_json(d, f"{st_dir}/storyboard.json", e)
        if sb is not None:
            beats = sb.get("beats") if isinstance(sb, dict) else None
            if not beats:
                e.append("storyboard.json needs a non-empty 'beats' list")
            else:
                for i, b in enumerate(beats):
                    for k in ("id", "speaker", "text", "duration_s", "visual"):
                        if k not in b:
                            e.append(f"storyboard beat {i} is missing '{k}'")
                            break
        if sp and sp.exists() and not opts.get("wordless"):
            from cogandcode.cli import cogscript
            from cogandcode.core import performance

            perf = performance.check(cogscript.parse(sp.read_text(encoding="utf-8")))
            e.extend(f"script performance: {x}" for x in perf["errors"])
        g = gates["script_lock"]
        owner = g["status"] == "passed" and g.get("decided_by") == "user"
        rev = _need_json(d, f"{st_dir}/viewer_read.json", e)
        if rev is not None:
            verdict = str(rev.get("verdict", "")).lower() if isinstance(rev, dict) else ""
            if verdict not in ("pass", "fail"):
                e.append(f"{st_dir}/viewer_read.json: verdict must be 'pass' or 'fail'")
            elif verdict == "fail" and not owner:
                e.append(f"{st_dir}/viewer_read.json flagged issues (present findings + fix plan to owner)")
        if g["status"] == "passed" and sp and g.get("script_hash") != sha256_file(sp):
            e.append(f"script.md changed after script_lock; re-lock (cog gate pass ... script_lock) before {au_dir}")

    elif stage == 3:
        g = gates["script_lock"]
        sp = d / st_dir / "script.md"
        if g["status"] != "passed":
            e.append("script_lock gate has not passed")
        elif sp.exists() and g.get("script_hash") != sha256_file(sp):
            e.append(f"script.md changed after the lock; re-lock before {au_dir}")
        _need_file(d, f"{au_dir}/mix/mix.wav", e)
        mr = _need_json(d, f"{au_dir}/mix/mix_report.json", e)
        if isinstance(mr, dict):
            if not (mr.get("master") or {}).get("pass"):
                e.append("mix_report.json master loudness/true-peak failed (-14 LUFS / <= -1 dBTP)")
            if not (mr.get("stereo") or {}).get("pass"):
                e.append("mix_report.json stereo/AAC bitrate check failed")
            if not (mr.get("masking") or {}).get("pass", True):
                e.append("mix_report.json masking check failed (SFX masks spoken word)")
        if not opts.get("wordless"):
            _need_file(d, f"{au_dir}/voice/voice.wav", e)
            _need_json(d, f"{au_dir}/voice/voice_timeline.json", e)
            wd = _need_json(d, f"{au_dir}/voice/words.json", e)
            tc = (wd.get("transcript_check") or {}) if isinstance(wd, dict) else {}
            if tc.get("ok") is False or tc.get("pass") is False:
                e.append(f"{au_dir}/voice/words.json transcript_check failed; report audio mismatch to owner")
            _need_file(d, f"{au_dir}/voice/captions.srt", e)
            pr = _need_json(d, f"{au_dir}/voice/pacing_report.json", e)
            if isinstance(pr, dict) and (d / au_dir / "voice" / "voice.wav").exists():
                if (pr.get("outputs") or {}).get("voice.wav") != sha256_file(d / au_dir / "voice" / "voice.wav"):
                    e.append(f"{au_dir}/voice/voice.wav is not the paced take in pacing_report.json; run "
                             "python -m cogandcode.audio.pacing --episode <id>, then cog-align, cues and the mix")
            dr = _need_json(d, f"{au_dir}/voice/delivery_report.json", e)
            if isinstance(dr, dict) and not dr.get("pass"):
                bad = ", ".join(i["measure"] for i in dr.get("issues", []) if i.get("level") == "major")
                e.append(f"{au_dir}/voice/delivery_report.json failed ({bad}): re-direct the read; ask the owner "
                         "before a second paid take")
            if not _load_voice_generations(d):
                e.append("no voice generation recorded (cog voice record-generation)")
        audio_assets = [a for a in _load_assets(d) if a.get("kind") in ("mix", "voice", "sfx", "bgm")]
        if not audio_assets:
            e.append("no audio assets registered (cog asset add)")

    elif stage == 4:
        _need_file(d, f"{an_dir}/shot_plan.md", e)
        _need_file(d, f"{an_dir}/scenes/index.html", e)
        _need_file(d, f"{an_dir}/scenes/data/timeline.js", e)
        _need_file(d, "render/final.mp4", e)
        if not ep.get("visual"):
            e.append("no visual fingerprint recorded (cog visual set ...)")
        _need_thumbnail_stage(d, e, final=True)
        has_thumb = any(
            a.get("kind") == "thumbnail" and str(a.get("path", "")).endswith(f"{THUMBNAIL_DIR}/thumbnail.jpg")
            for a in _load_assets(d)
        )
        if not has_thumb:
            e.append("thumbnail.jpg is not registered (cog asset add ... --kind thumbnail --origin code)")

    elif stage == 5:
        _need_file(d, f"{qa_dir}/qa_report.md", e)
        _need_json(d, f"{qa_dir}/checks.json", e)
        _check_video_review(d, e)
        history = _load_qa_history(d)
        if not history or history[-1].get("verdict") != "pass":
            e.append("latest qa run is not 'pass' (cog qa record ...)")
        open_serious = [
            f
            for run in history
            for f in (run.get("findings") or [])
            if f.get("status", "open") == "open" and f.get("severity") in ("blocker", "major")
        ]
        if open_serious:
            e.append("open blocker/major QA findings remain")
        _need_file(d, "render/final.mp4", e)
        _need_thumbnail(d, e, final=True)
        md = _need_json(d, f"{pu_dir}/metadata.json", e)
        if md:
            _check_metadata(d, md, e)
        if opts.get("publish", "schedule") != "none":
            _need_file(d, f"{pu_dir}/upload_plan.json", e)
            _need_file(d, f"{pu_dir}/approval_packet.md", e)

    elif stage == 6:
        md = _need_json(d, f"{pu_dir}/metadata.json", e)
        if md:
            _check_metadata(d, md, e)
        _need_thumbnail(d, e, final=True)
        if opts.get("publish", "schedule") != "none":
            if gates["final_approval"]["status"] != "passed":
                e.append("final_approval gate has not passed")
            if not ep.get("video"):
                e.append("no uploaded video registered (cog video add ...)")

    elif stage == RETRO_STAGE:
        _need_file(d, "retro.md", e)

    return {"ok": not e, "stage": stage, "errors": e}


def cmd_validate(args):
    ep, _ = load_episode(args.id, ROOT)
    if ep.get("archived"):
        raise CogError(f"{args.id} is a historical archive (9-stage layout); contract validation applies to new episodes.")
    r = validate(ep, args.stage)
    out(
        args,
        r,
        f"stage {args.stage} ({STAGE_NAMES[args.stage]}) contract: "
        + ("PASS" if r["ok"] else "FAIL")
        + ("" if r["ok"] else "\n  - " + "\n  - ".join(r["errors"])),
    )
    if not r["ok"]:
        sys.exit(2)


# ============================================================================ gates
def cmd_gate(args):
    ep, d = _require_writable_episode(args.id)
    gates = _ensure_gates(ep)
    if args.action == "status":
        rows = _gates_list(ep)
        return out(
            args,
            rows,
            "\n".join(
                f"{r['gate']}: {r['status']} (mode {r['mode']}"
                f"{', by ' + r['decided_by'] if r.get('decided_by') else ''})"
                for r in rows
            ),
        )
    if args.gate not in GATES:
        raise CogError(f"unknown gate {args.gate}; one of {', '.join(GATES)}")
    g = gates[args.gate]
    if args.action == "pass" and args.by == "auto" and g["mode"] == "pause":
        raise CogError(f"gate {args.gate} is set to pause for the user; only --by user can pass it")
    script_hash = None
    if args.gate == "script_lock" and args.action == "pass":
        problems = lock_problems(d, owner=args.by == "user")
        if problems:
            raise CogError("script_lock is not ready:\n  " + "\n  ".join(problems))
        script_hash = sha256_file(d / STAGES[2] / "script.md")
    status = "passed" if args.action == "pass" else "rejected"
    g["status"] = status
    g["decided_by"] = args.by
    g["decided_at"] = utc_now_iso()
    g["note"] = args.note
    if script_hash:
        g["script_hash"] = script_hash
    if status == "passed" and ep["status"] == "awaiting_gate":
        ep["status"] = "active"
    save_episode(ep, d, ROOT)
    out(
        args,
        {"gate": args.gate, "status": status, "script_hash": script_hash},
        f"gate {args.gate}: {status}" + (f" (script sha256 {script_hash[:12]}...)" if script_hash else ""),
    )


# ============================================================================ topics, claims
def total_score(scores: dict) -> float:
    missing = [k for k in RUBRIC if k not in scores]
    if missing:
        raise CogError(f"scores need every rubric criterion: missing {', '.join(missing)}")
    vals, bare = {}, []
    for k in RUBRIC:
        v = scores[k]
        if not isinstance(v, dict) or not str(v.get("evidence", "")).strip():
            bare.append(k)
            continue
        vals[k] = float(v.get("score", -1))
        if not 0 <= vals[k] <= 10:
            raise CogError(f"score {k}={v.get('score')} is outside 0-10")
    if bare:
        raise CogError(f"every score must cite its evidence ({{\"score\": n, \"evidence\": \"...\"}}): {', '.join(bare)}")
    return round(sum(vals[k] * w / 10 for k, w in RUBRIC.items()), 2)


def cmd_topic_add(args):
    scores = json.loads(args.scores) if args.scores else {}
    tot = total_score(scores) if scores else None
    ep_id = None
    if args.episode:
        ep, d = _require_writable_episode(args.episode)
        ep_id = ep["id"]
        tp = _topics_path(d)
    else:
        tp = _backlog_topics_path()
    tid = _global_next_topic_id()
    entry = {
        "id": tid,
        "title": args.title,
        "pillar": args.pillar,
        "mechanism_summary": args.summary,
        "keywords": _parse_str_list(args.keywords),
        "concepts": _parse_str_list(args.concepts),
        "scores": scores,
        "total_score": tot,
        "status": "candidate",
        "episode_id": ep_id,
        "created_at": utc_now_iso(),
    }
    _append_list(tp, entry)
    out(args, {"topic_id": tid, "total_score": tot}, f"topic {tid} added (score {tot})")


def cmd_topic_list(args):
    _, d = load_episode(args.episode, ROOT)
    rows = _load_list(_topics_path(d))
    rows.sort(key=lambda r: (r.get("total_score") is None, -(r.get("total_score") or 0), int(r.get("id") or 0)))
    out(
        args,
        rows,
        "\n".join(
            f"#{r['id']} [{r['status']}] {r['total_score'] if r.get('total_score') is not None else '-'}/100 "
            f"{r.get('pillar') or '-'}  {r['title']}"
            for r in rows
        )
        or "no topics for this episode",
    )


def similar_topics(text: str, exclude_episode: str | None = None, limit: int = 8, episodes: list[dict] | None = None) -> list[dict]:
    pool = episodes if episodes is not None else load_catalog(ROOT)["episodes"]
    return store_similar_topics(pool, text, exclude_episode=exclude_episode, limit=limit)


def cmd_topic_similar(args):
    rows = similar_topics(args.text, exclude_episode=args.episode, limit=args.limit)
    verdict = (
        "reject"
        if any(r["flag"] == "too_close" for r in rows)
        else ("check" if any(r["flag"] == "read_manually" for r in rows) else "clear")
    )
    out(
        args,
        {"verdict": verdict, "matches": rows},
        f"anti-repetition: {verdict.upper()}\n"
        + "\n".join(
            f"  [{r['flag']}] {r['id']} {r['title']} (trgm {r['trgm']}, tok {r['fts']}, kw {r['keyword_hits']})"
            for r in rows
        ),
    )


def cmd_topic_score(args):
    scores = json.loads(args.scores)
    tot = total_score(scores)
    tp, items, idx, _ = _find_topic(args.topic_id, episode=args.episode)
    with file_lock(tp):
        items = _load_list(tp)
        items[idx]["scores"] = scores
        items[idx]["total_score"] = tot
        write_json_atomic(tp, items)
    out(args, {"topic_id": args.topic_id, "total_score": tot}, f"topic {args.topic_id}: {tot}/100")


def cmd_topic_select(args):
    ep, d = _require_writable_episode(args.episode)
    eid = ep["id"]
    tp, items, idx, src_ep = _find_topic(args.topic_id, episode=eid if _topics_path(d).is_file() else None)
    t = items[idx]
    query = f"{t.get('title', '')}. {t.get('mechanism_summary', '')} {' '.join(t.get('keywords') or [])}"
    sim = similar_topics(query, exclude_episode=eid)
    close = [r for r in sim if r["flag"] == "too_close"]
    if close and not args.override:
        raise CogError(
            "anti-repetition: too close to "
            + "; ".join(f"{r['id']} {r['title']}" for r in close)
            + ". Pick another topic, or pass --override with a written --note."
        )
    with file_lock(tp):
        cur_items = _load_list(tp)
        for row in cur_items:
            if int(row.get("id") or -1) == args.topic_id:
                row["status"] = "selected"
                row["episode_id"] = eid
            elif src_ep == eid and row.get("status") == "selected":
                row["status"] = "rejected"
        write_json_atomic(tp, cur_items)
    ep["topic"] = {
        "id": t["id"],
        "title": t["title"],
        "pillar": t.get("pillar"),
        "mechanism_summary": t.get("mechanism_summary") or "",
        "keywords": list(t.get("keywords") or []),
        "concepts": list(t.get("concepts") or []),
        "scores": t.get("scores") or {},
        "total_score": t.get("total_score"),
        "status": "selected",
    }
    if not ep.get("pillar") and t.get("pillar"):
        ep["pillar"] = t["pillar"]
    g = _ensure_gates(ep)["topic_pick"]
    auto_passed = g["mode"] == "auto"
    if auto_passed:
        g["status"] = "passed"
        g["decided_by"] = "auto"
        g["decided_at"] = utc_now_iso()
        g["note"] = args.note or "researcher pick"
    save_episode(ep, d, ROOT)
    out(
        args,
        {"topic_id": args.topic_id, "episode": eid, "gate_auto_passed": auto_passed},
        f"topic {args.topic_id} selected for {eid}"
        + ("; topic_pick passed (auto)" if auto_passed else "; topic_pick waits for user approval"),
    )


def cmd_claim_add(args):
    _, d = _require_writable_episode(args.episode)
    cp = claims_path(d)
    seen_urls: set[str] = set()
    sources = []
    for url in args.source:
        u = url.strip()
        if u and u not in seen_urls:
            seen_urls.add(u)
            sources.append({"url": u, "publisher": args.publisher, "title": args.source_title})
    with file_lock(cp):
        claims = _load_claims(d)
        cid = _next_id(claims)
        claims.append(
            {
                "id": cid,
                "text": args.text,
                "confidence": args.confidence,
                "beat_id": args.beat,
                "sources": sources,
                "created_at": utc_now_iso(),
            }
        )
        write_json_atomic(cp, claims)
    out(args, {"claim_id": cid, "sources": len(sources)}, f"claim {cid} added with {len(sources)} source(s)")


def cmd_claim_drop(args):
    ep, d = _require_writable_episode(args.episode)
    cp = claims_path(d)
    with file_lock(cp):
        claims = _load_claims(d)
        kept = [c for c in claims if int(c.get("id") or -1) != args.claim_id]
        if len(kept) == len(claims):
            raise CogError(f"no claim {args.claim_id} in {args.episode}")
        write_json_atomic(cp, kept)
    runs = ep.setdefault("stage_runs", [])
    runs.append(
        {
            "id": _next_id(runs),
            "stage": int(ep.get("current_stage") or 1),
            "runner": "claude",
            "status": "superseded",
            "attempt": 0,
            "started_at": utc_now_iso(),
            "finished_at": utc_now_iso(),
            "notes": f"claim {args.claim_id} dropped: {args.reason}",
        }
    )
    save_episode(ep, d, ROOT)
    out(args, {"dropped": args.claim_id}, f"claim {args.claim_id} dropped ({args.reason})")


def cmd_claim_list(args):
    _, d = load_episode(args.episode, ROOT)
    rows = _load_claims(d)
    out(
        args,
        rows,
        "\n".join(
            f"#{r['id']} [{r.get('confidence', 'high')}] {r['text']}\n     "
            + "\n     ".join(s["url"] if isinstance(s, dict) else str(s) for s in (r.get("sources") or []))
            for r in rows
        )
        or "no claims",
    )


# ============================================================================ pillar & brief
def _short_history(exclude_episode: str | None = None, episodes: list[dict] | None = None) -> list[dict]:
    pool = episodes if episodes is not None else load_catalog(ROOT)["episodes"]
    rows = [
        e for e in pool
        if e.get("kind", "short") == "short"
        and e.get("status") != "abandoned"
        and e.get("id") != exclude_episode
    ]
    rows.sort(key=lambda e: str(e.get("publish_at") or e.get("created_at") or ""), reverse=True)
    return rows


def cmd_brief(args):
    cat = load_catalog(ROOT)
    hist = _short_history(episodes=cat["episodes"])
    last20 = hist[:20]
    mix = {p: sum(1 for e in last20 if e.get("pillar") == p) for p in PILLAR_TARGET}
    last_shorts = [
        {
            "id": e["id"],
            "publish_at": e.get("publish_at") or e.get("created_at"),
            "pillar": e.get("pillar"),
            "topic": e.get("topic") or e.get("title"),
            "title": e.get("title"),
            "engaged_views": (e.get("metrics_7d") or {}).get("engaged_views"),
            "avg_view_pct": (e.get("metrics_7d") or {}).get("avg_view_pct"),
        }
        for e in hist[:10]
    ]
    learnings = [
        {"id": x.get("id"), "status": x.get("status"), "n": x.get("sample_size", 0), "statement": x.get("statement")}
        for x in load_learnings(ROOT)
        if x.get("status") in ("rule", "hypothesis")
    ]
    recent_topics = [
        {"title": e.get("topic") or e.get("title"), "pillar": e.get("pillar"), "status": e.get("status"), "created_at": e.get("created_at")}
        for e in hist[:10]
        if e.get("topic") or e.get("title")
    ]
    recent_visuals = [
        {"episode_id": e["id"], "direction_summary": e["visual_summary"]}
        for e in hist
        if e.get("visual_summary")
    ][:10]
    brief = {
        "shorts_total": len(last20),
        "pillar_mix_last20": mix,
        "last_shorts": last_shorts,
        "learnings": learnings,
        "recent_topics": recent_topics,
        "recent_visuals": recent_visuals,
    }
    out(args, brief)


def pillar_table(exclude_episode: str | None = None, episodes: list[dict] | None = None) -> dict:
    hist = [
        {
            "pillar": e.get("pillar"),
            "engaged_views": (e.get("metrics_7d") or {}).get("engaged_views"),
        }
        for e in _short_history(exclude_episode=exclude_episode, episodes=episodes)
        if e.get("pillar")
    ]
    last20 = hist[:20]
    n = len(last20) or 1
    share = {p: sum(1 for h in last20 if h["pillar"] == p) / n for p in PILLAR_TARGET}
    ev_all = sorted(h["engaged_views"] for h in hist if h["engaged_views"] is not None)
    med_all = ev_all[len(ev_all) // 2] if ev_all else None
    rows = []
    for p, target in PILLAR_TARGET.items():
        deficit = target - share[p] if last20 else target
        evs = sorted(h["engaged_views"] for h in hist if h["pillar"] == p and h["engaged_views"] is not None)
        mult = 1.0
        if len(evs) >= 5 and med_all:
            mult = min(1.3, max(0.7, evs[len(evs) // 2] / med_all))
        rows.append(
            {
                "pillar": p,
                "target": target,
                "share_last20": round(share[p], 3),
                "deficit": round(deficit, 3),
                "multiplier": round(mult, 2),
                "score": round((deficit + 0.01) * mult, 4),
                "blocked": None,
                "forced": False,
            }
        )
    recent = [h["pillar"] for h in hist[:2]]
    last6 = {h["pillar"] for h in hist[:6]}
    for r in rows:
        if len(recent) == 2 and recent[0] == recent[1] == r["pillar"]:
            r["blocked"] = "used twice in a row"
        if len(hist) >= 6 and r["pillar"] not in last6:
            r["forced"] = True
    forced = [r for r in rows if r["forced"] and not r["blocked"]]
    pool = forced or [r for r in rows if not r["blocked"]]
    pick = max(pool, key=lambda r: r["score"])["pillar"]
    return {"suggested": pick, "history_n": len(hist), "table": rows}


def cmd_pillar_suggest(args):
    res = pillar_table(exclude_episode=args.episode)
    rows = res["table"]
    out(
        args,
        res,
        f"suggested pillar: {res['suggested']} (history n={res['history_n']})\n"
        + "\n".join(
            f"  {r['pillar']}: target {r['target']:.2f}, last20 {r['share_last20']:.2f}, deficit {r['deficit']:+.3f}, "
            f"x{r['multiplier']}{', BLOCKED: ' + r['blocked'] if r['blocked'] else ''}{', FORCED' if r['forced'] else ''}"
            for r in rows
        ),
    )


# ============================================================================ visuals
VISUAL_REPEAT_MIN_BITS = 10
COLOUR_REPEAT_OVERLAP = 0.85


def colour_signature(im) -> str:
    from cogandcode.cli.thumb import colour_signature as sig

    return sig(im)


def colour_overlap(a: str, b: str) -> float:
    from cogandcode.cli.thumb import colour_overlap as ov

    return ov(a, b)


def frame_hashes(paths: list) -> list[str]:
    from PIL import Image

    from cogandcode.cli.thumb import dhash

    out_ = []
    for f in paths:
        fp = Path(f)
        if not fp.exists():
            raise CogError(f"no key frame {f}")
        with Image.open(fp) as im:
            out_.append(f"{dhash(im):016x}:{colour_signature(im)}")
    return out_


def cmd_visual_set(args):
    hashes = frame_hashes(args.frames or [])
    ep, d = _require_writable_episode(args.episode)
    eid = ep["id"]
    ep["visual"] = {
        "direction_summary": args.summary,
        "keyframe_hashes": hashes,
        "on_screen_characters": list(args.characters or []),
    }
    save_episode(ep, d, ROOT)
    out(args, {"episode": eid, "keyframes": len(hashes)}, f"visual fingerprint stored for {eid} ({len(hashes)} key frames)")


def visual_check(eid: str, hashes: list[str], episodes: list[dict] | None = None) -> dict:
    from cogandcode.cli.thumb import hamming

    hist = [
        e for e in _short_history(exclude_episode=eid, episodes=episodes)
        if e.get("keyframe_hashes") or e.get("visual_summary")
    ][:5]
    problems = []
    for v in hist:
        same_palette = 0
        for k, h in enumerate(hashes):
            dh, _, col = h.partition(":")
            best_overlap = 0.0
            for old in v.get("keyframe_hashes") or []:
                odh, _, ocol = old.partition(":")
                dist = hamming(int(dh, 16), int(odh, 16))
                if dist < VISUAL_REPEAT_MIN_BITS:
                    problems.append(f"key frame {k + 1} is {dist} bits from a key frame of {v['id']} (want >= {VISUAL_REPEAT_MIN_BITS})")
                if col and ocol:
                    best_overlap = max(best_overlap, colour_overlap(col, ocol))
            same_palette += best_overlap >= COLOUR_REPEAT_OVERLAP
        if hashes and same_palette * 2 > len(hashes):
            problems.append(
                f"{same_palette} of {len(hashes)} key frames reuse the palette of {v['id']} "
                f"(colour overlap >= {COLOUR_REPEAT_OVERLAP:.0%}); change the colour script"
            )
    return {
        "ok": not problems,
        "problems": problems,
        "compared_with": [v["id"] for v in hist],
        "recent_directions": [{"episode": v["id"], "summary": v.get("visual_summary") or ""} for v in hist],
    }


def cmd_visual_check(args):
    hashes = frame_hashes(args.frames)
    r = visual_check(args.episode, hashes)
    text = "visual anti-repetition: " + ("PASS" if r["ok"] else "FAIL\n  - " + "\n  - ".join(r["problems"]))
    if r["recent_directions"]:
        text += "\nrecent directions (make yours distinct):\n" + "\n".join(
            f"  {x['episode']}: {x['summary']}" for x in r["recent_directions"]
        )
    out(args, r, text)
    if not r["ok"]:
        sys.exit(2)


# ============================================================================ assets, voices, QA, videos
def cmd_asset_add(args):
    p = (ROOT / args.path).resolve() if not Path(args.path).is_absolute() else Path(args.path)
    if not p.exists():
        raise CogError(f"no file {args.path}")
    rel = p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else str(p)
    digest = sha256_file(p)
    ep_id = None
    if args.episode:
        ep, d = _require_writable_episode(args.episode)
        ep_id = ep["id"]
        ap = assets_manifest_path(d)
    else:
        ap = _shared_assets_path()
    aid = None
    with file_lock(ap):
        assets = _load_list(ap)
        if not any(a.get("path") == rel and a.get("sha256") == digest for a in assets):
            aid = _next_id(assets)
            assets.append(
                {
                    "id": aid,
                    "episode_id": ep_id,
                    "path": rel,
                    "kind": args.kind,
                    "origin": args.origin,
                    "licence": args.licence,
                    "sha256": digest,
                    "bytes": p.stat().st_size,
                    "created_at": utc_now_iso(),
                }
            )
            write_json_atomic(ap, assets)
    out(
        args,
        {"asset_id": aid, "sha256": digest},
        f"asset {'registered' if aid is not None else 'already registered'}: {rel} ({args.origin}, {args.licence})",
    )


def cmd_voice(args):
    if args.action == "list":
        rows = _narrator_rows()
        return out(
            args,
            rows,
            "\n".join(
                f"#{r['id']} {r['role']:<9} {r['name']:<20} {r['elevenlabs_voice_id']} "
                f"{r.get('model') or ''} {'ACTIVE' if r.get('active') else ''}"
                for r in rows
            )
            or "no active narrator yet (choose the narrator first; see docs/SETUP.md, ElevenLabs)",
        )
    if args.action == "add":
        if args.role != "narrator":
            raise CogError("only --role narrator is supported (single English narrator policy)")
        if not args.voice_id or not args.name:
            raise CogError("cog voice add requires --role narrator --name <name> --voice-id <id>")
        settings = json.loads(args.settings) if args.settings else dict(DEFAULT_NARRATOR["settings"])
        doc = {
            "role": "narrator",
            "name": args.name,
            "elevenlabs_voice_id": args.voice_id,
            "model": args.model or "eleven_v4",
            "settings": settings,
            "dictionary_id": args.dictionary,
            "active": True,
        }
        save_narrator(doc, ROOT)
        return out(args, {"voice": 1, "active": True}, f"narrator '{args.name}' saved to config/narrator.json")
    if args.action == "record-generation":
        if not args.episode:
            raise CogError("cog voice record-generation requires --episode <id>")
        _, d = _require_writable_episode(args.episode)
        gp = _voice_generations_path(d)
        with file_lock(gp):
            gens = _load_list(gp)
            gid = _next_id(gens)
            gens.append(
                {
                    "id": gid,
                    "voice_id": args.voice_db_id or 1,
                    "characters": args.characters,
                    "credits": args.credits,
                    "lock_hash": args.lock_hash,
                    "reason": args.reason,
                    "created_at": utc_now_iso(),
                }
            )
            write_json_atomic(gp, gens)
        return out(args, {"generation": gid}, f"voice generation #{gid} recorded")


def cmd_qa_record(args):
    automated = json.loads(Path(args.checks).read_text(encoding="utf-8")) if args.checks else {}
    findings = json.loads(Path(args.findings).read_text(encoding="utf-8")) if args.findings else []
    _, d = _require_writable_episode(args.episode)
    hp = _qa_history_path(d)
    with file_lock(hp):
        history = _load_list(hp)
        rnd = max((int(r.get("round") or 0) for r in history), default=0) + 1
        qid = _next_id(history)
        norm_findings = [
            {
                "severity": f["severity"],
                "category": f["category"],
                "description": f["description"],
                "status": f.get("status", "open"),
            }
            for f in findings
        ]
        history.append(
            {
                "id": qid,
                "round": rnd,
                "verdict": args.verdict,
                "automated": automated,
                "findings": norm_findings,
                "created_at": utc_now_iso(),
            }
        )
        write_json_atomic(hp, history)
    out(args, {"qa_run": qid, "round": rnd}, f"QA run #{rnd} recorded: {args.verdict} ({len(norm_findings)} findings)")


def cmd_qa_resolve(args):
    _, d = _require_writable_episode(args.episode)
    hp = _qa_history_path(d)
    with file_lock(hp):
        history = _load_list(hp)
        latest = max((int(r.get("round") or 0) for r in history), default=0)
        if args.round >= latest:
            raise CogError(f"round {args.round} can't be resolved: latest is {latest}")
        n = 0
        for run in history:
            if int(run.get("round") or 0) != args.round:
                continue
            for f in run.get("findings") or []:
                if f.get("status", "open") != "open":
                    continue
                if args.severity and f.get("severity") != args.severity:
                    continue
                f["status"] = args.status
                n += 1
        write_json_atomic(hp, history)
    out(args, {"round": args.round, "status": args.status, "updated": n}, f"QA round {args.round}: {n} finding(s) marked {args.status}")


def cmd_video_add(args):
    receipt = json.loads(Path(args.receipt).read_text(encoding="utf-8")) if args.receipt else {}
    ep, d = _require_writable_episode(args.episode)
    now = utc_now_iso()
    ep["video"] = {
        "youtube_video_id": args.youtube_id,
        "title": args.title,
        "description": args.description,
        "tags": list(args.tags or []),
        "privacy": args.privacy,
        "publish_at": args.publish_at,
        "receipt": receipt,
        "created_at": now,
    }
    base = _parse_iso(args.publish_at) if args.publish_at else now_ist()
    due = {"7d": (base + dt.timedelta(days=7)).isoformat()}
    ep["status"] = "scheduled" if args.publish_at else "published"
    ep["retro_due"] = due
    ep["current_stage"] = RETRO_STAGE
    save_episode(ep, d, ROOT)
    out(args, {"video": args.youtube_id, "retro_due": due}, f"video {args.youtube_id} registered; consolidated +7d retro due {due['7d']}")


# ============================================================================ metrics & learnings
def _metrics_doc(d: Path) -> dict:
    doc = read_json(metrics_file_path(d), default={"windows": {}, "manual": []})
    if not isinstance(doc, dict):
        doc = {"windows": {}, "manual": []}
    doc.setdefault("windows", {})
    doc.setdefault("manual", [])
    return doc


def cmd_metrics_pull(args):
    windows = {"48h": dt.timedelta(hours=48), "7d": dt.timedelta(days=7), "28d": dt.timedelta(days=28)}
    py = sys.executable
    pulled, skipped = [], []
    cat = load_catalog(ROOT)
    vids = [
        e for e in cat["episodes"]
        if e.get("youtube_video_id") and (not args.video or e["youtube_video_id"] == args.video)
    ]
    for e in vids:
        yid = e["youtube_video_id"]
        start = _parse_iso(e.get("publish_at")) or _parse_iso(e.get("created_at"))
        if start is None:
            skipped.append(f"{yid}: missing publish_at/created_at")
            continue
        for w, delta in windows.items():
            if args.window and w != args.window:
                continue
            if dt.datetime.now(dt.timezone.utc) < start + delta and not args.force:
                skipped.append(f"{yid}:{w} (not due)")
                continue
            end = min(start + delta, dt.datetime.now(dt.timezone.utc))
            argv = [
                py,
                "-m",
                "cogandcode.cli.yt",
                "--json",
                "analytics",
                "videos",
                "--video-id",
                yid,
                "--content-type",
                "all",
                "--start-date",
                start.date().isoformat(),
                "--end-date",
                end.date().isoformat(),
            ]
            p = subprocess.run(argv, capture_output=True, text=True, timeout=120)
            if p.returncode != 0:
                skipped.append(f"{yid}:{w} (cog-yt error: {p.stderr.strip()[:160]})")
                continue
            raw = json.loads(p.stdout or "{}")
            rows = raw.get("videos", []) if isinstance(raw, dict) else []
            m = next((r for r in rows if r.get("video") == yid), {})
            snap = {
                "views": m.get("views"),
                "engaged_views": m.get("engagedViews"),
                "avg_view_pct": m.get("averageViewPercentage"),
                "avg_view_duration_s": m.get("averageViewDuration"),
                "likes": m.get("likes"),
                "subs_gained": m.get("subscribersGained"),
                "pulled_at": utc_now_iso(),
            }
            if e.get("archived"):
                if w == "7d":
                    _update_catalog_metrics(e["id"], {k: v for k, v in snap.items() if k != "pulled_at"})
            else:
                ep, d = load_episode(e["id"], ROOT)
                mp = metrics_file_path(d)
                with file_lock(mp):
                    doc = _metrics_doc(d)
                    doc["windows"][w] = {**snap, "raw": raw}
                    write_json_atomic(mp, doc)
                if w == "7d":
                    prev = ep.get("metrics_7d") if isinstance(ep.get("metrics_7d"), dict) else {}
                    ep["metrics_7d"] = {**prev, **{k: v for k, v in snap.items() if k != "pulled_at"}}
                    save_episode(ep, d, ROOT)
            pulled.append(f"{yid}:{w}")
    out(
        args,
        {"pulled": pulled, "skipped": skipped, "videos": len(vids)},
        f"metrics: pulled {len(pulled)}, skipped {len(skipped)} (videos registered: {len(vids)})"
        + "".join(f"\n  skip {s}" for s in skipped),
    )


def cmd_metrics_manual(args):
    cat = load_catalog(ROOT)
    e = next((x for x in cat["episodes"] if x.get("youtube_video_id") == args.video), None)
    if not e:
        raise CogError(f"no registered video {args.video}")
    if e.get("archived"):
        prev = e.get("metrics_7d") if isinstance(e.get("metrics_7d"), dict) else {}
        _update_catalog_metrics(e["id"], {**prev, "stayed_to_watch_pct": args.stayed})
    else:
        ep, d = load_episode(e["id"], ROOT)
        mp = metrics_file_path(d)
        with file_lock(mp):
            doc = _metrics_doc(d)
            doc["manual"].append({"stayed_to_watch_pct": args.stayed, "note": args.note, "recorded_at": utc_now_iso()})
            write_json_atomic(mp, doc)
        prev = ep.get("metrics_7d") if isinstance(ep.get("metrics_7d"), dict) else {}
        ep["metrics_7d"] = {**prev, "stayed_to_watch_pct": args.stayed}
        save_episode(ep, d, ROOT)
    out(args, {"ok": True}, "manual metric stored")


def cmd_learning(args):
    if args.action == "list":
        rows = sorted(load_learnings(ROOT), key=lambda r: (str(r.get("status") or ""), int(r.get("id") or 0)))
        return out(
            args,
            rows,
            "\n".join(
                f"#{r['id']} [{r['status']}, n={r.get('sample_size', 0)}] {r['statement']}"
                for r in rows
            )
            or "no learnings yet",
        )
    if args.action == "add":
        lp = learnings_path(ROOT)
        with file_lock(lp):
            rows = load_learnings(ROOT)
            lid = _next_id(rows)
            rows.append(
                {
                    "id": lid,
                    "statement": args.statement,
                    "evidence": json.loads(args.evidence) if args.evidence else [],
                    "sample_size": args.n or 0,
                    "status": "hypothesis",
                    "updated_at": utc_now_iso(),
                }
            )
            write_json_atomic(lp, rows)
        return out(args, {"learning": lid}, f"learning #{lid} added as hypothesis")
    if args.action == "update":
        if args.status == "rule" and (args.n or 0) < 5:
            raise CogError("overfitting guard: a heuristic becomes a rule only at n >= 5")
        lp = learnings_path(ROOT)
        with file_lock(lp):
            rows = load_learnings(ROOT)
            hit = next((r for r in rows if int(r.get("id") or -1) == args.id), None)
            if not hit:
                raise CogError(f"no learning #{args.id}")
            if args.status is not None:
                hit["status"] = args.status
            if args.n is not None:
                hit["sample_size"] = args.n
            if args.evidence is not None:
                hit["evidence"] = json.loads(args.evidence)
            hit["updated_at"] = utc_now_iso()
            write_json_atomic(lp, rows)
        return out(args, {"learning": args.id}, f"learning #{args.id} updated")


# ============================================================================ CLI
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="cog", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    sub = ap.add_subparsers(dest="group", required=True)

    ix = sub.add_parser("index", help="rebuild or validate episodes/catalog.json and config/*.json").add_subparsers(dest="cmd", required=True)
    ix.add_parser("rebuild", help="rebuild catalog.json from episodes/*/episode.json (preserving archived entries)").set_defaults(fn=cmd_index_rebuild)
    ix.add_parser("check", help="validate catalog.json, episode manifests, and config JSON files").set_defaults(fn=cmd_index_check)

    sub.add_parser("preflight", help="catalog, config, FFmpeg, Node, agy, YouTube token").set_defaults(fn=cmd_preflight)

    ep = sub.add_parser("episode", help="episodes").add_subparsers(dest="cmd", required=True)
    p = ep.add_parser("new", help="create an episode with clean ID YYYY-MM-DD-epNNN (tNNN/dryNNN)")
    p.add_argument("--kind", default="short", choices=["short", "trial", "dry_run"])
    p.add_argument("--prompt"); p.add_argument("--options", help='JSON, e.g. {"no_review":true,"publish":"schedule"}')
    p.add_argument("--duration", type=float); p.add_argument("--pillar", choices=list("ABCD")); p.set_defaults(fn=cmd_episode_new)
    p = ep.add_parser("status"); p.add_argument("id"); p.set_defaults(fn=cmd_episode_status)
    p = ep.add_parser("list"); p.add_argument("--all", action="store_true"); p.set_defaults(fn=cmd_episode_list)
    p = ep.add_parser("resume"); p.add_argument("id"); p.set_defaults(fn=cmd_episode_resume)
    p = ep.add_parser("set"); p.add_argument("id"); p.add_argument("--pillar", choices=list("ABCD"))
    p.add_argument("--duration", type=float); p.add_argument("--options", help="JSON merged into options")
    p.add_argument("--status", choices=["active", "awaiting_gate", "paused", "scheduled", "published", "abandoned"])
    p.set_defaults(fn=cmd_episode_set)
    p = ep.add_parser("delete", help="remove an obsolete dry run, trial or abandoned episode from catalog")
    p.add_argument("id"); p.add_argument("--yes", action="store_true"); p.set_defaults(fn=cmd_episode_delete)

    st = sub.add_parser("stage", help="stage runs").add_subparsers(dest="cmd", required=True)
    p = st.add_parser("start"); p.add_argument("id"); p.add_argument("stage", type=int, choices=range(1, 8))
    p.add_argument("--runner", default="claude", choices=["claude", "antigravity", "auto"]); p.add_argument("--conversation")
    p.add_argument("--notes"); p.add_argument("--force", action="store_true", help="redo an earlier step")
    p.set_defaults(fn=cmd_stage_start)
    p = st.add_parser("finish"); p.add_argument("id"); p.add_argument("stage", type=int, choices=range(1, 8))
    p.add_argument("--failed", action="store_true"); p.add_argument("--notes"); p.add_argument("--tokens")
    p.add_argument("--cost", type=float); p.add_argument("--conversation"); p.set_defaults(fn=cmd_stage_finish)

    p = sub.add_parser("validate", help="check a stage contract"); p.add_argument("id")
    p.add_argument("stage", type=int, choices=range(1, 8)); p.set_defaults(fn=cmd_validate)

    p = sub.add_parser("gate", help="pass, reject or show gates")
    p.add_argument("action", choices=["pass", "reject", "status"]); p.add_argument("id"); p.add_argument("gate", nargs="?")
    p.add_argument("--by", default="user", choices=["user", "auto"]); p.add_argument("--note"); p.set_defaults(fn=cmd_gate)

    tp = sub.add_parser("topic", help="topics and anti-repetition").add_subparsers(dest="cmd", required=True)
    p = tp.add_parser("add"); p.add_argument("--title", required=True); p.add_argument("--summary", required=True)
    p.add_argument("--pillar", choices=list("ABCD")); p.add_argument("--scores", help="JSON rubric scores with evidence")
    p.add_argument("--keywords", help="comma-separated or JSON array of keywords")
    p.add_argument("--concepts", help="comma-separated or JSON array of core concepts")
    p.add_argument("--episode"); p.set_defaults(fn=cmd_topic_add)
    p = tp.add_parser("list"); p.add_argument("episode"); p.set_defaults(fn=cmd_topic_list)
    p = tp.add_parser("score"); p.add_argument("topic_id", type=int); p.add_argument("--scores", required=True)
    p.add_argument("--episode"); p.set_defaults(fn=cmd_topic_score)
    p = tp.add_parser("similar"); p.add_argument("text"); p.add_argument("--episode"); p.add_argument("--limit", type=int, default=8)
    p.set_defaults(fn=cmd_topic_similar)
    p = tp.add_parser("select"); p.add_argument("topic_id", type=int); p.add_argument("episode")
    p.add_argument("--override", action="store_true"); p.add_argument("--note"); p.set_defaults(fn=cmd_topic_select)

    cl = sub.add_parser("claim", help="research claims").add_subparsers(dest="cmd", required=True)
    p = cl.add_parser("add"); p.add_argument("episode"); p.add_argument("--text", required=True)
    p.add_argument("--source", action="append", required=True, help="URL (repeatable)"); p.add_argument("--publisher")
    p.add_argument("--source-title"); p.add_argument("--confidence", default="high", choices=["high", "medium", "low"])
    p.add_argument("--beat"); p.set_defaults(fn=cmd_claim_add)
    p = cl.add_parser("list"); p.add_argument("episode"); p.set_defaults(fn=cmd_claim_list)
    p = cl.add_parser("drop"); p.add_argument("episode"); p.add_argument("claim_id", type=int)
    p.add_argument("--reason", required=True); p.set_defaults(fn=cmd_claim_drop)

    sub.add_parser("brief", help="channel brief from episodes/catalog.json and config/learnings.json").set_defaults(fn=cmd_brief)
    pl = sub.add_parser("pillar", help="pillar suggestion").add_subparsers(dest="cmd", required=True)
    p = pl.add_parser("suggest"); p.add_argument("--episode"); p.set_defaults(fn=cmd_pillar_suggest)

    vi = sub.add_parser("visual", help="visual fingerprint and anti-repetition").add_subparsers(dest="cmd", required=True)
    p = vi.add_parser("check", help="compare key frames with the last 5 Shorts (dHash)")
    p.add_argument("episode"); p.add_argument("--frames", nargs="+", required=True); p.set_defaults(fn=cmd_visual_check)
    p = vi.add_parser("set", help="store direction summary and key-frame hashes")
    p.add_argument("episode"); p.add_argument("--summary", required=True)
    p.add_argument("--frames", nargs="*"); p.add_argument("--characters", nargs="*"); p.set_defaults(fn=cmd_visual_set)

    p = sub.add_parser("asset", help="register a non-code file").add_subparsers(dest="cmd", required=True).add_parser("add")
    p.add_argument("path"); p.add_argument("--episode"); p.add_argument("--kind", required=True)
    p.add_argument("--origin", required=True, choices=["code", "cc0_stem", "elevenlabs", "font_ofl", "cc0_library", "royalty_free_library"])
    p.add_argument("--licence", required=True); p.set_defaults(fn=cmd_asset_add)

    p = sub.add_parser("voice", help="single English narrator config and paid generation log")
    p.add_argument("action", choices=["list", "add", "record-generation"]); p.add_argument("--role", choices=["narrator"])
    p.add_argument("--name"); p.add_argument("--voice-id"); p.add_argument("--model"); p.add_argument("--settings")
    p.add_argument("--dictionary"); p.add_argument("--episode"); p.add_argument("--voice-db-id", type=int)
    p.add_argument("--characters", type=int); p.add_argument("--credits", type=int); p.add_argument("--lock-hash")
    p.add_argument("--reason", default="initial"); p.set_defaults(fn=cmd_voice)

    qa = sub.add_parser("qa", help="QA results").add_subparsers(dest="cmd", required=True)
    p = qa.add_parser("record")
    p.add_argument("episode"); p.add_argument("--verdict", required=True, choices=["pass", "fail", "escalated"])
    p.add_argument("--checks"); p.add_argument("--findings"); p.set_defaults(fn=cmd_qa_record)
    p = qa.add_parser("resolve")
    p.add_argument("episode"); p.add_argument("--round", type=int, required=True)
    p.add_argument("--status", required=True, choices=["fixed", "wontfix"])
    p.add_argument("--severity", choices=["blocker", "major", "minor"]); p.set_defaults(fn=cmd_qa_resolve)

    p = sub.add_parser("video", help="register an upload").add_subparsers(dest="cmd", required=True).add_parser("add")
    p.add_argument("episode"); p.add_argument("--youtube-id", required=True); p.add_argument("--title", required=True)
    p.add_argument("--description"); p.add_argument("--tags", nargs="*"); p.add_argument("--privacy", default="private")
    p.add_argument("--publish-at"); p.add_argument("--receipt"); p.set_defaults(fn=cmd_video_add)

    me = sub.add_parser("metrics", help="analytics into episode metrics.json and catalog.json").add_subparsers(dest="cmd", required=True)
    p = me.add_parser("pull"); p.add_argument("--video"); p.add_argument("--window", choices=["48h", "7d", "28d"])
    p.add_argument("--force", action="store_true"); p.set_defaults(fn=cmd_metrics_pull)
    p = me.add_parser("manual"); p.add_argument("video"); p.add_argument("--stayed", type=float, required=True)
    p.add_argument("--note"); p.set_defaults(fn=cmd_metrics_manual)

    p = sub.add_parser("learning", help="playbook heuristics in config/learnings.json")
    p.add_argument("action", choices=["list", "add", "update"]); p.add_argument("--id", type=int)
    p.add_argument("--statement"); p.add_argument("--evidence"); p.add_argument("--n", type=int)
    p.add_argument("--status", choices=["hypothesis", "rule", "retired"]); p.set_defaults(fn=cmd_learning)
    return ap


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    try:
        args.fn(args)
    except CogError as e:
        if getattr(args, "json", False):
            print(json.dumps({"ok": False, "error": str(e)}))
        else:
            print(f"cog: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
