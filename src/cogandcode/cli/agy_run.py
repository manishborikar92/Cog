#!/usr/bin/env python3
"""agy_run: a generic runner that hands one stage, or one turn, to Antigravity CLI and validates the result.

Antigravity may run ONLY 3 research, 4 script, 7 thumbnail, 9 publish and 10 retro (stages 1-2 are automatic).
Audio (5), animation/VFX (6) and QA (8) are refused: Claude Code does them.

    cog-agy run <episode> <stage> [--model SLUG] [--direction "..."] [--no-finish] [--dry-run]
    cog-agy turn --skill <skill> --message "..." [--episode ID] [--conversation ID] [--model SLUG]
    cog-agy watch <video.mp4> [--out watch.json] [--model SLUG]   # v5: the advisory cold watch
    cog-agy smoke [--model SLUG]
    cog-agy install-permissions        # project allow-list into ~/.gemini

`run` writes <stage>/task.md, starts the stage, makes one agy call, then finishes the stage (contract
validation catches soft-denied permissions that exit 0). On a failed contract it resumes the same
conversation once with the error list, then exits 2 so the producer takes the stage over or reports.
With --no-finish it leaves the stage running and prints the conversation id, so the producer can send
follow-ups to the same worker before `cog stage finish`:

    worker = cog-agy turn --skill thumbnail-designer --conversation <worker id> --message "<the change>"

Never uses --dangerously-skip-permissions. Prints one JSON object per command.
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
from cogandcode.core.episodes import AGY_STAGES, AUTO_STAGES, CLAUDE_ONLY, STAGES, STAGE_NAMES, cog_cmd
from cogandcode.core.paths import agents_dir, repo_root

ROOT = repo_root()
PY = sys.executable
COG = cog_cmd()
CONFIG = agents_dir(ROOT) / "antigravity" / "config.json"
PERMISSIONS_TEMPLATE = agents_dir(ROOT) / "antigravity" / "permissions.template.json"
SKILLS = {3: "researcher", 7: "thumbnail-designer", 9: "publisher", 10: "retro-analyst"}
# Besides the stage skills, `turn` may run the playbook refresh. Reviews stay in Claude (the viewer and
# frame-reviewer agents) or with the owner.
TURN_SKILLS = {"visual-researcher"}
ALLOWED = {s: (STAGE_NAMES[s], SKILLS[s]) for s in AGY_STAGES}

TASK_MD = """# Task for Antigravity: stage {stage} ({name}) of {episode}

**Skill:** follow `.agents/skills/{skill}/SKILL.md` exactly. Read `AGENTS.md` first, then the episode's
`04_script/direction.md` when it exists (the north star every stage serves).

**Inputs:** the episode folder `{folder}/`, the database through `cog` commands only
(`.venv/Scripts/python.exe -m cogandcode.cli.cog --json episode resume {episode}`, `cog brief`, `cog claim list …`).

**Direction from the prompt:** {direction}

**Definition of done:** {done}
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


def envelope_report(env: dict) -> str:
    """The worker's reply. agy >= 1.5 puts it in "response"; older builds used "text" or "result"."""
    return str(env.get("response") or env.get("text") or env.get("result") or "").strip()


def envelope_ok(returncode: int, env: dict) -> bool:
    """agy can exit 0 when a turn ends badly; a JSON envelope's status must also say SUCCESS."""
    status = str(env.get("status") or "UNKNOWN").upper()
    return returncode == 0 and status in ("SUCCESS", "UNKNOWN")


REPORT_NUDGE = ("Report now, in 10 lines or fewer: done or blocked, the files you wrote, and any open question. "
                "Do no further work and don't paste file contents.")


def report_or_nudge(env: dict, model: str, conversation: str | None, run=subprocess.run) -> tuple[str, dict]:
    """agy can end a turn with an empty reply (for example after waiting on its own background task). Then ask
    the same conversation once for the report, so the producer never has to reverse-engineer the files."""
    report = envelope_report(env)
    if report or not conversation:
        return report, {}
    p = run(agy_cmd(REPORT_NUDGE, model, "10m", conversation), capture_output=True, text=True, cwd=ROOT)
    nudge = parse_envelope(p.stdout)
    return (envelope_report(nudge) or "(no report: agy returned an empty reply twice)"), (nudge.get("usage") or {})


def cmd_run(a) -> int:
    if a.stage in CLAUDE_ONLY:
        print(f"agy_run: refused. Stage {a.stage} ({CLAUDE_ONLY[a.stage]}) is Claude Code only. "
              f"Antigravity may run stages {', '.join(map(str, sorted(AGY_STAGES)))}.", file=sys.stderr)
        return 3
    if a.stage in AUTO_STAGES:
        print(f"agy_run: stage {a.stage} is automatic (cog-conductor start writes it); nothing to delegate.", file=sys.stderr)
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
    done = (f"your part of the stage is complete; stop and report in 10 lines or fewer (a review follows, and the "
            f"producer finishes the stage)" if a.no_finish else
            f"`.venv/Scripts/python.exe -m cogandcode.cli.cog validate {a.episode} {a.stage}` passes.")
    task_text = TASK_MD.format(stage=a.stage, name=name, episode=a.episode, skill=skill, folder=folder,
                                   stage_dir=stage_dir or ".", direction=a.direction or "none", done=done)
    model = resolve_model(a.model) if not a.dry_run else (a.model or cfg().get("default_model") or "<model-slug>")
    prompt = (f"Follow .agents/skills/{skill}/SKILL.md for episode {a.episode}. "
              f"Task: {task.relative_to(ROOT).as_posix()}")
    argv = agy_cmd(prompt, model, a.timeout, None)
    if a.dry_run:
        print(json.dumps({"would_run": argv, "task": task.relative_to(ROOT).as_posix(), "task_text": task_text},
                         indent=1))
        return 0
    task.parent.mkdir(parents=True, exist_ok=True)
    task.write_text(task_text, encoding="utf-8", newline="\n")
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
        if not envelope_ok(p.returncode, env):
            cog("stage", "finish", a.episode, str(a.stage), "--failed", "--notes",
                f"agy exit {p.returncode} status {env.get('status')}: {(p.stderr or p.stdout).strip()[:300]}",
                "--tokens", tokens)
            print(f"agy_run: agy exited {p.returncode} (status {env.get('status')}). The producer should take "
                  f"stage {a.stage} over.\n"
                  f"{(p.stderr or p.stdout).strip()[:800]}", file=sys.stderr)
            return 2
        if a.no_finish:
            report, extra = report_or_nudge(env, model, conversation)
            print(json.dumps({"ok": True, "stage": a.stage, "finished": False, "conversation": conversation,
                              "report": report[-1500:], "usage": env.get("usage") or {}, "nudge_usage": extra},
                             indent=1))
            return 0
        fin = cog("--json", "stage", "finish", a.episode, str(a.stage), "--tokens", tokens,
                  *(["--conversation", conversation] if conversation else []))
        res = json.loads(fin.stdout or "{}")
        if res.get("ok"):
            print(f"agy_run: stage {a.stage} validated (attempt {attempt}).")
            return 0
        errors = res.get("errors", ["validation failed"])
        if attempt == 2 or not conversation:
            print("agy_run: stage still invalid after resume; the producer takes over or reports:\n  - "
                  + "\n  - ".join(errors), file=sys.stderr)
            return 2
        cog("stage", "start", a.episode, str(a.stage), "--runner", "antigravity", "--conversation", conversation,
            "--notes", "resume after validation failure")
        argv = agy_cmd("The stage contract failed. Fix exactly these problems, then stop:\n- " + "\n- ".join(errors),
                       model, a.timeout, conversation)
    return 2


def cmd_turn(a) -> int:
    """One message to Antigravity: a fresh conversation (a judge, which must never be the worker's) or a resume
    of an existing one (the worker, with the judge's fixes). Never starts or finishes a stage."""
    if a.skill not in set(SKILLS.values()) | TURN_SKILLS:
        print(f"agy_run: skill '{a.skill}' is not one Antigravity may run", file=sys.stderr)
        return 3
    model = resolve_model(a.model)
    prompt = (f"Follow .agents/skills/{a.skill}/SKILL.md" + (f" for episode {a.episode}" if a.episode else "") + ".\n"
              + a.message)
    p = subprocess.run(agy_cmd(prompt, model, a.timeout, a.conversation), capture_output=True, text=True, cwd=ROOT)
    env = parse_envelope(p.stdout)
    conversation = env.get("conversation_id") or env.get("conversationId") or a.conversation
    ok = envelope_ok(p.returncode, env)
    report, extra = (report_or_nudge(env, model, conversation) if ok
                     else (envelope_report(env) or p.stderr.strip(), {}))
    out = {"ok": ok, "exit": p.returncode, "status": env.get("status"), "skill": a.skill,
           "conversation": conversation, "fresh": a.conversation is None, "report": report[-1500:],
           "usage": env.get("usage") or {}, "nudge_usage": extra}
    print(json.dumps(out, indent=1))
    return 0 if ok else 2


WATCH_PROMPT = """Watch the video file {video} once, cold. You have never seen this channel and you know nothing about
the story beyond what the video shows. You see pictures only (about one frame a second, no sound), so judge what the
pictures carry. Do not read any other file in the repository.
Write {out} as JSON and nothing else:
{{"retelling": "the story in one sentence, as you would tell a friend",
  "followed": true or false (could you follow what happens and why?),
  "confusions": [{{"t": seconds, "what": "where you got lost, could not tell what you were looking at, or saw something odd"}}],
  "moments": [{{"t": seconds, "what": "the moment you would remember"}}]}}
Then reply in 5 lines or fewer: the retelling and the worst confusion."""


def cmd_watch(a) -> int:
    """v5 (plan of record D1): Antigravity watches the animatic or the draft cold and says what it understood and
    where it got confused. Advisory only: it has no vote at any gate. A fresh conversation every time."""
    video = Path(a.video)
    if not video.exists():
        print(f"agy_run: {video} not found", file=sys.stderr)
        return 3
    out_path = Path(a.out) if a.out else video.with_name(f"watch_{video.stem}.json")
    rel = lambda q: q.resolve().relative_to(ROOT).as_posix() if q.resolve().is_relative_to(ROOT) else str(q)
    model = resolve_model(a.model)
    prompt = WATCH_PROMPT.format(video=rel(video), out=rel(out_path))
    p = subprocess.run(agy_cmd(prompt, model, a.timeout, None), capture_output=True, text=True, cwd=ROOT)
    env = parse_envelope(p.stdout)
    ok = envelope_ok(p.returncode, env) and out_path.exists()
    print(json.dumps({"ok": ok, "exit": p.returncode, "status": env.get("status"), "video": rel(video),
                      "out": rel(out_path) if out_path.exists() else None, "advisory": True,
                      "report": envelope_report(env)[-1000:], "usage": env.get("usage") or {}}, indent=1))
    return 0 if ok else 2


def cmd_smoke(a) -> int:
    model = resolve_model(a.model)
    p = subprocess.run(agy_cmd("Reply with AGY_OK", model, "5m", None), capture_output=True, text=True, cwd=ROOT)
    ok = envelope_ok(p.returncode, parse_envelope(p.stdout)) and "AGY_OK" in p.stdout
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
    p.add_argument("--no-finish", action="store_true",
                   help="leave the stage running for follow-ups; the producer runs cog stage finish")
    p.set_defaults(fn=cmd_run)
    p = sub.add_parser("turn", help="one message: a fresh judge conversation, or a resume of a worker")
    p.add_argument("--skill", required=True); p.add_argument("--message", required=True)
    p.add_argument("--episode"); p.add_argument("--conversation"); p.add_argument("--model")
    p.add_argument("--timeout", default="30m"); p.set_defaults(fn=cmd_turn)
    p = sub.add_parser("watch", help="v5: an advisory cold watch of the animatic or the draft (no vote)")
    p.add_argument("video"); p.add_argument("--out"); p.add_argument("--model")
    p.add_argument("--timeout", default="20m"); p.set_defaults(fn=cmd_watch)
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
