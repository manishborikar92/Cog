"""conductor.py: deterministic run-plan validator, machine preflight, and episode bootstrap.

Functional flow: research, story, audio, animation/thumbnail, qa, publish, and +7d retro.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

from cogandcode.core.env import load_env
from cogandcode.core.episodes import AGY_RUN_STAGES, CLAUDE_ONLY, PUBLISH_STAGE, STAGE_NAMES, STAGES, cog_cmd
from cogandcode.core.hyperframes import find_cli
from cogandcode.core.paths import repo_root, user_config_dir

ROOT = repo_root()
COG = cog_cmd()
IST = ZoneInfo("Asia/Kolkata")
RHYTHM_MIN = dt.timedelta(hours=24)
GATE_NAMES = ("topic_pick", "script_lock", "audio_listen", "final_approval")
MAX_SHORT_DURATION_S = 180.0

TEMPLATE = {
    "_doc": "Fill from the owner's prompt (quote verbatim in 'prompt'). Leave fields null/absent for defaults. "
            "Validate with `cog-conductor plan --plan <file>`.",
    "prompt": "<the owner's prompt, verbatim>",
    "kind": "short | dry_run (a dry run never uploads)",
    "topic_hint": "<what the Short is about, or null to let research choose>",
    "pillar": "A | B | C | D | null (null: pillar rules suggest automatically)",
    "duration_s": "optional number (<= 180) or null (default null: organic story-driven length)",
    "stop_after": "1-6 or null (last stage to run, e.g. 2 for 'stop before audio')",
    "wordless": "true | false (no narration: music, SFX and captions only)",
    "gates": {
        "topic_pick": "auto | pause (default auto)",
        "script_lock": "auto | pause (default pause; auto only if owner says no review needed)",
        "audio_listen": "auto | pause (default pause; owner listens to narration before animation)",
        "final_approval": "auto | pause (default pause; upload gate)",
    },
    "publish": {
        "mode": "schedule | none (none: metadata and approval packet only, no upload)",
        "at_ist": "YYYY-MM-DD HH:MM in IST, or null (null: next free day 18:00 IST)",
    },
    "runners": {"1": "antigravity (allowed for full stage 1 & 7 retro; thumbnail/metadata use cog-agy turn)"},
    "notes": ["<one-line note for anything special the owner asked>"],
}


class PlanError(ValueError):
    pass


def normalise(raw: dict, now: dt.datetime | None = None) -> dict:
    """Validate and normalise the producer's run plan in a single pass."""
    now = now or dt.datetime.now(IST)
    errs: list[str] = []
    notes: list[str] = [str(n) for n in raw.get("notes") or [] if str(n).strip()]

    prompt = (raw.get("prompt") or "").strip()
    if not prompt or prompt.startswith("<"):
        errs.append("prompt: quote the owner's prompt verbatim")
    kind = raw.get("kind") or "short"
    if kind not in ("short", "dry_run"):
        errs.append(f"kind: '{kind}' is not short or dry_run")

    pillar = raw.get("pillar")
    if pillar is not None:
        pillar = str(pillar).upper()
        if pillar not in ("A", "B", "C", "D"):
            errs.append(f"pillar: '{raw.get('pillar')}' is not A-D or null")

    duration = raw.get("duration_s")
    if duration is not None:
        try:
            duration = float(duration)
        except (TypeError, ValueError):
            errs.append(f"duration_s: '{raw.get('duration_s')}' is not a number")
            duration = None
        if duration is not None and not (0 < duration <= MAX_SHORT_DURATION_S):
            notes.append(f"{duration:.0f} s exceeds YouTube Shorts 180 s limit; story pacing will keep <= 180 s.")
            duration = None

    wordless = bool(raw.get("wordless"))
    stop = raw.get("stop_after")
    if stop is not None:
        if not isinstance(stop, int) or not 1 <= stop <= PUBLISH_STAGE:
            errs.append(f"stop_after: {stop!r} is not a stage 1-{PUBLISH_STAGE} or null")
            stop = None

    gates = {"topic_pick": "auto", "script_lock": "pause", "audio_listen": "pause", "final_approval": "pause"}
    for g, m in (raw.get("gates") or {}).items():
        if g not in gates:
            errs.append(f"gates: unknown gate '{g}' (want {', '.join(GATE_NAMES)})")
        elif m not in ("auto", "pause"):
            errs.append(f"gates.{g}: '{m}' is not auto or pause")
        else:
            gates[g] = m

    pub = raw.get("publish") or {}
    mode = pub.get("mode") or "schedule"
    at = pub.get("at_ist")
    if mode not in ("schedule", "none"):
        errs.append(f"publish.mode: '{mode}' is not schedule or none")
    if kind == "dry_run" and mode != "none":
        mode = "none"
        notes.append("A dry run never uploads.")
    if at:
        try:
            slot = dt.datetime.strptime(at, "%Y-%m-%d %H:%M").replace(tzinfo=IST)
        except ValueError:
            errs.append(f"publish.at_ist: '{at}' is not 'YYYY-MM-DD HH:MM' (IST)")
        else:
            if slot <= now:
                errs.append(f"publish.at_ist: {at} IST is in the past; YouTube would publish at once")
            elif slot - now < RHYTHM_MIN and mode == "schedule" and kind != "dry_run":
                notes.append(
                    f"The slot is {(slot - now).total_seconds() / 3600:.0f} h away. Same-day slots leave tight "
                    "lead time; consider a later slot if review needs discussion."
                )
        if mode == "none":
            errs.append("publish.at_ist is set but publish.mode is none")

    runners = {s: "claude" for s in STAGE_NAMES}
    for s_, r in (raw.get("runners") or {}).items():
        try:
            s_ = int(s_)
        except (TypeError, ValueError):
            errs.append(f"runners: '{s_}' is not a stage number")
            continue
        if r not in ("claude", "antigravity") or s_ not in STAGE_NAMES:
            errs.append(f"runners.{s_}: '{r}' is not claude or antigravity for a stage 1-7")
        elif r == "antigravity" and s_ in CLAUDE_ONLY:
            notes.append(f"Antigravity can't run {CLAUDE_ONLY[s_]} (stage {s_}); the producer does it.")
        elif r == "antigravity" and s_ not in AGY_RUN_STAGES:
            notes.append(f"Stage {s_} ({STAGE_NAMES[s_]}) runs in Claude Code.")
        else:
            runners[s_] = r

    if errs:
        raise PlanError("; ".join(errs))

    stages = [s for s in range(1, PUBLISH_STAGE + 1) if not stop or s <= stop]
    if wordless:
        gates["audio_listen"] = "auto"
    paid_public = []
    if 3 in stages and not wordless:
        paid_public.append("ElevenLabs single narrator generation (audio, once, zero retries/retakes, after script_lock)")
    if PUBLISH_STAGE in stages and mode != "none":
        paid_public.append("YouTube scheduled upload (publish, once, after final_approval)")
        if gates["final_approval"] == "auto":
            notes.append("final_approval is auto in plan, but owner upload approval always applies.")
    plan = {
        "prompt": prompt,
        "kind": kind,
        "topic_hint": raw.get("topic_hint") or None,
        "pillar": pillar,
        "duration_s": duration,
        "stop_after": stop,
        "wordless": wordless,
        "gates": gates,
        "publish": {"mode": mode, "at_ist": at or None},
        "stages": stages,
        "runners": {s: runners[s] for s in stages},
        "paid_or_public": paid_public,
        "notes": notes,
    }
    plan["summary"] = summary_line(plan)
    return plan


def episode_options(plan: dict) -> dict:
    o = {"gates": plan["gates"], "publish": plan["publish"]["mode"]}
    if plan["publish"]["at_ist"]:
        o["publish_at"] = plan["publish"]["at_ist"]
    for k in ("stop_after", "wordless", "topic_hint"):
        if plan.get(k):
            o[k] = plan[k]
    agy = {str(s): r for s, r in plan["runners"].items() if r == "antigravity"}
    if agy:
        o["runners"] = agy
    return o


def summary_line(plan: dict) -> str:
    stages, runners, gates = plan["stages"], plan["runners"], plan["gates"]
    agy = [str(s) for s in stages if runners[s] == "antigravity"]
    parts = [
        f"stages {stages[0]}-{stages[-1]} (1 research auto-prep)",
        "Claude runs " + ("all production stages" if not agy else f"all but stage(s) {', '.join(agy)} (Antigravity)"),
        "gates: " + ", ".join(f"{g} {m}" for g, m in gates.items()),
    ]
    if plan["stop_after"]:
        parts.append(f"stops after stage {plan['stop_after']} ({STAGE_NAMES[plan['stop_after']]})")
    if plan["publish"]["mode"] == "none":
        parts.append("no upload")
    elif plan["publish"]["at_ist"]:
        parts.append(f"goes public at {plan['publish']['at_ist']} IST")
    return "; ".join(parts) + ("" if not plan["notes"] else " | " + " ".join(plan["notes"]))


def _ok(cmd: list[str], timeout=60) -> tuple[bool, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=ROOT, encoding="utf-8", errors="replace")
        return p.returncode == 0, (p.stdout or p.stderr).strip().splitlines()[0] if (p.stdout or p.stderr).strip() else ""
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)[:120]


def narrator_problems(voices: list[dict], get_json) -> list[str]:
    active = [v for v in voices if v.get("role") == "narrator" and v.get("active")]
    if not active:
        return ["no active narrator: register one with `cog voice add --role narrator`"]
    v, out = active[0], []
    try:
        get_json(f"/v1/voices/{v['elevenlabs_voice_id']}")
    except Exception as exc:  # noqa: BLE001
        out.append(
            f"narrator '{v.get('name')}' ({v['elevenlabs_voice_id']}) is not on this ElevenLabs account: "
            f"{str(exc).splitlines()[0][:120]}. Add it in ElevenLabs or register another narrator."
        )
    dict_id = (v.get("dictionary_id") or "").split(":")[0]
    if dict_id:
        try:
            get_json(f"/v1/pronunciation-dictionaries/{dict_id}")
        except Exception as exc:  # noqa: BLE001
            out.append(f"pronunciation dictionary {dict_id} is not on this account: {str(exc).splitlines()[0][:120]}")
    return out


def _narrator_check() -> tuple[bool, str]:
    from cogandcode.cli import elevenlabs as el

    p = subprocess.run([*COG, "--json", "voice", "list"], capture_output=True, text=True, cwd=ROOT, encoding="utf-8", errors="replace")
    try:
        voices = json.loads(p.stdout)
        key = el.load_api_key(argparse.Namespace(key_file=None))
    except (ValueError, el.CLIError) as exc:
        return False, str(exc).splitlines()[0][:160] if str(exc) else "voice list unreadable"
    problems = narrator_problems(voices, lambda path: el.api_get_json(path, key))
    name = next((v["name"] for v in voices if v.get("role") == "narrator" and v.get("active")), "?")
    return not problems, "; ".join(problems) or f"'{name}' found on the account"


def preflight(stages: set[int], antigravity: bool = False) -> list[dict]:
    load_env(ROOT)
    res = []

    def add(name, ok, detail, needed=True):
        res.append({"check": name, "ok": bool(ok), "detail": detail, "required": needed})

    p = subprocess.run([*COG, "--json", "preflight"], capture_output=True, text=True, cwd=ROOT, encoding="utf-8")
    try:
        machine = json.loads(p.stdout)["checks"]
    except (ValueError, KeyError):
        machine = {"postgres": {"ok": False, "detail": (p.stderr or p.stdout).strip()[:120]}}
    need = {
        "docker": True,
        "postgres": True,
        "schema": True,
        "ffmpeg": bool(stages & {3, 4, 5}),
        "node": bool(stages & {4, 5}),
        "agy": antigravity,
        "agy_models": antigravity,
        "youtube_token": PUBLISH_STAGE in stages,
        "skills_junction": False,
    }
    for name, c in machine.items():
        add(name, c.get("ok"), c.get("detail", ""), need.get(name, False))
    ok, d = _ok([*COG, "--json", "episode", "list"])
    add("database (cog)", ok, "reachable" if ok else d)
    add(
        "blocked skills absent",
        not any((ROOT / base / "media-use").exists() for base in (".claude/skills", ".agents/skills")),
        "no media-use folder in the project skills",
    )
    if stages & {4, 5}:
        hf = find_cli(ROOT)
        add(
            "HyperFrames CLI (pinned)",
            hf is not None and hf.exists(),
            str(hf) if hf else "missing: set HYPERFRAMES_CLI or install the hyperframes skill",
        )
        add("render kit vendored", (ROOT / "render" / "vendor" / "gsap.min.js").exists(), "render/vendor/gsap.min.js")
    if 3 in stages:
        cfg = user_config_dir()
        key_file = Path(os.environ.get("ELEVENLABS_KEY_PATH") or cfg / "elevenlabs_api_key")
        has_key = bool(os.environ.get("ELEVENLABS_API_KEY", "").strip()) or key_file.is_file()
        add("ElevenLabs key present (value not shown)", has_key, "ELEVENLABS_API_KEY or cog-voice auth set-key")
        if has_key:
            ok, detail = _narrator_check()
            add("narrator voice on this ElevenLabs account", ok, detail)
    return res


def parse_stages(spec: str) -> set[int]:
    out: set[int] = set()
    for part in spec.split(","):
        a, _, b = part.partition("-")
        out |= set(range(int(a), int(b or a) + 1))
    return out


# ------------------------------------------------------------------ Stage 1 auto-prep
def _cog(*args: str) -> dict | str:
    p = subprocess.run([*COG, "--json", *args], capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    if p.returncode:
        raise RuntimeError(f"cog {' '.join(args)} failed: {(p.stderr or p.stdout).strip()[:300]}")
    try:
        return json.loads(p.stdout)
    except ValueError:
        return p.stdout


def channel_brief_md(eid: str, brief: dict, plan: dict) -> str:
    mix = brief.get("pillar_mix_last20") or {}
    n = brief.get("shorts_total") or 0
    pct = lambda p: f"{100 * mix.get(p, 0) / n:.0f}%" if n else "0%"
    rows = "\n".join(
        f"| {(s.get('publish_at') or '')[:10]} | {s.get('pillar')} | {s.get('topic')} | "
        f"{s.get('engaged_views') if s.get('engaged_views') is not None else '-'} | "
        f"{s.get('avg_view_pct') if s.get('avg_view_pct') is not None else '-'} |"
        for s in (brief.get("last_shorts") or [])[:10]
    ) or "| - | - | none yet | - | - |"
    learn = "\n".join(f"- [{x.get('status')}, n={x.get('n')}] {x.get('statement')}" for x in brief.get("learnings") or []) or "- none yet"
    recent = "\n".join(f"- {t.get('title')} ({t.get('pillar')})" for t in brief.get("recent_topics") or []) or "- none yet"
    looks = "\n".join(f"- {v.get('episode_id')}: {v.get('direction_summary')}" for v in brief.get("recent_visuals") or []) or "- none yet"
    return (
        f"# Channel brief: {eid} ({dt.datetime.now(IST):%Y-%m-%d %H:%M} IST)\n\n"
        "Written automatically by `cog-conductor start` from `cog brief`.\n\n"
        f"## Pillar mix (last 20 vs target 40/25/20/15)\nA {pct('A')} · B {pct('B')} · C {pct('C')} · D {pct('D')}  (n = {n})\n\n"
        "## Last Shorts\n| date | pillar | topic | engaged views | APV |\n| --- | --- | --- | --- | --- |\n"
        f"{rows}\n\n## Learnings that apply\n{learn}\n\n## Recent topics (avoid repeating)\n{recent}\n\n"
        f"## Recent visual directions (differentiate subject, palette, and signature shot)\n{looks}\n\n"
        f"## Prompt direction\n> {plan['prompt']}\n"
    )


def pillar_md(eid: str, sug: dict, chosen: str, override: bool) -> str:
    rows = "\n".join(
        f"| {r['pillar']} | {r['target']:.2f} | {r['share_last20']:.2f} | {r['deficit']:+.3f} | "
        f"x{r['multiplier']} | {r['blocked'] or ''} | {'yes' if r['forced'] else ''} |"
        for r in sug["table"]
    )
    why = "the owner's prompt names it (override)" if override else f"the pillar rules suggest it (history n={sug['history_n']})"
    return (
        f"# Pillar decision: {eid}\n\nWritten automatically by `cog-conductor start` from `cog pillar suggest`.\n\n"
        "| pillar | target | last 20 | deficit | multiplier | blocked | forced |\n| --- | --- | --- | --- | --- | --- | --- |\n"
        f"{rows}\n\n**Chosen: {chosen}**, because {why}.\n"
    )


def prepare_research_context(eid: str, folder: Path, plan: dict) -> str:
    """Populate 01_research/channel_brief.md, pillar_decision.md, and DB pillar automatically at startup."""
    res_dir = folder / STAGES[1]
    res_dir.mkdir(parents=True, exist_ok=True)
    (res_dir / "channel_brief.md").write_text(channel_brief_md(eid, _cog("brief"), plan), encoding="utf-8", newline="\n")
    sug = _cog("pillar", "suggest", "--episode", eid)
    chosen = plan["pillar"] or sug["suggested"]
    _cog("episode", "set", eid, "--pillar", chosen)
    (res_dir / "pillar_decision.md").write_text(pillar_md(eid, sug, chosen, bool(plan["pillar"])), encoding="utf-8", newline="\n")
    return chosen


def load_plan(path: str) -> dict:
    try:
        return normalise(json.loads(Path(path).read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        if isinstance(exc, PlanError):
            raise
        raise PlanError(f"cannot read {path}: {exc}") from exc


def main() -> int:
    ap = argparse.ArgumentParser(description="Producer helper: validate the run plan, preflight, start an episode")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("template", help="print a blank run plan with every field explained")
    p = sub.add_parser("plan", help="validate and normalise a run plan"); p.add_argument("--plan", required=True)
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("preflight"); p.add_argument("--stages", default="1-6"); p.add_argument("--antigravity", action="store_true")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("start", help="create the episode from a valid plan and populate research context")
    p.add_argument("--plan", required=True); p.add_argument("--slug", required=True); p.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.cmd == "template":
        print(json.dumps(TEMPLATE, indent=1))
        return 0
    if args.cmd == "preflight":
        r = preflight(parse_stages(args.stages), args.antigravity)
        ok = all(c["ok"] for c in r if c["required"])
        if args.json:
            print(json.dumps({"ok": ok, "checks": r}, indent=1))
        else:
            for c in r:
                print(f"  {'ok  ' if c['ok'] else 'FAIL'} {c['check']:<42} {c['detail']}")
            print(f"preflight: {'PASS' if ok else 'FAIL'}")
        return 0 if ok else 1
    try:
        plan = load_plan(args.plan)
    except PlanError as exc:
        print(f"run plan refused: {exc}", file=sys.stderr)
        return 2
    if args.cmd == "plan":
        print(json.dumps(plan, indent=1) if args.json else plan["summary"])
        return 0

    cmd = [
        *COG,
        "--json",
        "episode",
        "new",
        "--slug",
        args.slug,
        "--kind",
        plan["kind"],
        "--prompt",
        plan["prompt"],
        "--options",
        json.dumps(episode_options(plan)),
    ]
    if plan["duration_s"]:
        cmd += ["--duration", str(plan["duration_s"])]
    if plan["pillar"]:
        cmd += ["--pillar", plan["pillar"]]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    if p.returncode:
        print(f"conductor: cog episode new failed: {p.stderr.strip()[:300]}", file=sys.stderr)
        return 2
    ep = json.loads(p.stdout)
    folder = ROOT / ep["folder"]
    plan["episode"] = ep
    (folder / "run_plan.json").write_text(json.dumps(plan, indent=1), encoding="utf-8", newline="\n")
    try:
        plan["pillar_chosen"] = prepare_research_context(ep["id"], folder, plan)
    except RuntimeError as exc:
        print(f"conductor: episode {ep['id']} created, but research context prep failed: {exc}", file=sys.stderr)
        return 2
    (folder / "run_plan.json").write_text(json.dumps(plan, indent=1), encoding="utf-8", newline="\n")
    print(
        json.dumps(plan, indent=1)
        if args.json
        else f"{ep['id']}\n{plan['summary']}\nresearch context ready (pillar {plan['pillar_chosen']}); next: research"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
