#!/usr/bin/env python3
"""cog — the Cog & Code episode and database manager.

The only write path to PostgreSQL (database `cogandcode`, role `cogandcode_app`). Claude Code and
Antigravity both call it; agents never run raw SQL. It also owns the stage contracts (`cog validate`).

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

from cogandcode.core.db import CogError, backup_dir, connect, pg_container
from cogandcode.core.env import load_env
from cogandcode.core.episodes import (ANIMATIC_DIR, is_v5, AGY_STAGES, EARLY_START, GATES, PUBLISH_STAGE, STAGE_NAMES, STAGES,
                                      episode_readme)
from cogandcode.core.paths import build_dir, episodes_dir, migrations_dir, repo_root

ROOT = repo_root()
MIGRATIONS = migrations_dir(ROOT)
EPISODES = episodes_dir(ROOT)
IST = dt.timezone(dt.timedelta(hours=5, minutes=30), "IST")

load_env(ROOT)
CONTAINER = pg_container()
BACKUP_DIR = backup_dir()

GATE_BEFORE_STAGE = {4: "topic_pick", 5: "script_lock", 9: None}  # final_approval: checked before the upload in 9  # stage N may start only after this gate passed
# Stage 3 rubric (weights in %): stories a smart viewer with no background can retell (`clarity`, the dinner-table
# test), not only mechanisms. Timeliness counts only inside `demand`, which needs evidence. Every score cites its
# evidence.
RUBRIC = {"story": 20, "clarity": 20, "curiosity": 15, "spectacle": 10, "demand": 10, "visual": 10,
          "evidence": 5, "originality": 5, "feasibility": 3, "policy": 2}
PILLAR_TARGET = {"A": 0.40, "B": 0.25, "C": 0.20, "D": 0.15}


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
    try:
        from decimal import Decimal
        if isinstance(o, Decimal):
            return float(o)
    except ImportError:
        pass
    return str(o)


def out(args, data, text: str | None = None) -> None:
    if args.json:
        print(json.dumps(data, default=jdefault, indent=1, ensure_ascii=False))
    else:
        print(text if text is not None else json.dumps(data, default=jdefault, indent=1, ensure_ascii=False))


def get_episode(cur, eid: str) -> dict:
    cur.execute("SELECT * FROM episodes WHERE id = %s", (eid,))
    row = cur.fetchone()
    if not row:
        raise CogError(f"No episode '{eid}'. List them with: cog episode list")
    return row


def episode_dir(ep: dict) -> Path:
    return ROOT / ep["folder_path"]


def touch(cur, eid: str) -> None:
    cur.execute("UPDATE episodes SET updated_at = now() WHERE id = %s", (eid,))


# ============================================================================ db
def ensure_migrations_table(cur) -> None:
    cur.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version text PRIMARY KEY, "
                "applied_at timestamptz NOT NULL DEFAULT now())")


def cmd_db_migrate(args):
    files = sorted(MIGRATIONS.glob("[0-9][0-9][0-9]_*.sql"))
    with connect() as conn, conn.cursor() as cur:
        ensure_migrations_table(cur)
        cur.execute("SELECT version FROM schema_migrations")
        done = {r["version"] for r in cur.fetchall()}
        pending = [f for f in files if f.stem not in done]
        conn.commit()
        if pending and not args.no_backup and done:
            do_backup(label=f"pre-{pending[0].stem}")
        applied = []
        for f in pending:
            with conn.transaction():
                cur.execute(f.read_text(encoding="utf-8"))
                cur.execute("INSERT INTO schema_migrations (version) VALUES (%s)", (f.stem,))
            applied.append(f.stem)
        if applied and not args.no_backup:
            do_backup(label=f"post-{applied[-1]}")
    out(args, {"applied": applied, "already": sorted(done)},
        "applied: " + (", ".join(applied) if applied else "nothing (up to date)"))


def pg_exec(argv: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", "exec", "-i", CONTAINER, *argv], **kw)


def do_backup(label: str = "manual") -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = now_ist().strftime("%Y%m%d-%H%M%S")
    path = BACKUP_DIR / f"cogandcode_{stamp}_{label}.dump"
    with open(path, "wb") as f:
        p = pg_exec(["pg_dump", "-U", "cogandcode_app", "-d", "cogandcode", "-Fc"], stdout=f, stderr=subprocess.PIPE)
    if p.returncode != 0 or path.stat().st_size == 0:
        path.unlink(missing_ok=True)
        raise CogError("pg_dump failed: " + p.stderr.decode(errors="replace"))
    return path


def cmd_db_backup(args):
    p = do_backup(args.label)
    out(args, {"backup": str(p), "bytes": p.stat().st_size}, f"backup written: {p} ({p.stat().st_size} bytes)")


def table_counts(dbname: str) -> dict:
    # exact counts (pg_stat may lag right after restore)
    q = ("SELECT string_agg(t || '=' || c, ',') FROM (SELECT table_name t, "
         "(xpath('/row/c/text()', query_to_xml('select count(*) as c from public.' || quote_ident(table_name), "
         "false, true, '')))[1]::text::int c FROM information_schema.tables WHERE table_schema='public' "
         "AND table_type='BASE TABLE' ORDER BY 1) x")
    p = pg_exec(["psql", "-U", "postgres", "-d", dbname, "-tAc", q], capture_output=True, text=True)
    if p.returncode != 0:
        raise CogError(p.stderr)
    return dict(kv.split("=") for kv in p.stdout.strip().split(",") if kv)


def cmd_db_restore_test(args):
    """Restore the newest (or given) backup into a scratch database and compare row counts.
    Uses the container's local superuser socket only to create and drop the scratch database."""
    dumps = sorted(BACKUP_DIR.glob("cogandcode_*.dump"))
    src = Path(args.file) if args.file else (dumps[-1] if dumps else do_backup("restore-test"))
    scratch = "cogandcode_restore_test"
    pg_exec(["psql", "-U", "postgres", "-qc", f"DROP DATABASE IF EXISTS {scratch}"], check=True, capture_output=True)
    pg_exec(["psql", "-U", "postgres", "-qc", f"CREATE DATABASE {scratch} OWNER cogandcode_app"], check=True,
            capture_output=True)
    try:
        with open(src, "rb") as f:
            p = pg_exec(["pg_restore", "-U", "cogandcode_app", "-d", scratch, "--no-owner", "--exit-on-error"],
                        stdin=f, capture_output=True)
        if p.returncode != 0:
            raise CogError("pg_restore failed: " + p.stderr.decode(errors="replace"))
        live, restored = table_counts("cogandcode"), table_counts(scratch)
    finally:
        pg_exec(["psql", "-U", "postgres", "-qc", f"DROP DATABASE IF EXISTS {scratch}"], capture_output=True)
    same = live == restored
    out(args, {"backup": str(src), "match": same, "live": live, "restored": restored},
        f"restore-test from {src.name}: {'OK, row counts match' if same else 'MISMATCH'}\n"
        + "\n".join(f"  {t}: live {live.get(t)} / restored {restored.get(t)}" for t in sorted(live)))
    if not same:
        sys.exit(1)


def cmd_db_prune(args):
    """Remove sources that no claim cites any more (left behind when an episode is deleted)."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM sources s WHERE NOT EXISTS (SELECT 1 FROM claim_sources cs WHERE cs.source_id = s.id)")
        n = cur.rowcount
        conn.commit()
    out(args, {"sources_removed": n}, f"pruned {n} unreferenced source(s)")


def cmd_db_status(args):
    ready = pg_exec(["pg_isready", "-q"]).returncode == 0
    data = {"pg_isready": ready}
    if ready:
        with connect() as conn, conn.cursor() as cur:
            ensure_migrations_table(cur)
            cur.execute("SELECT version, applied_at FROM schema_migrations ORDER BY version")
            data["migrations"] = cur.fetchall()
            cur.execute("SELECT * FROM v_open_episodes ORDER BY created_at")
            data["open_episodes"] = cur.fetchall()
            cur.execute("SELECT id, episode_id, stage, runner, started_at FROM stage_runs "
                        "WHERE status = 'running' AND started_at < now() - interval '6 hours'")
            data["stuck_stages"] = cur.fetchall()
    dumps = sorted(BACKUP_DIR.glob("cogandcode_*.dump"))
    data["last_backup"] = str(dumps[-1]) if dumps else None
    if args.json:
        return out(args, data)
    print(f"PostgreSQL: {'ready' if ready else 'DOWN'}")
    if ready:
        print("migrations:", ", ".join(m["version"] for m in data["migrations"]) or "none")
        print(f"open episodes: {len(data['open_episodes'])}")
        for e in data["open_episodes"]:
            print(f"  {e['id']}  stage {e['current_stage']} ({STAGE_NAMES.get(e['current_stage'], 'done')}), "
                  f"{e['status']}, gates: {e['gates']}")
        print(f"stuck stages: {len(data['stuck_stages'])}")
    print("last backup:", data["last_backup"] or "none")


def cmd_db_export(args):
    """Plain-SQL audit export of the core tables to .build/db_exports/ (gitignored)."""
    target = build_dir(ROOT) / "db_exports" / f"audit_{now_ist():%Y%m%d}.sql"
    target.parent.mkdir(parents=True, exist_ok=True)
    tables = ["episodes", "topics", "sources", "claims", "claim_sources", "videos", "assets", "episode_visuals"]
    argv = ["pg_dump", "-U", "cogandcode_app", "-d", "cogandcode", "--data-only", "--inserts", "--no-owner"]
    for t in tables:
        argv += ["-t", t]
    with open(target, "wb") as f:
        p = pg_exec(argv, stdout=f, stderr=subprocess.PIPE)
    if p.returncode:
        raise CogError(p.stderr.decode(errors="replace"))
    out(args, {"export": str(target)}, f"audit export: {target}")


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

    run("docker", ["docker", "ps", "--filter", f"name={CONTAINER}", "--format", "{{.Status}}"],
        ok=lambda p: "Up" in p.stdout)
    run("postgres", ["docker", "exec", CONTAINER, "pg_isready"])
    run("ffmpeg", ["ffmpeg", "-hide_banner", "-buildconf"], ok=lambda p: "libx264" in p.stdout,
        show=lambda p: "libx264 " + ("yes" if "libx264" in p.stdout else "MISSING"))
    run("node", ["node", "--version"])
    run("agy", ["agy", "--version"], ok=lambda p: p.returncode == 0)
    run("agy_models", ["agy", "models"], ok=lambda p: bool(p.stdout.strip()),
        show=lambda p: (p.stdout.strip().splitlines() or ["(no models listed — see SETUP.md, Antigravity)"])[0])
    tok = Path(os.environ.get("YT_TOKEN_PATH", Path.home() / ".config" / "cog-and-code" / "token.json"))
    if tok.exists():
        age = (dt.datetime.now() - dt.datetime.fromtimestamp(tok.stat().st_mtime)).days
        checks["youtube_token"] = {"ok": age < 6, "detail": f"token age {age} d (Testing-mode tokens expire at 7 d)"}
    else:
        checks["youtube_token"] = {"ok": False, "detail": f"no token at {tok}"}
    sk = ROOT / ".claude" / "skills"
    checks["skills_junction"] = {
        "ok": sk.exists() and (sk / "producer" / "SKILL.md").is_file(),
        "detail": str(sk.resolve()) if sk.exists() else "missing: run cmd /c mklink /J .claude\\skills .agents\\skills",
    }
    if checks["postgres"]["ok"]:
        try:
            with connect() as conn, conn.cursor() as cur:
                cur.execute("SELECT count(*) AS n FROM schema_migrations")
                checks["schema"] = {"ok": cur.fetchone()["n"] > 0, "detail": "migrations applied"}
        except Exception as e:  # noqa: BLE001
            checks["schema"] = {"ok": False, "detail": str(e)[:120]}
    required = ["docker", "postgres", "ffmpeg", "node", "schema"]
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
def slugify(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s[:48] or "untitled"


def cmd_episode_new(args):
    today = now_ist().date()
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM episodes WHERE kind = %s", (args.kind,))
        n = cur.fetchone()["n"] + 1
        prefix = {"short": "ep", "trial": "t", "dry_run": "dry"}[args.kind]
        slug = slugify(args.slug)
        eid = f"{today.isoformat()}-{prefix}{n:03d}-{slug}"
        folder = Path("episodes") / eid
        opts = json.loads(args.options) if args.options else {}
        cur.execute("INSERT INTO episodes (id, slug, kind, folder_path, prompt, options, duration_target_s, pillar) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                    (eid, slug, args.kind, folder.as_posix(), args.prompt, json.dumps(opts), args.duration,
                     args.pillar))
        # gate modes: the run plan's explicit modes (cog-conductor validates them); otherwise topic pick is auto
        # and the other two pause
        modes = {"topic_pick": "pause" if opts.get("pick_topic") else "auto",
                 "script_lock": "auto" if opts.get("no_review") else "pause",
                 "final_approval": "auto" if opts.get("no_review") else "pause"}
        modes.update({g: m for g, m in (opts.get("gates") or {}).items() if g in modes and m in ("auto", "pause")})
        for g in GATES:
            cur.execute("INSERT INTO gates (episode_id, gate, mode) VALUES (%s,%s,%s)", (eid, g, modes[g]))
        conn.commit()
    d = ROOT / folder
    for s in STAGES.values():
        (d / s).mkdir(parents=True, exist_ok=True)
    (d / "render").mkdir(exist_ok=True)
    (d / "README.md").write_text(episode_readme(eid), encoding="utf-8", newline="\n")
    out(args, {"id": eid, "folder": folder.as_posix(), "gates": modes}, f"episode created: {eid}\nfolder: {folder}")


def episode_summary(cur, eid: str) -> dict:
    ep = get_episode(cur, eid)
    cur.execute("SELECT gate, mode, status, decided_by, decided_at, note FROM gates WHERE episode_id=%s ORDER BY id",
                (eid,))
    gates = cur.fetchall()
    cur.execute("SELECT stage, runner, status, attempt, started_at, finished_at, notes FROM stage_runs "
                "WHERE episode_id=%s ORDER BY id", (eid,))
    runs = cur.fetchall()
    topic = None
    if ep["topic_id"]:
        cur.execute("SELECT id, title, total_score FROM topics WHERE id=%s", (ep["topic_id"],))
        topic = cur.fetchone()
    return {"episode": ep, "topic": topic, "gates": gates, "runs": runs, "next": next_action(ep, gates, runs)}


def next_action(ep, gates, runs) -> str:
    if ep["status"] in ("published", "abandoned"):
        return "none (episode closed)" + ("; retro due" if ep["retro_due"] else "")
    s = ep["current_stage"]
    if s > PUBLISH_STAGE:
        return "done; retros at +48 h and +7 d"
    stop = (ep.get("options") or {}).get("stop_after")
    if stop and s > int(stop):
        return (f"stopped after stage {stop} ({STAGE_NAMES[int(stop)]}) as the prompt asked; to continue: "
                f"cog episode set {ep['id']} --options '{{\"stop_after\": null}}'")
    g = {x["gate"]: x for x in gates}
    need = GATE_BEFORE_STAGE.get(s)
    if need and g[need]["status"] != "passed":
        return f"gate '{need}' must pass before stage {s} ({STAGE_NAMES[s]}): cog gate pass {ep['id']} {need}"
    if s == PUBLISH_STAGE and g["final_approval"]["status"] != "passed":
        return "stage 9 writes metadata, then needs 'final_approval' before upload"
    running = [r for r in runs if r["stage"] == s and r["status"] == "running"]
    if running:
        return f"stage {s} ({STAGE_NAMES[s]}) is running (attempt {running[-1]['attempt']})"
    return f"start stage {s} ({STAGE_NAMES[s]}): cog stage start {ep['id']} {s} --runner claude|antigravity"


def cmd_episode_status(args):
    with connect() as conn, conn.cursor() as cur:
        data = episode_summary(cur, args.id)
    if args.json:
        return out(args, data)
    ep = data["episode"]
    print(f"{ep['id']}  [{ep['kind']}]  status {ep['status']}, stage {ep['current_stage']} "
          f"({STAGE_NAMES.get(ep['current_stage'], 'done')}), pillar {ep['pillar'] or '-'}")
    if data["topic"]:
        print(f"topic: {data['topic']['title']} (score {data['topic']['total_score']})")
    print("gates: " + ", ".join(f"{g['gate']}={g['status']}({g['mode']})" for g in data["gates"]))
    for r in data["runs"]:
        print(f"  stage {r['stage']} {STAGE_NAMES[r['stage']]:<9} {r['runner']:<11} {r['status']:<9} "
              f"attempt {r['attempt']}  {r['notes'] or ''}")
    print("next:", data["next"])


def cmd_episode_list(args):
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT id, kind, status, current_stage, pillar, created_at FROM episodes "
                    + ("" if args.all else "WHERE status NOT IN ('published','abandoned') ")
                    + "ORDER BY created_at")
        rows = cur.fetchall()
    out(args, rows, "\n".join(f"{r['id']}  {r['kind']:<10} {r['status']:<13} stage {r['current_stage']}"
                              for r in rows) or "no episodes")


def cmd_episode_set(args):
    fields = {}
    if args.pillar:
        fields["pillar"] = args.pillar
    if args.duration is not None:
        fields["duration_target_s"] = args.duration
    if args.status:
        fields["status"] = args.status
    if args.options:
        fields["options"] = json.dumps({**json.loads(args.options)})
    if not fields:
        raise CogError("nothing to set")
    with connect() as conn, conn.cursor() as cur:
        get_episode(cur, args.id)
        if "options" in fields:  # merge, don't replace
            cur.execute("UPDATE episodes SET options = options || %s::jsonb WHERE id=%s", (fields.pop("options"), args.id))
        if fields:
            sets = ", ".join(f"{k} = %s" for k in fields)
            cur.execute(f"UPDATE episodes SET {sets}, updated_at=now() WHERE id=%s", (*fields.values(), args.id))
        conn.commit()
    out(args, {"id": args.id, "set": list(fields) or ["options"]}, f"updated {args.id}")


def cmd_episode_delete(args):
    """Remove an obsolete episode's database rows. Only dry runs, trials or abandoned episodes, and
    never one with a registered upload. Gates, stage runs, claims, assets, QA runs and the visual fingerprint
    cascade; the episode's own topics are removed too; the paid-voice ledger is kept (its episode link is cleared).
    The episode folder is not touched."""
    with connect() as conn, conn.cursor() as cur:
        ep = get_episode(cur, args.id)
        if ep["kind"] == "short" and ep["status"] != "abandoned":
            raise CogError(f"{args.id} is a live Short ({ep['status']}); set --status abandoned first if it is really obsolete")
        cur.execute("SELECT count(*) AS n FROM videos WHERE episode_id=%s", (args.id,))
        if cur.fetchone()["n"]:
            raise CogError(f"{args.id} has a registered upload; it is part of the channel's history and is never deleted")
        cur.execute("SELECT count(*) AS n FROM topics WHERE episode_id=%s", (args.id,))
        topics = cur.fetchone()["n"]
        if not args.yes:
            raise CogError(f"would delete {args.id} ({ep['kind']}, {ep['status']}) and its {topics} topic(s); add --yes")
        cur.execute("UPDATE episodes SET topic_id = NULL WHERE id=%s", (args.id,))
        cur.execute("DELETE FROM topics WHERE episode_id=%s", (args.id,))
        cur.execute("DELETE FROM episodes WHERE id=%s", (args.id,))
        cur.execute("DELETE FROM sources s WHERE NOT EXISTS (SELECT 1 FROM claim_sources cs WHERE cs.source_id = s.id)")  # sources only its claims cited
        conn.commit()
    out(args, {"deleted": args.id, "topics": topics},
        f"deleted {args.id} and {topics} topic(s); the folder {ep['folder_path']} was left in place")


def cmd_episode_resume(args):
    with connect() as conn, conn.cursor() as cur:
        data = episode_summary(cur, args.id)
    ep = data["episode"]
    d = episode_dir(ep)
    present = {s: sorted(p.name for p in (d / f).iterdir()) if (d / f).exists() else [] for s, f in STAGES.items()}
    payload = {"id": ep["id"], "next": data["next"], "options": ep["options"], "files": present,
               "prompt": ep["prompt"]}
    out(args, payload, f"resume {ep['id']}\nnext: {data['next']}\noptions: {json.dumps(ep['options'])}\n"
        + "\n".join(f"  {STAGES[s]}: {', '.join(v) or '-'}" for s, v in present.items()))


# ============================================================================ stages
def cmd_stage_start(args):
    stage = args.stage
    if args.runner == "antigravity" and stage not in AGY_STAGES:
        raise CogError(f"stage {stage} ({STAGE_NAMES[stage]}) is Claude Code only; Antigravity may run "
                       f"{', '.join(map(str, sorted(AGY_STAGES)))} (stages 1-2 are automatic).")
    with connect() as conn, conn.cursor() as cur:
        ep = get_episode(cur, args.id)
        if stage <= PUBLISH_STAGE and not args.force:
            early = stage in EARLY_START and ep["current_stage"] >= EARLY_START[stage]
            if stage > ep["current_stage"] and not early:
                raise CogError(f"stage {stage} can't start: the episode is at stage {ep['current_stage']}. "
                               f"Validate earlier stages first (cog stage finish …).")
            need = GATE_BEFORE_STAGE.get(EARLY_START[stage] if early else stage)
            if need:
                cur.execute("SELECT status FROM gates WHERE episode_id=%s AND gate=%s", (args.id, need))
                if cur.fetchone()["status"] != "passed":
                    raise CogError(f"gate '{need}' has not passed; stage {stage} can't start.")
        cur.execute("UPDATE stage_runs SET status='superseded', finished_at=now() "
                    "WHERE episode_id=%s AND stage=%s AND status='running'", (args.id, stage))
        cur.execute("SELECT coalesce(max(attempt),0)+1 AS a FROM stage_runs WHERE episode_id=%s AND stage=%s",
                    (args.id, stage))
        attempt = cur.fetchone()["a"]
        cur.execute("INSERT INTO stage_runs (episode_id, stage, runner, attempt, agy_conversation_id, notes) "
                    "VALUES (%s,%s,%s,%s,%s,%s) RETURNING id", (args.id, stage, args.runner, attempt,
                                                                args.conversation, args.notes))
        rid = cur.fetchone()["id"]
        cur.execute("UPDATE episodes SET status='active', updated_at=now() WHERE id=%s AND status<>'scheduled'",
                    (args.id,))
        conn.commit()
    if stage in STAGES:
        (ROOT / ep["folder_path"] / STAGES[stage]).mkdir(parents=True, exist_ok=True)
    out(args, {"run_id": rid, "attempt": attempt}, f"stage {stage} ({STAGE_NAMES[stage]}) started, attempt {attempt}, "
        f"runner {args.runner}")


def cmd_stage_finish(args):
    with connect() as conn, conn.cursor() as cur:
        ep = get_episode(cur, args.id)
        cur.execute("SELECT * FROM stage_runs WHERE episode_id=%s AND stage=%s AND status='running' "
                    "ORDER BY id DESC LIMIT 1", (args.id, args.stage))
        run = cur.fetchone()
        if not run:
            raise CogError(f"no running stage {args.stage} for {args.id}; start it with cog stage start")
        if args.failed:
            result, status = {"ok": False, "errors": [args.notes or "reported failed by runner"]}, "failed"
        else:
            result = validate(cur, ep, args.stage)
            status = "validated" if result["ok"] else "invalid"
        cur.execute("UPDATE stage_runs SET status=%s, finished_at=now(), validation=%s, tokens=coalesce(%s, tokens), "
                    "cost_usd=coalesce(%s, cost_usd), agy_conversation_id=coalesce(%s, agy_conversation_id), "
                    "notes=coalesce(%s, notes) WHERE id=%s",
                    (status, json.dumps(result), args.tokens, args.cost, args.conversation, args.notes, run["id"]))
        if status == "validated" and args.stage <= PUBLISH_STAGE and ep["current_stage"] == args.stage:
            nxt = args.stage + 1
            # a stage that ran early beside earlier ones (the thumbnail beside audio and animation) and already
            # validated is skipped over
            while nxt in EARLY_START:
                cur.execute("SELECT status FROM stage_runs WHERE episode_id=%s AND stage=%s ORDER BY id DESC LIMIT 1",
                            (args.id, nxt))
                last = cur.fetchone()
                if not last or last["status"] != "validated":
                    break
                nxt += 1
            cur.execute("UPDATE episodes SET current_stage=%s, updated_at=now() WHERE id=%s", (nxt, args.id))
            # pause on a gate that is set to pause
            gate = GATE_BEFORE_STAGE.get(nxt)
            if gate:
                cur.execute("SELECT mode, status FROM gates WHERE episode_id=%s AND gate=%s", (args.id, gate))
                g = cur.fetchone()
                if g["status"] != "passed" and g["mode"] == "pause":
                    cur.execute("UPDATE episodes SET status='awaiting_gate' WHERE id=%s", (args.id,))
        conn.commit()
    out(args, {"status": status, **result},
        f"stage {args.stage} ({STAGE_NAMES[args.stage]}): {status.upper()}"
        + ("" if result["ok"] else "\n  - " + "\n  - ".join(result["errors"])))
    if status != "validated":
        sys.exit(2)


# ---------------------------------------------------------------------------- contracts
def _need_file(d: Path, rel: str, errors: list):
    """A contract checks that the deliverable exists and is not empty. Quality is judged by checks and judges,
    never by byte counts or keywords (plan revision 3, section I item 8)."""
    p = d / rel
    if not p.exists():
        errors.append(f"missing {rel}")
        return None
    if p.stat().st_size == 0:
        errors.append(f"{rel} is empty")
    return p


def _need_any(d: Path, rels: tuple, errors: list):
    """The first of several accepted names (a renamed deliverable keeps its old name valid for old episodes)."""
    for rel in rels:
        if (d / rel).exists():
            return _need_file(d, rel, errors)
    errors.append(f"missing {rels[0]}")
    return None


def _need_thumbnail(d: Path, errors: list, final: bool = False):
    """The stage 7 deliverable as later stages need it: the file plus a passing automated report. From QA on
    (final=True) no check may still be deferred: a thumbnail built beside animation is re-checked on the render."""
    _need_file(d, "07_thumbnail/thumbnail.jpg", errors)
    rep = _need_json(d, "07_thumbnail/thumbnail_report.json", errors)
    if rep is not None and rep.get("verdict") != "pass":
        errors.append("07_thumbnail/thumbnail_report.json is not 'pass' (cog-thumb check)")
    if final and rep is not None and rep.get("deferred"):
        errors.append(f"thumbnail checks still deferred ({', '.join(rep['deferred'])}): re-run cog-thumb check now "
                      "that the render exists")


def _need_thumbnail_stage(d: Path, errors: list):
    """Stage 7 contract (docs/standards/thumbnail-standard.md): brief, 3+ distinct designed concepts, the picked
    render and passing automated checks. The owner judges the design at final_approval (no separate critic)."""
    _need_file(d, "07_thumbnail/brief.md", errors)
    _need_file(d, "07_thumbnail/concepts.md", errors)
    spec = _need_json(d, "07_thumbnail/thumbnail.json", errors)
    if spec is not None:
        designs = spec.get("designs") or []
        if len(designs) < 3:
            errors.append(f"thumbnail.json has {len(designs)} designs; at least 3 distinct concepts are required")
        for v in designs:
            if not (d / "07_thumbnail" / "designs" / v.get("name", "?") / "index.html").exists():
                errors.append(f"design '{v.get('name')}' has no designs/{v.get('name')}/index.html")
    _need_thumbnail(d, errors)


def _title_repeats_thumbnail(d: Path, title: str) -> list:
    """The title and the thumbnail text must work together, not repeat each other."""
    p = d / "07_thumbnail" / "thumbnail.json"
    if not p.exists() or not title:
        return []
    spec = json.loads(p.read_text(encoding="utf-8"))
    pick = next((v for v in spec.get("designs", []) if v.get("name") == spec.get("pick")), None)
    head = " ".join((pick or {}).get("headline", [])).lower()
    norm = lambda x: " ".join(re.sub(r"[^a-z0-9 ]", " ", x.lower()).split())
    if head and norm(head) and norm(head) in norm(title):
        return [f"the title repeats the thumbnail text ('{head}'); make them complement each other"]
    return []


def _need_json(d: Path, rel: str, errors: list):
    p = _need_file(d, rel, errors)
    if p is None:
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        errors.append(f"{rel} is not valid JSON: {e}")
        return None


def _gate(cur, eid, gate):
    cur.execute("SELECT * FROM gates WHERE episode_id=%s AND gate=%s", (eid, gate))
    return cur.fetchone()


def validate(cur, ep: dict, stage: int) -> dict:
    d = episode_dir(ep)
    eid = ep["id"]
    e: list[str] = []
    opts = ep["options"] or {}
    if stage == 1:
        _need_file(d, "01_analysis/channel_brief.md", e)
    elif stage == 2:
        _need_file(d, "02_pillar/pillar_decision.md", e)
        if not ep["pillar"]:
            e.append("episode pillar is not set in the database (cog episode set <id> --pillar X)")
    elif stage == 3:
        _need_file(d, "03_research/topic_candidates.md", e)
        _need_file(d, "03_research/research_dossier.md", e)
        if not ep["topic_id"]:
            e.append("no topic selected in the database (cog topic select <topic_id> <episode>)")
        cur.execute("SELECT c.id, count(cs.source_id) AS n FROM claims c LEFT JOIN claim_sources cs ON cs.claim_id=c.id "
                    "WHERE c.episode_id=%s GROUP BY c.id", (eid,))
        claims = cur.fetchall()
        if len(claims) < 3:
            e.append(f"only {len(claims)} claims recorded; the dossier's claims table must be in the DB (cog claim add)")
        unsourced = [c["id"] for c in claims if c["n"] == 0]
        if unsourced:
            e.append(f"claims without a source: {unsourced}")
        cur.execute("SELECT count(DISTINCT s.id) AS n FROM sources s JOIN claim_sources cs ON cs.source_id=s.id "
                    "JOIN claims c ON c.id=cs.claim_id WHERE c.episode_id=%s", (eid,))
        if cur.fetchone()["n"] < 2:
            e.append("fewer than 2 independent sources (two-source rule)")
    elif stage == 4:
        _need_file(d, "04_script/story.md", e)
        sp = _need_file(d, "04_script/script.md", e)
        if opts.get("plan_version", 1) >= 2:
            # the episode's north star (plan revision 3): every later stage and worker reads it first
            _need_file(d, "04_script/direction.md", e)
        sb = _need_json(d, "04_script/storyboard.json", e)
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
        if not ep["duration_target_s"]:
            e.append("duration_target_s is not set (cog episode set <id> --duration N)")
        if is_v5(opts):
            e.extend(v5_picture_problems(d))
        # The script_lock gate sits between stages 4 and 5 (enforced by `stage start 5`). Here we only
        # check that a lock, if one exists, still matches the file.
        g = _gate(cur, eid, "script_lock")
        if g and g["status"] == "passed" and sp and g["script_hash"] != sha256_file(sp):
            e.append("script.md changed after the lock; re-lock it (cog gate pass … script_lock) before audio")
    elif stage == 5:
        g = _gate(cur, eid, "script_lock")
        sp = d / "04_script" / "script.md"
        if not g or g["status"] != "passed":
            e.append("script_lock gate has not passed")
        elif sp.exists() and g["script_hash"] != sha256_file(sp):
            e.append("script.md changed after the lock; audio must be regenerated from a re-locked script")
        _need_file(d, "05_audio/mix/mix.wav", e)
        if not opts.get("wordless"):
            _need_json(d, "05_audio/voice/voice_timeline.json", e)
            _need_file(d, "05_audio/voice/captions.srt", e)
            cur.execute("SELECT count(*) AS n FROM voice_generations WHERE episode_id=%s", (eid,))
            if cur.fetchone()["n"] == 0:
                e.append("no voice_generations row (paid generation must be recorded)")
        cur.execute("SELECT count(*) AS n FROM assets WHERE episode_id=%s AND kind IN ('mix','voice','sfx','bgm')", (eid,))
        if cur.fetchone()["n"] == 0:
            e.append("no audio assets registered (cog asset add)")
    elif stage == 6:
        _need_any(d, ("06_animation/shot_plan.md", "06_animation/style_brief.md"), e)
        _need_file(d, "06_animation/scenes/index.html", e)
        _need_file(d, "render/draft.mp4", e)
        if is_v5(opts):
            e.extend(v5_machine_checks(d, "draft"))
        cur.execute("SELECT count(*) AS n FROM episode_visuals WHERE episode_id=%s", (eid,))
        if cur.fetchone()["n"] == 0:
            e.append("no episode_visuals row (cog visual set …)")
    elif stage == 7:
        _need_thumbnail_stage(d, e)
        cur.execute("SELECT count(*) AS n FROM assets WHERE episode_id=%s AND kind='thumbnail' AND path LIKE %s",
                    (eid, "%/07_thumbnail/thumbnail.jpg"))
        if cur.fetchone()["n"] == 0:
            e.append("thumbnail.jpg is not registered (cog asset add … --kind thumbnail --origin code)")
    elif stage == 8:
        _need_file(d, "08_qa/qa_report.md", e)
        _need_json(d, "08_qa/checks.json", e)
        cur.execute("SELECT verdict FROM qa_runs WHERE episode_id=%s ORDER BY id DESC LIMIT 1", (eid,))
        r = cur.fetchone()
        if not r or r["verdict"] != "pass":
            e.append("latest qa_run is not 'pass' (cog qa record …)")
        cur.execute("SELECT count(*) AS n FROM qa_findings f JOIN qa_runs q ON q.id=f.qa_run_id "
                    "WHERE q.episode_id=%s AND f.status='open' AND f.severity IN ('blocker','major')", (eid,))
        if cur.fetchone()["n"]:
            e.append("open blocker/major QA findings remain")
        _need_file(d, "render/final.mp4", e)
        _need_thumbnail(d, e, final=True)
    elif stage == 9:
        md = _need_json(d, "09_publish/metadata.json", e)
        if md:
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
                e.append("metadata needs the thumbnail path (07_thumbnail/thumbnail.jpg)")
            e.extend(_title_repeats_thumbnail(d, t))
        _need_thumbnail(d, e, final=True)
        g = _gate(cur, eid, "final_approval")
        if g["status"] != "passed":
            e.append("final_approval gate has not passed")
        if opts.get("publish", "schedule") != "none":
            cur.execute("SELECT count(*) AS n FROM videos WHERE episode_id=%s", (eid,))
            if cur.fetchone()["n"] == 0:
                e.append("no videos row (cog video add …) — upload not registered")
    elif stage == 10:
        _need_file(d, "retro.md", e)
    return {"ok": not e, "stage": stage, "errors": e}


def cmd_validate(args):
    with connect() as conn, conn.cursor() as cur:
        ep = get_episode(cur, args.id)
        r = validate(cur, ep, args.stage)
    out(args, r, f"stage {args.stage} ({STAGE_NAMES[args.stage]}) contract: " + ("PASS" if r["ok"] else "FAIL")
        + ("" if r["ok"] else "\n  - " + "\n  - ".join(r["errors"])))
    if not r["ok"]:
        sys.exit(2)


# ============================================================================ gates
# The script lock needs the fresh viewer's cold read of the script (from plan_version 3; the `viewer` agent writes
# it). From v5 (plan_version 5) it also needs stages 4b and 4c: a scene plan that passes plan_check and an animatic
# that passes the motion gate and has a frame review, because the owner's lock is given on the animatic.
SCRIPT_REVIEW = "04_script/viewer_read.json"
SCENE_PLAN = "04_script/scene_plan.json"
ANIMATIC = f"{ANIMATIC_DIR}/animatic.mp4"
ANIMATIC_MOTION = f"{ANIMATIC_DIR}/motion.json"
ANIMATIC_REVIEW = f"{ANIMATIC_DIR}/frame_review.json"


def v5_machine_checks(d: Path, render: str) -> list[str]:
    """The phase 1d machine checks (plan of record step 6) for the render named `render` (animatic, draft): the framing
    check on the scene plan, then the acting check and the lip-sync score on `04b_animatic/acting_log_<render>.jsonl`
    (written by `direct.mjs render|log`). Each failure names the command that shows all of them."""
    from cogandcode.qa import acting_check, framing

    errs: list[str] = []
    sp = d / SCENE_PLAN
    if not sp.exists():
        return errs                                      # the missing plan is reported by the caller
    try:
        fails, _ = framing.check(sp)
    except Exception as ex:
        fails = [f"framing could not read the plan: {ex}"]
    if fails:
        errs.append(f"{SCENE_PLAN} fails the framing check ({len(fails)}): {fails[0]}" + (" …" if len(fails) > 1 else "")
                    + " (python -m cogandcode.qa.framing)")
    log = d / ANIMATIC_DIR / f"acting_log_{render}.jsonl"
    if not log.exists():
        errs.append(f"{ANIMATIC_DIR}/acting_log_{render}.jsonl is missing (node render/v5/director/direct.mjs log episodes/{d.name} --name {render})")
        return errs
    try:
        plan = json.loads(sp.read_text(encoding="utf-8"))
        words = d / plan["words"] if plan.get("words") else None
        rep = acting_check.check(log, words if words and words.exists() else None, sp)
    except Exception as ex:
        rep = {"fails": [f"acting check could not read the log: {ex}"]}
    if rep["fails"]:
        errs.append(f"{log.name} fails the acting check ({len(rep['fails'])}): {rep['fails'][0]}"
                    + (" …" if len(rep["fails"]) > 1 else "") + f" (cog-acting {log.name} --words … --plan …)")
    return errs


def v5_picture_problems(d: Path, owner: bool = False) -> list[str]:
    """What stages 4b and 4c must hold before stage 4 finishes and before script_lock (v5 only).
    A 'revise' frame review blocks an auto lock; the owner may lock over it after watching the animatic."""
    from cogandcode.qa.plan_check import check as plan_check

    errs: list[str] = []
    sp = _need_file(d, SCENE_PLAN, errs)
    if sp is not None:
        try:
            fails, _warns = plan_check(sp)
        except Exception as ex:  # a malformed plan is a failed plan
            fails = [f"plan_check could not read it: {ex}"]
        if fails:
            errs.append(f"{SCENE_PLAN} fails plan_check ({len(fails)}): {fails[0]}"
                        + (" …" if len(fails) > 1 else "") + " (python -m cogandcode.qa.plan_check)")
    errs.extend(v5_machine_checks(d, "animatic"))
    _need_file(d, ANIMATIC, errs)
    m = _need_json(d, ANIMATIC_MOTION, errs)
    if m is not None and (not isinstance(m, dict) or m.get("verdict") != "PASS"):
        errs.append(f"{ANIMATIC_MOTION}: the motion gate did not PASS (cog-motion {ANIMATIC} --out {ANIMATIC_MOTION})")
    rev = _need_json(d, ANIMATIC_REVIEW, errs)
    if rev is not None:
        verdict = str(rev.get("verdict", "")).lower() if isinstance(rev, dict) else ""
        if verdict not in ("pass", "revise"):
            errs.append(f"{ANIMATIC_REVIEW}: verdict must be 'pass' or 'revise' (the frame-reviewer agent writes it)")
        elif verdict == "revise" and not owner:
            errs.append(f"{ANIMATIC_REVIEW}: blockers or majors are open; fix them and get the re-check "
                        "(or the owner may pass the gate with --by user after watching the animatic)")
    return errs


def lock_problems(d: Path, opts: dict, owner: bool = False) -> list[str]:
    """What is missing before script_lock. A 'revise' verdict blocks an auto pass; the owner (--by user) may
    still pass over it after reading the review, but never over a missing review."""
    if opts.get("plan_version", 1) < 3:
        return []
    errs: list[str] = []
    rev = _need_json(d, SCRIPT_REVIEW, errs)
    if rev is not None:
        verdict = str(rev.get("verdict", "")).lower() if isinstance(rev, dict) else ""
        if verdict not in ("pass", "revise"):
            errs.append(f"{SCRIPT_REVIEW}: verdict must be 'pass' or 'revise' (the viewer agent writes it)")
        elif verdict == "revise" and not owner:
            errs.append(f"{SCRIPT_REVIEW}: the viewer got lost or found jargon; fix the script and get a fresh read "
                        "(or the owner may pass the gate with --by user after reading it)")
    if is_v5(opts):
        errs.extend(v5_picture_problems(d, owner=owner))
    return errs


def cmd_gate(args):
    with connect() as conn, conn.cursor() as cur:
        ep = get_episode(cur, args.id)
        if args.action == "status":
            cur.execute("SELECT gate, mode, status, decided_by, decided_at, note FROM gates WHERE episode_id=%s "
                        "ORDER BY id", (args.id,))
            rows = cur.fetchall()
            return out(args, rows, "\n".join(f"{r['gate']}: {r['status']} (mode {r['mode']}"
                                             f"{', by ' + r['decided_by'] if r['decided_by'] else ''})" for r in rows))
        if args.gate not in GATES:
            raise CogError(f"unknown gate {args.gate}; one of {', '.join(GATES)}")
        g = _gate(cur, args.id, args.gate)
        if args.action == "pass" and args.by == "auto" and g["mode"] == "pause":
            raise CogError(f"gate {args.gate} is set to pause for the user; only --by user can pass it")
        script_hash = None
        if args.gate == "script_lock" and args.action == "pass":
            problems = lock_problems(episode_dir(ep), ep["options"] or {}, owner=args.by == "user")
            if problems:
                raise CogError("script_lock is not ready (the viewer's cold read; from v5 also the scene plan and the animatic):\n  "
                               + "\n  ".join(problems))
            sp = episode_dir(ep) / "04_script" / "script.md"
            if not sp.exists():
                raise CogError("04_script/script.md does not exist; nothing to lock")
            script_hash = sha256_file(sp)
        status = "passed" if args.action == "pass" else "rejected"
        cur.execute("UPDATE gates SET status=%s, decided_by=%s, decided_at=now(), note=%s, "
                    "script_hash=coalesce(%s, script_hash) WHERE episode_id=%s AND gate=%s",
                    (status, args.by, args.note, script_hash, args.id, args.gate))
        if status == "passed":
            cur.execute("UPDATE episodes SET status='active', updated_at=now() WHERE id=%s AND status='awaiting_gate'",
                        (args.id,))
        conn.commit()
    out(args, {"gate": args.gate, "status": status, "script_hash": script_hash},
        f"gate {args.gate}: {status}" + (f" (script sha256 {script_hash[:12]}…)" if script_hash else ""))


# ============================================================================ topics, claims
def total_score(scores: dict) -> float:
    """Weighted total out of 100. Each criterion is {"score": 0-10, "evidence": "<url or concrete fact>"}:
    a score without its evidence is refused (plan section B)."""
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
    return round(sum(vals[k] * w / 10 for k, w in RUBRIC.items()), 2)  # 0-100


def cmd_topic_add(args):
    scores = json.loads(args.scores) if args.scores else {}
    tot = total_score(scores) if scores else None
    with connect() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO topics (title, pillar, mechanism_summary, scores, total_score, episode_id) "
                    "VALUES (%s,%s,%s,%s,%s,%s) RETURNING id", (args.title, args.pillar, args.summary,
                                                                json.dumps(scores), tot, args.episode))
        tid = cur.fetchone()["id"]
        conn.commit()
    out(args, {"topic_id": tid, "total_score": tot}, f"topic {tid} added (score {tot})")


def cmd_topic_list(args):
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT id, title, pillar, status, total_score FROM topics WHERE episode_id=%s "
                    "ORDER BY total_score DESC NULLS LAST, id", (args.episode,))
        rows = cur.fetchall()
    out(args, rows, "\n".join(f"#{r['id']} [{r['status']}] {r['total_score'] or '-'}/100 {r['pillar'] or '-'}  {r['title']}"
                              for r in rows) or "no topics for this episode")


def similar_topics(cur, text: str, exclude_episode: str | None = None, limit: int = 8):
    cur.execute("""
        WITH recent AS (
            SELECT t.* FROM topics t
            JOIN episodes e ON e.id = t.episode_id AND e.kind = 'short' AND e.status <> 'abandoned'
            WHERE t.status IN ('selected','used') AND (t.episode_id IS DISTINCT FROM %(ex)s)
            ORDER BY t.created_at DESC LIMIT 60),
        q AS (  -- OR of the query's lexemes, so paraphrases still score
            SELECT CASE WHEN numnode(plainto_tsquery('english', %(q)s)) = 0 THEN NULL
                        ELSE replace(plainto_tsquery('english', %(q)s)::text, ' & ', ' | ')::tsquery END AS tsq)
        SELECT id, title, status, episode_id,
               round(greatest(similarity(mechanism_summary, %(q)s), similarity(title, %(q)s))::numeric, 3) AS trgm,
               round(coalesce(ts_rank_cd(search, q.tsq, 2|32), 0)::numeric, 3) AS fts
        FROM recent, q
        ORDER BY greatest(similarity(mechanism_summary, %(q)s), similarity(title, %(q)s)) DESC
        LIMIT %(lim)s""", {"q": text, "ex": exclude_episode, "lim": limit})
    rows = cur.fetchall()
    for r in rows:
        # Thresholds calibrated by tests/test_topic_similarity.py (unrelated <= 0.15 trgm / 0.005 fts;
        # loose paraphrase ~0.24 / 0.023; near-duplicate ~0.46 / 0.05). The Researcher still reads every
        # flagged match: the rule is "same core mechanism", which no score decides alone.
        r["flag"] = "too_close" if (r["trgm"] >= 0.40 or r["fts"] >= 0.04) else (
            "read_manually" if (r["trgm"] >= 0.20 or r["fts"] >= 0.015) else "ok")
    return rows


def cmd_topic_similar(args):
    with connect() as conn, conn.cursor() as cur:
        rows = similar_topics(cur, args.text, args.episode, args.limit)
    verdict = "reject" if any(r["flag"] == "too_close" for r in rows) else (
        "check" if any(r["flag"] == "read_manually" for r in rows) else "clear")
    out(args, {"verdict": verdict, "matches": rows},
        f"anti-repetition: {verdict.upper()}\n" + "\n".join(
            f"  [{r['flag']}] #{r['id']} {r['title']} (trgm {r['trgm']}, fts {r['fts']})" for r in rows))


def cmd_topic_score(args):
    scores = json.loads(args.scores)
    tot = total_score(scores)
    with connect() as conn, conn.cursor() as cur:
        cur.execute("UPDATE topics SET scores=%s, total_score=%s WHERE id=%s", (json.dumps(scores), tot, args.topic_id))
        conn.commit()
    out(args, {"topic_id": args.topic_id, "total_score": tot}, f"topic {args.topic_id}: {tot}/100")


def cmd_topic_select(args):
    with connect() as conn, conn.cursor() as cur:
        get_episode(cur, args.episode)
        cur.execute("SELECT * FROM topics WHERE id=%s", (args.topic_id,))
        t = cur.fetchone()
        if not t:
            raise CogError(f"no topic {args.topic_id}")
        sim = [r for r in similar_topics(cur, t["mechanism_summary"], args.episode) if r["id"] != t["id"]]
        close = [r for r in sim if r["flag"] == "too_close"]
        if close and not args.override:
            raise CogError("anti-repetition: too close to " + "; ".join(f"#{r['id']} {r['title']}" for r in close)
                           + ". Pick another topic, or pass --override with a written --note.")
        cur.execute("UPDATE topics SET status='rejected' WHERE episode_id=%s AND status='selected' AND id<>%s",
                    (args.episode, args.topic_id))
        cur.execute("UPDATE topics SET status='selected', episode_id=%s WHERE id=%s", (args.episode, args.topic_id))
        cur.execute("UPDATE episodes SET topic_id=%s, pillar=coalesce(pillar, %s), updated_at=now() WHERE id=%s",
                    (args.topic_id, t["pillar"], args.episode))
        g = _gate(cur, args.episode, "topic_pick")
        if g["mode"] == "auto":
            cur.execute("UPDATE gates SET status='passed', decided_by='auto', decided_at=now(), note=%s "
                        "WHERE episode_id=%s AND gate='topic_pick'", (args.note or "researcher pick", args.episode))
        conn.commit()
    out(args, {"topic_id": args.topic_id, "episode": args.episode, "gate_auto_passed": g["mode"] == "auto"},
        f"topic {args.topic_id} selected for {args.episode}"
        + ("; topic_pick passed (auto)" if g["mode"] == "auto" else "; topic_pick waits for the user"))


def cmd_claim_add(args):
    with connect() as conn, conn.cursor() as cur:
        get_episode(cur, args.episode)
        cur.execute("INSERT INTO claims (episode_id, text, confidence, beat_id) VALUES (%s,%s,%s,%s) RETURNING id",
                    (args.episode, args.text, args.confidence, args.beat))
        cid = cur.fetchone()["id"]
        for url in args.source:
            cur.execute("INSERT INTO sources (url, publisher, title) VALUES (%s,%s,%s) "
                        "ON CONFLICT (url) DO UPDATE SET publisher=coalesce(EXCLUDED.publisher, sources.publisher) "
                        "RETURNING id", (url, args.publisher, args.source_title))
            sid = cur.fetchone()["id"]
            cur.execute("INSERT INTO claim_sources VALUES (%s,%s) ON CONFLICT DO NOTHING", (cid, sid))
        conn.commit()
    out(args, {"claim_id": cid, "sources": len(args.source)}, f"claim {cid} added with {len(args.source)} source(s)")


def cmd_claim_drop(args):
    """Remove a wrongly recorded claim (e.g. a source that does not support it); re-add it correctly."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM claims WHERE id=%s AND episode_id=%s RETURNING text", (args.claim_id, args.episode))
        r = cur.fetchone()
        if not r:
            raise CogError(f"no claim {args.claim_id} in {args.episode}")
        cur.execute("INSERT INTO stage_runs (episode_id, stage, runner, status, notes) "
                    "SELECT %s, current_stage, 'claude', 'superseded', %s FROM episodes WHERE id=%s",
                    (args.episode, f"claim {args.claim_id} dropped: {args.reason}", args.episode))
        conn.commit()
    out(args, {"dropped": args.claim_id}, f"claim {args.claim_id} dropped ({args.reason})")


def cmd_claim_list(args):
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT c.id, c.text, c.confidence, c.beat_id, array_agg(s.url) AS sources FROM claims c "
                    "LEFT JOIN claim_sources cs ON cs.claim_id=c.id LEFT JOIN sources s ON s.id=cs.source_id "
                    "WHERE c.episode_id=%s GROUP BY c.id ORDER BY c.id", (args.episode,))
        rows = cur.fetchall()
    out(args, rows, "\n".join(f"#{r['id']} [{r['confidence']}] {r['text']}\n     " + "\n     ".join(
        x for x in r["sources"] if x) for r in rows) or "no claims")


# ============================================================================ pillar & brief
def cmd_brief(args):
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM v_channel_brief")
        brief = cur.fetchone()
        cur.execute("SELECT title, pillar, status, created_at FROM topics WHERE status IN ('selected','used') "
                    "ORDER BY created_at DESC LIMIT 10")
        brief["recent_topics"] = cur.fetchall()
        cur.execute("SELECT * FROM v_recent_visuals LIMIT 10")
        brief["recent_visuals"] = cur.fetchall()
    out(args, brief)


def pillar_table(cur, exclude_episode: str | None = None) -> dict:
    """Stage 2 rules: deficit score, bounded performance multiplier (n >= 5), no pillar 3x in a row,
    every pillar at least once per 7 Shorts. Mix and run rules count every committed Short (published,
    scheduled or in production with a pillar), newest first, so the buffer is included."""
    cur.execute("""SELECT e.pillar, p.engaged_views FROM episodes e
                   LEFT JOIN v_short_performance p ON p.episode_id = e.id
                   WHERE e.kind = 'short' AND e.pillar IS NOT NULL AND e.status <> 'abandoned'
                     AND e.id IS DISTINCT FROM %s
                   ORDER BY coalesce(p.publish_at, e.created_at) DESC""", (exclude_episode,))
    hist = cur.fetchall()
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
        rows.append({"pillar": p, "target": target, "share_last20": round(share[p], 3),
                     "deficit": round(deficit, 3), "multiplier": round(mult, 2),
                     "score": round((deficit + 0.01) * mult, 4), "blocked": None, "forced": False})
    recent = [h["pillar"] for h in hist[:2]]
    last6 = {h["pillar"] for h in hist[:6]}   # with the next Short this makes a window of 7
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
    with connect() as conn, conn.cursor() as cur:
        res = pillar_table(cur, args.episode)
    rows = res["table"]
    out(args, res, f"suggested pillar: {res['suggested']} (history n={res['history_n']})\n" + "\n".join(
        f"  {r['pillar']}: target {r['target']:.2f}, last20 {r['share_last20']:.2f}, deficit {r['deficit']:+.3f}, "
        f"x{r['multiplier']}{', BLOCKED: ' + r['blocked'] if r['blocked'] else ''}{', FORCED' if r['forced'] else ''}"
        for r in rows))


# ============================================================================ visuals
VISUAL_REPEAT_MIN_BITS = 10
COLOUR_REPEAT_OVERLAP = 0.85   # palette repeat: >= this histogram overlap with an old Short, in most key frames   # dHash distance from every key frame of the last 5 Shorts


def colour_signature(im) -> str:
    """See cogandcode.cli.thumb.colour_signature (one implementation for key frames and thumbnails)."""
    from cogandcode.cli.thumb import colour_signature as sig
    return sig(im)


def colour_overlap(a: str, b: str) -> float:
    from cogandcode.cli.thumb import colour_overlap as ov
    return ov(a, b)


def frame_hashes(paths: list) -> list[str]:
    """Each key frame as "<64-bit dHash hex>:<colour signature>". dHash is the measure cog-thumb uses for
    thumbnails; the colour signature catches the same palette reused with a new composition."""
    from PIL import Image  # local import: only the visual commands need PIL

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
    with connect() as conn, conn.cursor() as cur:
        get_episode(cur, args.episode)
        cur.execute("""INSERT INTO episode_visuals (episode_id, direction_summary, keyframe_hashes, on_screen_characters)
                       VALUES (%s,%s,%s,%s)
                       ON CONFLICT (episode_id) DO UPDATE SET direction_summary=EXCLUDED.direction_summary,
                       keyframe_hashes=EXCLUDED.keyframe_hashes, on_screen_characters=EXCLUDED.on_screen_characters""",
                    (args.episode, args.summary, hashes, args.characters or []))
        conn.commit()
    out(args, {"episode": args.episode, "keyframes": len(hashes)},
        f"visual fingerprint stored for {args.episode} ({len(hashes)} key frames)")


def visual_check(cur, eid: str, hashes: list[str]) -> dict:
    """Anti-repetition by measurement: no key frame may sit within VISUAL_REPEAT_MIN_BITS of a key frame of the
    last 5 Shorts. The recent direction summaries are returned too, so the agent (or a judge) can compare intent."""
    from cogandcode.cli.thumb import hamming
    cur.execute("SELECT v.episode_id, v.direction_summary, v.keyframe_hashes FROM episode_visuals v "
                "JOIN episodes e ON e.id=v.episode_id WHERE e.kind='short' AND v.episode_id<>%s "
                "ORDER BY e.created_at DESC LIMIT 5", (eid,))
    last5 = cur.fetchall()
    problems = []
    for v in last5:
        same_palette = 0
        for k, h in enumerate(hashes):
            dh, _, col = h.partition(":")
            best_overlap = 0.0
            for old in v["keyframe_hashes"] or []:
                odh, _, ocol = old.partition(":")
                dist = hamming(int(dh, 16), int(odh, 16))
                if dist < VISUAL_REPEAT_MIN_BITS:
                    problems.append(f"key frame {k + 1} is {dist} bits from a key frame of {v['episode_id']} "
                                    f"(want >= {VISUAL_REPEAT_MIN_BITS})")
                if col and ocol:   # older rows hold only the dHash
                    best_overlap = max(best_overlap, colour_overlap(col, ocol))
            same_palette += best_overlap >= COLOUR_REPEAT_OVERLAP
        if hashes and same_palette * 2 > len(hashes):
            problems.append(f"{same_palette} of {len(hashes)} key frames reuse the palette of {v['episode_id']} "
                            f"(colour overlap >= {COLOUR_REPEAT_OVERLAP:.0%}); change the colour script, not just the frames")
    return {"ok": not problems, "problems": problems, "compared_with": [v["episode_id"] for v in last5],
            "recent_directions": [{"episode": v["episode_id"], "summary": v["direction_summary"]} for v in last5]}


def cmd_visual_check(args):
    hashes = frame_hashes(args.frames)
    with connect() as conn, conn.cursor() as cur:
        r = visual_check(cur, args.episode, hashes)
    text = "visual anti-repetition: " + ("PASS" if r["ok"] else "FAIL\n  - " + "\n  - ".join(r["problems"]))
    if r["recent_directions"]:
        text += "\nrecent directions (make yours clearly different):\n" + "\n".join(
            f"  {x['episode']}: {x['summary']}" for x in r["recent_directions"])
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
    with connect() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO assets (episode_id, path, kind, origin, licence, sha256, bytes) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (path, sha256) DO NOTHING RETURNING id",
                    (args.episode, rel, args.kind, args.origin, args.licence, digest, p.stat().st_size))
        r = cur.fetchone()
        conn.commit()
    out(args, {"asset_id": r["id"] if r else None, "sha256": digest},
        f"asset {'registered' if r else 'already registered'}: {rel} ({args.origin}, {args.licence})")


def cmd_voice(args):
    with connect() as conn, conn.cursor() as cur:
        if args.action == "list":
            cur.execute("SELECT id, role, name, elevenlabs_voice_id, model, dictionary_id, active FROM voices ORDER BY role, id")
            rows = cur.fetchall()
            return out(args, rows, "\n".join(f"#{r['id']} {r['role']:<9} {r['name']:<20} {r['elevenlabs_voice_id']} "
                                             f"{r['model'] or ''} {'ACTIVE' if r['active'] else ''}" for r in rows)
                       or "no voices yet (choose the narrator first; see docs/SETUP.md, ElevenLabs)")
        if args.action == "add":
            if args.role == "narrator":
                cur.execute("UPDATE voices SET active=false WHERE role='narrator'")
            cur.execute("INSERT INTO voices (role, name, elevenlabs_voice_id, model, settings, dictionary_id) "
                        "VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",
                        (args.role, args.name, args.voice_id, args.model, args.settings or "{}", args.dictionary))
            vid = cur.fetchone()["id"]
            conn.commit()
            return out(args, {"voice": vid}, f"voice #{vid} ({args.role}) added")
        if args.action == "record-generation":
            cur.execute("INSERT INTO voice_generations (episode_id, voice_id, characters, credits, lock_hash, reason) "
                        "VALUES (%s,%s,%s,%s,%s,%s) RETURNING id", (args.episode, args.voice_db_id, args.characters,
                                                                    args.credits, args.lock_hash, args.reason))
            gid = cur.fetchone()["id"]
            conn.commit()
            return out(args, {"generation": gid}, f"voice generation #{gid} recorded")


def cmd_qa_record(args):
    automated = json.loads(Path(args.checks).read_text(encoding="utf-8")) if args.checks else {}
    findings = json.loads(Path(args.findings).read_text(encoding="utf-8")) if args.findings else []
    with connect() as conn, conn.cursor() as cur:
        get_episode(cur, args.episode)
        cur.execute("SELECT coalesce(max(round),0)+1 AS r FROM qa_runs WHERE episode_id=%s", (args.episode,))
        rnd = cur.fetchone()["r"]
        cur.execute("INSERT INTO qa_runs (episode_id, round, automated, verdict) VALUES (%s,%s,%s,%s) RETURNING id",
                    (args.episode, rnd, json.dumps(automated), args.verdict))
        qid = cur.fetchone()["id"]
        for f in findings:
            cur.execute("INSERT INTO qa_findings (qa_run_id, severity, category, description, status) "
                        "VALUES (%s,%s,%s,%s,%s)", (qid, f["severity"], f["category"], f["description"],
                                                     f.get("status", "open")))
        conn.commit()
    out(args, {"qa_run": qid, "round": rnd}, f"QA round {rnd} recorded: {args.verdict} ({len(findings)} findings)")


def cmd_qa_resolve(args):
    """Close an earlier round's open findings once a later round has re-checked them.

    Only rounds before the latest can be closed, so a round can never clear its own findings."""
    with connect() as conn, conn.cursor() as cur:
        get_episode(cur, args.episode)
        cur.execute("SELECT round FROM qa_runs WHERE episode_id=%s ORDER BY round DESC LIMIT 1", (args.episode,))
        last = cur.fetchone()
        latest = last["round"] if last else 0
        if args.round >= latest:
            raise CogError(f"round {args.round} can't be resolved: only rounds before the latest (round {latest}) "
                           "can be closed, after a later round has re-checked them")
        q = ("UPDATE qa_findings f SET status=%s FROM qa_runs q WHERE q.id=f.qa_run_id AND q.episode_id=%s "
             "AND q.round=%s AND f.status='open'")
        params = [args.status, args.episode, args.round]
        if args.severity:
            q += " AND f.severity=%s"
            params.append(args.severity)
        cur.execute(q, params)
        n = cur.rowcount
        conn.commit()
    out(args, {"round": args.round, "status": args.status, "updated": n},
        f"QA round {args.round}: {n} open finding(s) marked {args.status}")


def cmd_video_add(args):
    receipt = json.loads(Path(args.receipt).read_text(encoding="utf-8")) if args.receipt else {}
    with connect() as conn, conn.cursor() as cur:
        ep = get_episode(cur, args.episode)
        cur.execute("INSERT INTO videos (youtube_video_id, episode_id, title, description, tags, privacy, publish_at, "
                    "receipt) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",
                    (args.youtube_id, args.episode, args.title, args.description, args.tags or [], args.privacy,
                     args.publish_at, json.dumps(receipt)))
        vid = cur.fetchone()["id"]
        base = dt.datetime.fromisoformat(args.publish_at.replace("Z", "+00:00")) if args.publish_at else now_ist()
        due = {"48h": (base + dt.timedelta(hours=48)).isoformat(), "7d": (base + dt.timedelta(days=7)).isoformat()}
        cur.execute("UPDATE episodes SET status=%s, retro_due=%s, current_stage=10, updated_at=now() WHERE id=%s",
                    ("scheduled" if args.publish_at else "published", json.dumps(due), ep["id"]))
        conn.commit()
    out(args, {"video": vid, "retro_due": due}, f"video #{vid} registered; retros due {due['48h']} and {due['7d']}")


# ============================================================================ metrics & learnings
def cmd_metrics_pull(args):
    """Wraps cog-yt analytics for each registered video whose window has elapsed."""
    windows = {"48h": dt.timedelta(hours=48), "7d": dt.timedelta(days=7), "28d": dt.timedelta(days=28)}
    py = sys.executable
    pulled, skipped = [], []
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT id, youtube_video_id, publish_at, created_at FROM videos"
                    + (" WHERE youtube_video_id=%s" if args.video else ""), ((args.video,) if args.video else ()))
        vids = cur.fetchall()
        for v in vids:
            start = v["publish_at"] or v["created_at"]
            for w, delta in windows.items():
                if args.window and w != args.window:
                    continue
                if dt.datetime.now(dt.timezone.utc) < start + delta and not args.force:
                    skipped.append(f"{v['youtube_video_id']}:{w} (not due)")
                    continue
                end = min(start + delta, dt.datetime.now(dt.timezone.utc))
                argv = [py, "-m", "cogandcode.cli.yt", "--json", "analytics", "videos",
                        "--video-id", v["youtube_video_id"], "--content-type", "all",
                        "--start-date", start.date().isoformat(), "--end-date", end.date().isoformat()]
                p = subprocess.run(argv, capture_output=True, text=True, timeout=120)
                if p.returncode != 0:
                    skipped.append(f"{v['youtube_video_id']}:{w} (cog-yt error: {p.stderr.strip()[:160]})")
                    continue
                raw = json.loads(p.stdout or "{}")
                rows = raw.get("videos", []) if isinstance(raw, dict) else []
                m = next((r for r in rows if r.get("video") == v["youtube_video_id"]), {})
                cur.execute("""INSERT INTO metric_snapshots (video_id, "window", views, engaged_views, avg_view_pct,
                               avg_view_duration_s, likes, subs_gained, raw) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                               ON CONFLICT (video_id, "window") DO UPDATE SET views=EXCLUDED.views,
                               engaged_views=EXCLUDED.engaged_views, avg_view_pct=EXCLUDED.avg_view_pct,
                               avg_view_duration_s=EXCLUDED.avg_view_duration_s, likes=EXCLUDED.likes,
                               subs_gained=EXCLUDED.subs_gained, raw=EXCLUDED.raw, pulled_at=now()""",
                            (v["id"], w, m.get("views"), m.get("engagedViews"), m.get("averageViewPercentage"),
                             m.get("averageViewDuration"), m.get("likes"), m.get("subscribersGained"), json.dumps(raw)))
                pulled.append(f"{v['youtube_video_id']}:{w}")
        conn.commit()
    out(args, {"pulled": pulled, "skipped": skipped, "videos": len(vids)},
        f"metrics: pulled {len(pulled)}, skipped {len(skipped)} (videos registered: {len(vids)})"
        + "".join(f"\n  skip {s}" for s in skipped))


def cmd_metrics_manual(args):
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT id FROM videos WHERE youtube_video_id=%s", (args.video,))
        v = cur.fetchone()
        if not v:
            raise CogError(f"no registered video {args.video}")
        cur.execute("INSERT INTO manual_metrics (video_id, stayed_to_watch_pct, note) VALUES (%s,%s,%s)",
                    (v["id"], args.stayed, args.note))
        conn.commit()
    out(args, {"ok": True}, "manual metric stored")


def cmd_learning(args):
    with connect() as conn, conn.cursor() as cur:
        if args.action == "list":
            cur.execute("SELECT id, statement, status, sample_size, updated_at FROM learnings ORDER BY status, id")
            rows = cur.fetchall()
            return out(args, rows, "\n".join(f"#{r['id']} [{r['status']}, n={r['sample_size']}] {r['statement']}"
                                             for r in rows) or "no learnings yet")
        if args.action == "add":
            cur.execute("INSERT INTO learnings (statement, evidence, sample_size) VALUES (%s,%s,%s) RETURNING id",
                        (args.statement, args.evidence or "[]", args.n or 0))
            lid = cur.fetchone()["id"]
            conn.commit()
            return out(args, {"learning": lid}, f"learning #{lid} added as hypothesis")
        if args.action == "update":
            if args.status == "rule" and (args.n or 0) < 5:
                raise CogError("overfitting guard: a heuristic becomes a rule only at n >= 5")
            cur.execute("UPDATE learnings SET status=coalesce(%s,status), sample_size=coalesce(%s,sample_size), "
                        "evidence=coalesce(%s::jsonb, evidence), updated_at=now() WHERE id=%s",
                        (args.status, args.n, args.evidence, args.id))
            conn.commit()
            return out(args, {"learning": args.id}, f"learning #{args.id} updated")


# ============================================================================ CLI
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="cog", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    sub = ap.add_subparsers(dest="group", required=True)

    db = sub.add_parser("db", help="migrations, backups, status").add_subparsers(dest="cmd", required=True)
    p = db.add_parser("migrate"); p.add_argument("--no-backup", action="store_true"); p.set_defaults(fn=cmd_db_migrate)
    p = db.add_parser("backup"); p.add_argument("--label", default="manual"); p.set_defaults(fn=cmd_db_backup)
    p = db.add_parser("restore-test"); p.add_argument("--file"); p.set_defaults(fn=cmd_db_restore_test)
    db.add_parser("status").set_defaults(fn=cmd_db_status)
    db.add_parser("export").set_defaults(fn=cmd_db_export)
    db.add_parser("prune", help="remove sources no claim cites").set_defaults(fn=cmd_db_prune)

    sub.add_parser("preflight", help="Docker, PostgreSQL, FFmpeg, Node, agy, YouTube token").set_defaults(fn=cmd_preflight)

    ep = sub.add_parser("episode", help="episodes").add_subparsers(dest="cmd", required=True)
    p = ep.add_parser("new"); p.add_argument("--slug", required=True)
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
    p = ep.add_parser("delete", help="remove an obsolete dry run, trial or abandoned episode")
    p.add_argument("id"); p.add_argument("--yes", action="store_true"); p.set_defaults(fn=cmd_episode_delete)

    st = sub.add_parser("stage", help="stage runs").add_subparsers(dest="cmd", required=True)
    p = st.add_parser("start"); p.add_argument("id"); p.add_argument("stage", type=int, choices=range(1, 11))
    p.add_argument("--runner", default="claude", choices=["claude", "antigravity", "auto"]); p.add_argument("--conversation")
    p.add_argument("--notes"); p.add_argument("--force", action="store_true", help="redo an earlier stage")
    p.set_defaults(fn=cmd_stage_start)
    p = st.add_parser("finish"); p.add_argument("id"); p.add_argument("stage", type=int, choices=range(1, 11))
    p.add_argument("--failed", action="store_true"); p.add_argument("--notes"); p.add_argument("--tokens")
    p.add_argument("--cost", type=float); p.add_argument("--conversation"); p.set_defaults(fn=cmd_stage_finish)

    p = sub.add_parser("validate", help="check a stage contract"); p.add_argument("id")
    p.add_argument("stage", type=int, choices=range(1, 11)); p.set_defaults(fn=cmd_validate)

    p = sub.add_parser("gate", help="pass, reject or show gates")
    p.add_argument("action", choices=["pass", "reject", "status"]); p.add_argument("id"); p.add_argument("gate", nargs="?")
    p.add_argument("--by", default="user", choices=["user", "auto"]); p.add_argument("--note"); p.set_defaults(fn=cmd_gate)

    tp = sub.add_parser("topic", help="topics and anti-repetition").add_subparsers(dest="cmd", required=True)
    p = tp.add_parser("add"); p.add_argument("--title", required=True); p.add_argument("--summary", required=True)
    p.add_argument("--pillar", choices=list("ABCD")); p.add_argument("--scores", help='JSON: {criterion: {"score": 0-10, "evidence": "..."}} for every rubric criterion')
    p.add_argument("--episode"); p.set_defaults(fn=cmd_topic_add)
    p = tp.add_parser("list"); p.add_argument("episode"); p.set_defaults(fn=cmd_topic_list)
    p = tp.add_parser("score"); p.add_argument("topic_id", type=int); p.add_argument("--scores", required=True)
    p.set_defaults(fn=cmd_topic_score)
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

    sub.add_parser("brief", help="channel brief from v_channel_brief (stage 1 context)").set_defaults(fn=cmd_brief)
    pl = sub.add_parser("pillar", help="stage 2 pillar suggestion").add_subparsers(dest="cmd", required=True)
    p = pl.add_parser("suggest")
    p.add_argument("--episode", help="the episode being planned (excluded from history)")
    p.set_defaults(fn=cmd_pillar_suggest)

    vi = sub.add_parser("visual", help="visual fingerprint and anti-repetition").add_subparsers(dest="cmd", required=True)
    p = vi.add_parser("check", help="compare key frames with the last 5 Shorts (dHash)")
    p.add_argument("episode"); p.add_argument("--frames", nargs="+", required=True, help="key frame images (PNG/JPEG)")
    p.set_defaults(fn=cmd_visual_check)
    p = vi.add_parser("set", help="store the episode's direction summary and key-frame hashes")
    p.add_argument("episode"); p.add_argument("--summary", required=True, help="one paragraph from direction.md")
    p.add_argument("--frames", nargs="*", help="key frame images (PNG/JPEG)"); p.add_argument("--characters", nargs="*")
    p.set_defaults(fn=cmd_visual_set)

    p = sub.add_parser("asset", help="register a non-code file").add_subparsers(dest="cmd", required=True).add_parser("add")
    p.add_argument("path"); p.add_argument("--episode"); p.add_argument("--kind", required=True)
    p.add_argument("--origin", required=True, choices=["code", "cc0_stem", "elevenlabs", "font_ofl", "cc0_library", "royalty_free_library"])
    p.add_argument("--licence", required=True); p.set_defaults(fn=cmd_asset_add)

    p = sub.add_parser("voice", help="voice cast and paid generations")
    p.add_argument("action", choices=["list", "add", "record-generation"]); p.add_argument("--role", choices=["narrator", "character"])
    p.add_argument("--name"); p.add_argument("--voice-id"); p.add_argument("--model"); p.add_argument("--settings")
    p.add_argument("--dictionary"); p.add_argument("--episode"); p.add_argument("--voice-db-id", type=int)
    p.add_argument("--characters", type=int); p.add_argument("--credits", type=int); p.add_argument("--lock-hash")
    p.add_argument("--reason"); p.set_defaults(fn=cmd_voice)

    qa = sub.add_parser("qa", help="QA results").add_subparsers(dest="cmd", required=True)
    p = qa.add_parser("record")
    p.add_argument("episode"); p.add_argument("--verdict", required=True, choices=["pass", "fail", "escalated"])
    p.add_argument("--checks", help="path to checks.json"); p.add_argument("--findings", help="path to findings JSON list")
    p.set_defaults(fn=cmd_qa_record)
    p = qa.add_parser("resolve", help="close an earlier round's open findings after a later round re-checked them")
    p.add_argument("episode"); p.add_argument("--round", type=int, required=True)
    p.add_argument("--status", required=True, choices=["fixed", "wontfix"])
    p.add_argument("--severity", choices=["blocker", "major", "minor"], help="only findings of this severity")
    p.set_defaults(fn=cmd_qa_resolve)

    p = sub.add_parser("video", help="register an upload").add_subparsers(dest="cmd", required=True).add_parser("add")
    p.add_argument("episode"); p.add_argument("--youtube-id", required=True); p.add_argument("--title", required=True)
    p.add_argument("--description"); p.add_argument("--tags", nargs="*"); p.add_argument("--privacy", default="private")
    p.add_argument("--publish-at", help="UTC ISO time"); p.add_argument("--receipt", help="path to receipt JSON")
    p.set_defaults(fn=cmd_video_add)

    me = sub.add_parser("metrics", help="analytics into PostgreSQL").add_subparsers(dest="cmd", required=True)
    p = me.add_parser("pull"); p.add_argument("--video"); p.add_argument("--window", choices=["48h", "7d", "28d"])
    p.add_argument("--force", action="store_true"); p.set_defaults(fn=cmd_metrics_pull)
    p = me.add_parser("manual"); p.add_argument("video"); p.add_argument("--stayed", type=float, required=True)
    p.add_argument("--note"); p.set_defaults(fn=cmd_metrics_manual)

    p = sub.add_parser("learning", help="playbook heuristics")
    p.add_argument("action", choices=["list", "add", "update"]); p.add_argument("--id", type=int)
    p.add_argument("--statement"); p.add_argument("--evidence", help="JSON list"); p.add_argument("--n", type=int)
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
