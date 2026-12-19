#!/usr/bin/env python3
"""agy_run: strict single-pass bridge to Antigravity CLI for permitted roles.

Antigravity handles research and retro via `run`, and bounded single turns for `researcher`,
`thumbnail-designer`, `publisher` (metadata draft only), `video-reviewer` (native video+audio
when selected as the sole AI video reviewer), and `visual-researcher` via `turn`.
Story, audio, animation, automated QA, and YouTube uploads stay strictly in Claude Code.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

from cogandcode.core.env import load_env
from cogandcode.core.episodes import AGY_RUN_STAGES, AGY_TURN_SKILLS, CLAUDE_ONLY, STAGE_NAMES, STAGES, cog_cmd
from cogandcode.core.paths import agents_dir, repo_root

ROOT = repo_root()
PY = sys.executable
COG = cog_cmd()
CONFIG = agents_dir(ROOT) / "antigravity" / "config.json"
PERMISSIONS_TEMPLATE = agents_dir(ROOT) / "antigravity" / "permissions.template.json"
SKILLS = {1: "researcher", 7: "retro-analyst"}
ALLOWED = {s: (STAGE_NAMES[s], SKILLS[s]) for s in AGY_RUN_STAGES}

TASK_MD = """# Task for Antigravity: {name} ({episode})

**Skill:** follow `.agents/skills/{skill}/SKILL.md`. Read `AGENTS.md` and `docs/specs/canonical.md` first,
and read `story/direction.md` when it exists.

**Inputs:** episode folder `{folder}/`, episode state & catalog via `cog` CLI only
(`.venv/Scripts/python.exe -m cogandcode.cli.cog --json episode resume {episode}`, `cog brief`, `cog claim list ...`).

**Direction:** {direction}

**Definition of done:** {done}
Execute cleanly in one pass. Write files only in your deliverable directory. Update episode manifests and `episodes/catalog.json` only
through `cog`. Never invoke voice synthesis, audio mixing, HyperFrames animation, automated QA, YouTube uploads/deletes, or git writes.
Zero-AI media: never generate images or video with AI tools; everything visual is code-drawn or licensed CC0/royalty-free.
"""


def cfg() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.exists() else {}


def agy_supports(flag: str) -> bool:
    try:
        p = subprocess.run(["agy", "--help"], capture_output=True, text=True, timeout=30)
        return flag in (p.stdout + p.stderr)
    except OSError:
        return False


def resolve_model(arg: str | None) -> str:
    load_env(ROOT)
    m = arg or os.environ.get("AGY_MODEL") or cfg().get("default_model")
    if not m:
        sys.exit(
            "agy_run: no model slug. Run `agy models`, then set default_model in .agents/antigravity/config.json "
            "or pass --model."
        )
    return m


def cog(*args: str, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run([*COG, *args], capture_output=True, text=True, cwd=ROOT, check=check)


def agy_cmd(prompt: str, model: str, timeout: str, conversation: str | None) -> list[str]:
    argv = ["agy", "-p", prompt, "--model", model, "--print-timeout", timeout]
    if agy_supports("--output-format"):
        argv += ["--output-format", "json"]
    if conversation:
        argv += ["--conversation", conversation]
    assert "--dangerously-skip-permissions" not in argv
    return argv


def parse_envelope(stdout: str) -> dict:
    s = stdout.strip()
    i = s.find("{")
    if i >= 0:
        try:
            return json.loads(s[i:])
        except json.JSONDecodeError:
            pass
    m = re.search(r"conversation[ _-]?id[\"':\s]+([0-9a-f-]{8,})", s, re.I)
    return {"status": "UNKNOWN", "conversation_id": m.group(1) if m else None, "text": s[-2000:]}


def envelope_report(env: dict) -> str:
    return str(env.get("response") or env.get("text") or env.get("result") or "").strip()


def envelope_ok(returncode: int, env: dict) -> bool:
    status = str(env.get("status") or "UNKNOWN").upper()
    return returncode == 0 and status in ("SUCCESS", "UNKNOWN")


REPORT_NUDGE = (
    "Report now, in 10 lines or fewer: done or blocked, the files you wrote, and any open question. "
    "Do no further work and don't paste file contents."
)


def report_or_nudge(env: dict, model: str, conversation: str | None, run=subprocess.run) -> tuple[str, dict]:
    report = envelope_report(env)
    if report or not conversation:
        return report, {}
    p = run(agy_cmd(REPORT_NUDGE, model, "10m", conversation), capture_output=True, text=True, cwd=ROOT)
    nudge = parse_envelope(p.stdout)
    return (envelope_report(nudge) or "(no report: agy returned an empty reply twice)"), (nudge.get("usage") or {})


def cmd_run(a) -> int:
    if a.stage in CLAUDE_ONLY:
        print(
            f"agy_run: refused. Stage {a.stage} ({CLAUDE_ONLY[a.stage]}) is Claude Code only. "
            f"Antigravity may run stages {', '.join(map(str, sorted(AGY_RUN_STAGES)))} or turn tasks.",
            file=sys.stderr,
        )
        return 3
    if a.stage not in ALLOWED:
        print(f"agy_run: unknown stage {a.stage}", file=sys.stderr)
        return 3
    name, skill = ALLOWED[a.stage]
    st = json.loads(cog("--json", "episode", "status", a.episode).stdout or "{}")
    if "episode" not in st:
        print(f"agy_run: no episode {a.episode}", file=sys.stderr)
        return 1
    folder = st["episode"]["folder_path"]
    stage_dir = STAGES.get(a.stage, "")
    task = (ROOT / folder / stage_dir / "task.md") if stage_dir else (ROOT / folder / "retro_task.md")
    done = (
        "your part of the stage is complete; stop and report in 10 lines or fewer (producer handles gate and stage finish)"
        if a.no_finish
        else f"`.venv/Scripts/python.exe -m cogandcode.cli.cog validate {a.episode} {a.stage}` passes."
    )
    task_text = TASK_MD.format(
        name=name,
        episode=a.episode,
        skill=skill,
        folder=folder,
        direction=a.direction or "none",
        done=done,
    )
    model = resolve_model(a.model) if not a.dry_run else (a.model or cfg().get("default_model") or "<model-slug>")
    prompt = f"Follow .agents/skills/{skill}/SKILL.md for episode {a.episode}. Task: {task.relative_to(ROOT).as_posix()}"
    argv = agy_cmd(prompt, model, a.timeout, None)
    if a.dry_run:
        print(json.dumps({"would_run": argv, "task": task.relative_to(ROOT).as_posix(), "task_text": task_text}, indent=1))
        return 0
    task.parent.mkdir(parents=True, exist_ok=True)
    task.write_text(task_text, encoding="utf-8", newline="\n")
    r = cog("stage", "start", a.episode, str(a.stage), "--runner", "antigravity")
    if r.returncode:
        print(r.stderr.strip(), file=sys.stderr)
        return 1

    # Strict single pass: execute once, validate once, halt & report on failure (never auto-retry).
    p = subprocess.run(argv, capture_output=True, text=True, cwd=ROOT)
    env = parse_envelope(p.stdout)
    conversation = env.get("conversation_id") or env.get("conversationId")
    tokens = json.dumps(env.get("usage") or env.get("tokens") or {})
    if not envelope_ok(p.returncode, env):
        cog(
            "stage",
            "finish",
            a.episode,
            str(a.stage),
            "--failed",
            "--notes",
            f"agy exit {p.returncode} status {env.get('status')}: {(p.stderr or p.stdout).strip()[:300]}",
            "--tokens",
            tokens,
        )
        print(
            f"agy_run: agy exited {p.returncode} (status {env.get('status')}). Halted (one-pass rule).\n"
            f"{(p.stderr or p.stdout).strip()[:800]}",
            file=sys.stderr,
        )
        return 2

    if a.no_finish:
        report, extra = report_or_nudge(env, model, conversation)
        print(
            json.dumps(
                {
                    "ok": True,
                    "stage": a.stage,
                    "finished": False,
                    "conversation": conversation,
                    "report": report[-1500:],
                    "usage": env.get("usage") or {},
                    "nudge_usage": extra,
                },
                indent=1,
            )
        )
        return 0

    fin = cog(
        "--json",
        "stage",
        "finish",
        a.episode,
        str(a.stage),
        "--tokens",
        tokens,
        *(["--conversation", conversation] if conversation else []),
    )
    res = json.loads(fin.stdout or "{}")
    if res.get("ok"):
        print(f"agy_run: stage {a.stage} validated (single pass).")
        return 0
    errors = res.get("errors") or ([res["error"]] if res.get("error") else ["validation failed"])
    print(
        "agy_run: stage failed validation on single pass; halted (report errors + recommended fix to owner):\n  - "
        + "\n  - ".join(errors),
        file=sys.stderr,
    )
    return 2


def cmd_turn(a) -> int:
    if a.skill not in AGY_TURN_SKILLS:
        print(f"agy_run: skill '{a.skill}' is not one Antigravity may run", file=sys.stderr)
        return 3
    model = resolve_model(a.model)
    prompt = f"Follow .agents/skills/{a.skill}/SKILL.md" + (f" for episode {a.episode}" if a.episode else "") + ".\n" + a.message
    p = subprocess.run(agy_cmd(prompt, model, a.timeout, a.conversation), capture_output=True, text=True, cwd=ROOT)
    env = parse_envelope(p.stdout)
    conversation = env.get("conversation_id") or env.get("conversationId") or a.conversation
    ok = envelope_ok(p.returncode, env)
    report, extra = report_or_nudge(env, model, conversation) if ok else (envelope_report(env) or p.stderr.strip(), {})
    out = {
        "ok": ok,
        "exit": p.returncode,
        "status": env.get("status"),
        "skill": a.skill,
        "conversation": conversation,
        "fresh": a.conversation is None,
        "report": report[-1500:],
        "usage": env.get("usage") or {},
        "nudge_usage": extra,
    }
    print(json.dumps(out, indent=1))
    return 0 if ok else 2


def cmd_smoke(a) -> int:
    model = resolve_model(a.model)
    p = subprocess.run(agy_cmd("Reply with AGY_OK", model, "5m", None), capture_output=True, text=True, cwd=ROOT)
    ok = envelope_ok(p.returncode, parse_envelope(p.stdout)) and "AGY_OK" in p.stdout
    print(json.dumps({"ok": ok, "exit": p.returncode, "stdout": p.stdout.strip()[-400:], "stderr": p.stderr.strip()[-400:]}, indent=1))
    return 0 if ok else 1


def load_permissions_spec() -> dict:
    raw = PERMISSIONS_TEMPLATE.read_text(encoding="utf-8")
    root_escaped = str(ROOT).rstrip("\\") + "\\"
    raw = raw.replace("{{REPO_ROOT}}", root_escaped.replace("\\", "\\\\"))
    return json.loads(raw)


def cmd_install_permissions(a) -> int:
    want = load_permissions_spec()
    projects = Path.home() / ".gemini" / "config" / "projects"
    target = None
    for f in projects.glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8-sig"))
        for res in (d.get("projectResources") or {}).get("resources", []):
            uri = (res.get("gitFolder") or {}).get("folderUri") or res.get("folderUri") or ""
            path = unquote(uri.replace("file:///", "").replace("file://", "")).replace("/", "\\").lower()
            if path.rstrip("\\") == str(ROOT).lower() and "gitFolder" in res:
                target = (f, d)
    if not target:
        print("agy_run: Antigravity has no project entry for this folder yet.", file=sys.stderr)
        return 1
    f, d = target
    pg = d.setdefault("permissionGrants", {})
    grants = pg.setdefault("permissionGrants", {})
    # Remove previously installed unscoped cog-yt / cog-publish allows before merging hardened grants.
    stale_unscoped = {
        "command(.venv\\Scripts\\cog-yt.exe)",
        "command(.venv/Scripts/cog-yt.exe)",
        "command(.venv\\Scripts\\python.exe -m cogandcode.cli.yt)",
        "command(.venv/Scripts/python.exe -m cogandcode.cli.yt)",
        "command(.venv\\Scripts\\cog-publish.exe)",
        "command(.venv/Scripts/cog-publish.exe)",
        "command(.venv\\Scripts\\python.exe -m cogandcode.cli.publish)",
        "command(.venv/Scripts/python.exe -m cogandcode.cli.publish)",
    }
    grants["allow"] = [x for x in grants.get("allow", []) if x not in stale_unscoped]
    for key in ("allow", "deny"):
        cur = grants.get(key, [])
        grants[key] = cur + [x for x in want.get(key, []) if x not in cur]
    pg["v2Migrated"] = True
    if a.dry_run:
        print(json.dumps({"file": str(f), "permissionGrants": pg}, indent=1))
        return 0
    backup = f.with_suffix(".json.bak")
    if not backup.exists():
        shutil.copy2(f, backup)
    f.write_text(json.dumps(d, indent=2), encoding="utf-8", newline="\n")
    print(f"agy_run: permissions installed into {f} (backup {backup.name}): {len(grants['allow'])} allow, {len(grants.get('deny', []))} deny")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    default_timeout = str(cfg().get("print_timeout") or "30m")
    p = sub.add_parser("run")
    p.add_argument("episode"); p.add_argument("stage", type=int)
    p.add_argument("--model"); p.add_argument("--direction")
    p.add_argument("--timeout", default=default_timeout); p.add_argument("--dry-run", action="store_true")
    p.add_argument("--no-finish", action="store_true")
    p.set_defaults(fn=cmd_run)
    p = sub.add_parser("turn", help="one Antigravity turn for researcher, thumbnail-designer, publisher, video-reviewer, visual-researcher")
    p.add_argument("--skill", required=True); p.add_argument("--message", required=True)
    p.add_argument("--episode"); p.add_argument("--conversation"); p.add_argument("--model")
    p.add_argument("--timeout", default=default_timeout); p.set_defaults(fn=cmd_turn)
    p = sub.add_parser("smoke"); p.add_argument("--model"); p.set_defaults(fn=cmd_smoke)
    p = sub.add_parser("install-permissions"); p.add_argument("--dry-run", action="store_true"); p.set_defaults(fn=cmd_install_permissions)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
