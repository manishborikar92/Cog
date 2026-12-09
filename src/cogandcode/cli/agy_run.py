#!/usr/bin/env python3
"""agy_run — delegate a stage to Antigravity CLI, then validate it.

Antigravity may run ONLY: 1 analysis, 2 pillar, 3 research, 4 script, 7 thumbnail, 9 publish, 10 retro.
Audio (5), animation/VFX (6) and QA (8) are refused: Claude Code does them.

Stage 7 (thumbnail) adds a design-review loop: after the designer conversation, a SEPARATE Antigravity
conversation (fresh context, the thumbnail-critic skill) scores the designs and writes design_review.json;
`cog-thumb review` applies the approval criteria. On "revise" the designer conversation is resumed with the
critic's fixes, at most MAX_THUMB_ROUNDS reviews in all, then the stage contract decides.

    cog-agy run <episode> <stage> [--model SLUG] [--direction "..."]
    cog-agy smoke [--model SLUG]
    cog-agy install-permissions        # project allow-list into ~/.gemini
    cog-agy run … --dry-run             # print, don't call agy

Protocol (approved plan): write <stage>/task.md -> cog stage start --runner antigravity -> agy -p … ->
store the envelope -> cog stage finish (contract validation catches soft-denied permissions that exit 0) ->
on failure resume the same conversation once with the error list -> otherwise exit 2 so the Conductor
takes the stage over or reports. Never uses --dangerously-skip-permissions.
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
from cogandcode.core.episodes import CLAUDE_ONLY, cog_cmd
from cogandcode.core.paths import agents_dir, repo_root

ROOT = repo_root()
PY = sys.executable
COG = cog_cmd()
CONFIG = agents_dir(ROOT) / "antigravity" / "config.json"
PERMISSIONS_TEMPLATE = agents_dir(ROOT) / "antigravity" / "permissions.template.json"
ALLOWED = {1: ("analysis", "analyst"), 2: ("pillar", "analyst"), 3: ("research", "researcher"),
           4: ("script", "writer"), 7: ("thumbnail", "thumbnail-designer"), 9: ("publish", "publisher"),
           10: ("retro", "retro-analyst")}
STAGE_DIRS = {1: "01_analysis", 2: "02_pillar", 3: "03_research", 4: "04_script", 7: "07_thumbnail",
              9: "09_publish"}
MAX_THUMB_ROUNDS = 3
THUMB = [PY, "-m", "cogandcode.cli.thumb"]

TASK_MD = """# Task for Antigravity: stage {stage} ({name}) of {episode}

**Skill:** follow `.agents/skills/{skill}/SKILL.md` exactly. Read `AGENTS.md` first.

**Inputs:** the episode folder `{folder}/`, the database through `cog` commands only
(`.venv/Scripts/python.exe -m cogandcode.cli.cog --json episode resume {episode}`, `cog brief`, `cog claim list …`).

**Direction from the prompt:** {direction}

**Definition of done:** `.venv/Scripts/python.exe -m cogandcode.cli.cog validate {episode} {stage}` passes.
Write files only inside `{folder}/{stage_dir}/`. Write to the database only through `cog` (`.venv/Scripts/python.exe -m cogandcode.cli.cog`).
Do not touch audio, animation, VFX or QA, and do not run git add, commit or push.
Zero-AI media: never generate images or video with AI tools; everything visual is drawn in code.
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
        sys.exit("agy_run: no model slug. Run `agy models`, then set default_model in .agents/antigravity/config.json "
                 "or pass --model (docs/SETUP.md, Antigravity).")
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


def cmd_run(a) -> int:
    if a.stage in CLAUDE_ONLY:
        print(f"agy_run: refused. Stage {a.stage} ({CLAUDE_ONLY[a.stage]}) is Claude Code only. "
              f"Antigravity may run stages 1-4, 7 (thumbnail), 9 (publish) and retro (10).", file=sys.stderr)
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
    stage_dir = STAGE_DIRS.get(a.stage, "")
    task = (ROOT / folder / stage_dir / "task.md") if stage_dir else (ROOT / folder / "retro_task.md")
    task.parent.mkdir(parents=True, exist_ok=True)
    task.write_text(TASK_MD.format(stage=a.stage, name=name, episode=a.episode, skill=skill, folder=folder,
                                   stage_dir=stage_dir or ".", direction=a.direction or "none"), encoding="utf-8", newline="\n")
    model = resolve_model(a.model) if not a.dry_run else (a.model or cfg().get("default_model") or "<model-slug>")
    prompt = (f"Follow .agents/skills/{skill}/SKILL.md for episode {a.episode}. "
              f"Task: {task.relative_to(ROOT).as_posix()}")
    argv = agy_cmd(prompt, model, a.timeout, None)
    if a.dry_run:
        print(json.dumps({"would_run": argv, "task": str(task.relative_to(ROOT))}, indent=1))
        return 0
    r = cog("stage", "start", a.episode, str(a.stage), "--runner", "antigravity")
    if r.returncode:
        print(r.stderr.strip(), file=sys.stderr)
        return 1
    conversation = None
    for attempt in (1, 2):
        p = subprocess.run(argv, capture_output=True, text=True, cwd=ROOT)
        env = parse_envelope(p.stdout)
        conversation = env.get("conversation_id") or env.get("conversationId") or conversation
        tokens = json.dumps(env.get("usage") or env.get("tokens") or {})
        if p.returncode != 0:
            cog("stage", "finish", a.episode, str(a.stage), "--failed", "--notes",
                f"agy exit {p.returncode}: {(p.stderr or p.stdout).strip()[:300]}", "--tokens", tokens)
            print(f"agy_run: agy exited {p.returncode}. The Conductor should take stage {a.stage} over.\n"
                  f"{(p.stderr or p.stdout).strip()[:800]}", file=sys.stderr)
            return 2
        if a.stage == 7:
            thumb_review_loop(a.episode, model, a.timeout, conversation)
        fin = cog("--json", "stage", "finish", a.episode, str(a.stage), "--tokens", tokens,
                  *(["--conversation", conversation] if conversation else []))
        res = json.loads(fin.stdout or "{}")
        if res.get("ok"):
            print(f"agy_run: stage {a.stage} validated (attempt {attempt}).")
            return 0
        errors = res.get("errors", ["validation failed"])
        if attempt == 2 or not conversation:
            print("agy_run: stage still invalid after resume; Conductor takes over or reports:\n  - "
                  + "\n  - ".join(errors), file=sys.stderr)
            return 2
        cog("stage", "start", a.episode, str(a.stage), "--runner", "antigravity", "--conversation", conversation,
            "--notes", "resume after validation failure")
        argv = agy_cmd("The stage contract failed. Fix exactly these problems, then stop:\n- " + "\n- ".join(errors),
                       model, a.timeout, conversation)
    return 2


def thumb_review_loop(episode: str, model: str, timeout: str, designer_conv: str | None) -> dict:
    """Independent design review for stage 7: a fresh critic conversation each round (never the designer's)."""
    verdict: dict = {}
    for rnd in range(1, MAX_THUMB_ROUNDS + 1):
        critic = (f"Follow .agents/skills/thumbnail-critic/SKILL.md for episode {episode}, review round {rnd}. "
                  f"You did not design these thumbnails. Write only 07_thumbnail/design_review.json.")
        subprocess.run(agy_cmd(critic, model, timeout, None), capture_output=True, text=True, cwd=ROOT)
        r = subprocess.run([*THUMB, "review", episode, "--json"], capture_output=True, text=True, cwd=ROOT,
                           encoding="utf-8", errors="replace")
        try:
            verdict = json.loads(r.stdout or "{}")
        except json.JSONDecodeError:
            verdict = {"verdict": "revise", "reasons": [(r.stderr or r.stdout).strip()[:300]]}
        print(f"agy_run: thumbnail review round {rnd}: {verdict.get('verdict')} (mean {verdict.get('mean')})")
        if verdict.get("verdict") == "pass" or rnd == MAX_THUMB_ROUNDS or not designer_conv:
            return verdict
        fixes = verdict.get("fixes") or []
        msg = ("The independent design review asked for revisions. Apply them, rebuild with cog-thumb build and "
               "check, then stop. Do not edit design_review.json.\nReasons:\n- " + "\n- ".join(verdict.get("reasons", []))
               + ("\nFixes:\n- " + "\n- ".join(str(f) for f in fixes) if fixes else ""))
        subprocess.run(agy_cmd(msg, model, timeout, designer_conv), capture_output=True, text=True, cwd=ROOT)
    return verdict


def cmd_smoke(a) -> int:
    model = resolve_model(a.model)
    p = subprocess.run(agy_cmd("Reply with AGY_OK", model, "5m", None), capture_output=True, text=True, cwd=ROOT)
    ok = p.returncode == 0 and "AGY_OK" in p.stdout
    print(json.dumps({"ok": ok, "exit": p.returncode, "stdout": p.stdout.strip()[-400:],
                      "stderr": p.stderr.strip()[-400:]}, indent=1))
    return 0 if ok else 1


def load_permissions_spec() -> dict:
    raw = PERMISSIONS_TEMPLATE.read_text(encoding="utf-8")
    root_escaped = str(ROOT).rstrip("\\") + "\\"
    raw = raw.replace("{{REPO_ROOT}}", root_escaped.replace("\\", "\\\\"))
    return json.loads(raw)


def cmd_install_permissions(a) -> int:
    """Merge the project allow/deny list into Antigravity's per-project grants (backup kept)."""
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
        print("agy_run: Antigravity has no project entry for this folder yet. Open it once with `agy` here, "
              "then rerun install-permissions.", file=sys.stderr)
        return 1
    f, d = target
    pg = d.setdefault("permissionGrants", {})
    grants = pg.setdefault("permissionGrants", {})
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
    print(f"agy_run: permissions installed into {f} (backup {backup.name}): "
          f"{len(grants['allow'])} allow, {len(grants.get('deny', []))} deny")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run")
    p.add_argument("episode")
    p.add_argument("stage", type=int)
    p.add_argument("--model")
    p.add_argument("--direction", help="extra direction from the user's prompt")
    p.add_argument("--timeout", default="30m")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_run)
    p = sub.add_parser("smoke")
    p.add_argument("--model")
    p.set_defaults(fn=cmd_smoke)
    p = sub.add_parser("install-permissions")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_install_permissions)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
