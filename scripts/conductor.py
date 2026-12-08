r"""conductor.py: the Conductor's deterministic half. It turns an owner prompt into a run plan (control phrases ->
episode options, gate modes, a runner per stage), checks the machine before a run, and creates the episode.
The Conductor skill (.agents/skills/conductor/SKILL.md) does the rest.

    .venv\Scripts\python.exe scripts\conductor.py plan "<prompt>" [--json]
    .venv\Scripts\python.exe scripts\conductor.py preflight [--stages 1-4] [--json]
    .venv\Scripts\python.exe scripts\conductor.py start "<prompt>" --slug <slug> [--json]

The control phrases are listed in docs/PROMPT_BOOK.md. Routing is fixed by AGENTS.md: Antigravity may run only
stages 1-4, 8 and 9; audio (5), animation and VFX (6) and QA (7) always run in Claude Code, and a request to
hand them to Antigravity is declined with a one-line note.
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

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
COG = [PY, str(ROOT / "scripts" / "cog.py")]
STAGE_NAMES = {1: "analysis", 2: "pillar", 3: "research", 4: "script", 5: "audio", 6: "animation", 7: "QA",
               8: "publish", 9: "retro"}
AGY_STAGES = {1, 2, 3, 4, 8, 9}
CLAUDE_ONLY = {5: "audio", 6: "animation/VFX", 7: "QA"}
# words in "use Antigravity for …" -> stages
STAGE_WORDS = [
    (r"\b(?:everything|all(?: the)? stages|the whole (?:thing|pipeline)|end to end)\b", {1, 2, 3, 4, 5, 6, 7, 8, 9}),
    (r"\btext stages\b", {1, 2, 3, 4, 8, 9}),
    (r"\b(?:channel )?analysis\b|\bbrief\b", {1}),
    (r"\bpillars?\b", {2}),
    (r"\bresearch\b|\btopics?\b", {3}),
    (r"\bscripts?\b|\bstory\b|\bstoryboard\b|\bwriting\b", {4}),
    (r"\baudio\b|\bvoice\b|\bsound\b|\bmusic\b|\bsfx\b|\bmix\b", {5}),
    (r"\banimation\b|\banimate\b|\bvfx\b|\bvisuals?\b|\bscenes?\b|\brender(?:ing)?\b", {6}),
    (r"\bqa\b|\bquality\b|\breview(?:ing)? the (?:video|render)\b", {7}),
    (r"\bpublish(?:ing)?\b|\bupload(?:ing)?\b|\bmetadata\b", {8}),
    (r"\bretros?\b|\bmetrics\b", {9}),
]
STOP_PHRASES = [
    (r"\bstop (?:before|ahead of) (?:the )?(?:audio|voice)\b|\bup to (?:the )?script\b|\bstop after (?:the )?script\b"
     r"|\bscript only\b|\bjust the script\b", 4),
    (r"\bstop (?:before|ahead of) (?:the )?animation\b|\bstop after (?:the )?audio\b", 5),
    (r"\bstop (?:before|ahead of) (?:the )?qa\b|\bstop after (?:the )?animation\b", 6),
    (r"\bstop (?:before|ahead of) (?:publish(?:ing)?|upload(?:ing)?)\b|\bstop after qa\b", 7),
    (r"\bstop after (?:the )?(?:research|topic)\b|\bjust (?:the )?research\b", 3),
]
PILLARS = r"\bpillar ([abcd])\b"          # only an explicit "pillar X" overrides the pillar rules
FAMILIES = {"illustrated-diorama": r"\bdiorama\b", "blueprint-cutaway": r"\bblueprint\b|\bcutaway\b",
            "editorial-paper": r"\beditorial\b|\bnewsprint\b|\bpaper style\b", "micro-world": r"\bmicro[- ]?world\b",
            "live-interface": r"\blive interface\b|\binterface style\b|\bui style\b"}


def plan(prompt: str) -> dict:
    p = " ".join(prompt.lower().split())
    opts: dict = {}
    notes: list[str] = []
    runners = {s: "claude" for s in STAGE_NAMES}

    if re.search(r"\bno review(?: needed)?\b|\bdon'?t (?:ask|wait) for (?:my )?(?:review|approval)\b|\bfully automatic\b", p):
        opts["no_review"] = True
    if re.search(r"\b(?:let me|i'?ll|i want to) (?:pick|choose) the topic\b|\bshow me (?:the )?topics\b|\bpick topic\b", p):
        opts["pick_topic"] = True
    if re.search(r"\bwordless\b|\bno (?:voice|narration|voiceover)\b|\bmusic only\b", p):
        opts["wordless"] = True
    if re.search(r"\banimatic\b", p):
        opts["animatic"] = True
        opts.setdefault("stop_after", 4)
    for rx, n in STOP_PHRASES:
        if re.search(rx, p):
            opts["stop_after"] = min(n, opts.get("stop_after", n))
    if re.search(r"\b(?:don'?t|do not|no) (?:publish|upload|schedule)\b|\bno upload\b", p):
        opts["publish"] = "none"
    kind = "short"
    if re.search(r"\bdry[- ]run\b|\btest run\b", p):
        kind = "dry_run"
        opts["publish"] = "none"

    # "use Antigravity for X and Y" (also "with Antigravity", "let Antigravity do"): read the list after it,
    # part by part (commas and "and"), until a part names no stage
    for m in re.finditer(r"(?:use|using|with|let|have|give)\s+(?:the\s+)?antigravity\s+(?:for|to do|do|run|on|handle)?\s*"
                         r"([^.;!?]*)", p):
        wanted: set[int] = set()
        for part in re.split(r",|\band\b|&|/|\+", m.group(1)):
            got = set().union(*[st for rx, st in STAGE_WORDS if re.search(rx, part)]) if part.strip() else set()
            if part.strip() and not got:
                break
            wanted |= got
        for s_ in sorted(wanted):
            if s_ in AGY_STAGES:
                runners[s_] = "antigravity"
        refused = sorted(s_ for s_ in wanted if s_ in CLAUDE_ONLY)
        if refused:
            names = [CLAUDE_ONLY[s_] for s_ in refused]
            names = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " or " + names[-1]
            notes.append(f"Antigravity can't run {names}; Claude Code runs {'those stages' if len(refused) > 1 else 'that stage'} "
                         f"(AGENTS.md routing).")
    if any(v == "antigravity" for v in runners.values()):
        opts["runners"] = {str(s): r for s, r in runners.items() if r == "antigravity"}

    m = re.search(r"\b(\d{2,3})\s*(?:-|\s)?(?:s|sec|secs|second|seconds)\b", p)
    duration = float(m.group(1)) if m else None
    if duration and not 40 <= duration <= 180:
        notes.append(f"{duration:.0f} s is outside the 40-180 s range; the story will choose a length inside it.")
        duration = None
    m = re.search(PILLARS, p)
    pillar = m.group(1).upper() if m else None
    family = next((k for k, rx in FAMILIES.items() if re.search(rx, p)), None)
    if family:
        opts["family"] = family
    # "schedule it for 2026-12-20 18:30", "publish at 18:00", "publish tomorrow 6 pm": the phrase must look like a
    # time (a digit or a day word), so "stop before publishing" is never read as a slot. The Publisher turns it
    # into an exact 'YYYY-MM-DD HH:MM' IST.
    m = re.search(r"\b(?:schedule|publish|post|upload)(?:ed|ing)?\s+(?:it\s+)?(?:(?:for|at|on)\s+)?([0-9a-z: -]+?)(?=[.;,!?]|$)", p)
    when = m.group(1).strip() if m else ""
    if when and re.search(r"\d|\b(?:today|tonight|tomorrow|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", when) \
            and opts.get("publish") != "none":
        opts["publish_at"] = when
    m = re.search(r"\babout\s+(.+?)(?=[.;!?]|$|,\s*(?:use|stop|no|don|with|schedule|publish|in the)\b)", prompt, re.I)
    topic = m.group(1).strip() if m else None

    stop = opts.get("stop_after")
    gates = {"topic_pick": "pause" if opts.get("pick_topic") else "auto",
             "script_lock": "auto" if opts.get("no_review") else "pause",
             "final_approval": "auto" if opts.get("no_review") else "pause"}
    stages = [s for s in range(1, 9) if not stop or s <= stop]
    if opts.get("publish") == "none" and 8 in stages:
        notes.append("Stage 8 writes the metadata and the approval packet but makes no upload.")
    paid_public = []
    if 5 in stages and not opts.get("wordless"):
        paid_public.append("ElevenLabs voice generation (stage 5)")
    if 8 in stages and opts.get("publish") != "none":
        paid_public.append("YouTube upload (stage 8)")
    return {"prompt": prompt, "kind": kind, "options": opts, "gates": gates, "duration": duration, "pillar": pillar,
            "topic_hint": topic, "stages": stages, "runners": {s: runners[s] for s in stages}, "notes": notes,
            "paid_or_public": paid_public,
            "summary": summary_line(stages, runners, gates, opts, notes)}


def summary_line(stages, runners, gates, opts, notes) -> str:
    agy = [str(s) for s in stages if runners[s] == "antigravity"]
    parts = [f"stages {stages[0]}-{stages[-1]}", "Claude runs " + ("every stage" if not agy else f"all but {', '.join(agy)} (Antigravity)")]
    parts.append("gates: " + ", ".join(f"{g} {m}" for g, m in gates.items()))
    if opts.get("stop_after"):
        parts.append(f"stops after stage {opts['stop_after']} ({STAGE_NAMES[opts['stop_after']]})")
    if opts.get("publish") == "none":
        parts.append("no upload")
    return "; ".join(parts) + ("" if not notes else " | " + " ".join(notes))


def _ok(cmd: list[str], timeout=60) -> tuple[bool, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=ROOT, encoding="utf-8", errors="replace")
        return p.returncode == 0, (p.stdout or p.stderr).strip().splitlines()[0] if (p.stdout or p.stderr).strip() else ""
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)[:120]


def preflight(stages: set[int], antigravity: bool = False) -> list[dict]:
    res = []

    def add(name, ok, detail, needed=True):
        res.append({"check": name, "ok": bool(ok), "detail": detail, "required": needed})

    # the machine checks from `cog preflight`; which ones are required depends on the stages in the run
    p = subprocess.run([*COG, "--json", "preflight"], capture_output=True, text=True, cwd=ROOT, encoding="utf-8")
    try:
        machine = json.loads(p.stdout)["checks"]
    except (ValueError, KeyError):
        machine = {"postgres": {"ok": False, "detail": (p.stderr or p.stdout).strip()[:120]}}
    need = {"docker": True, "postgres": True, "schema": True, "ffmpeg": bool(stages & {5, 6, 7}),
            "node": bool(stages & {6, 7}), "agy": antigravity, "agy_models": antigravity, "youtube_token": 8 in stages}
    for name, c in machine.items():
        add(name, c.get("ok"), c.get("detail", ""), need.get(name, False))
    ok, d = _ok([*COG, "--json", "episode", "list"])
    add("database (cog)", ok, "reachable" if ok else d)
    add("blocked skills absent", not any((ROOT / base / "media-use").exists() for base in (".claude/skills", ".agents/skills")),
        "no media-use folder in the project skills")
    if stages & {6, 7}:
        hf = Path(os.path.expanduser("~/.claude/skills/hyperframes/scripts/plugin-cli.mjs"))
        add("HyperFrames CLI (pinned)", hf.exists(), str(hf) if hf.exists() else "missing: install the hyperframes skill")
        add("render kit vendored", (ROOT / "render" / "vendor" / "gsap.min.js").exists(), "render/vendor/gsap.min.js")
    if 5 in stages:
        cfg = Path(os.path.expanduser("~/.config/cog-and-code"))
        key_file = Path(os.environ.get("ELEVENLABS_KEY_PATH") or cfg / "elevenlabs_api_key")
        has_key = bool(os.environ.get("ELEVENLABS_API_KEY", "").strip()) or key_file.is_file()
        add("ElevenLabs key present (value not shown)", has_key, "ELEVENLABS_API_KEY or elevenlabs_cli.py auth set-key")
    return res


def parse_stages(spec: str) -> set[int]:
    out: set[int] = set()
    for part in spec.split(","):
        a, _, b = part.partition("-")
        out |= set(range(int(a), int(b or a) + 1))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Conductor helper: run plan, preflight, episode creation")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan"); p.add_argument("prompt"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("preflight"); p.add_argument("--stages", default="1-8"); p.add_argument("--antigravity", action="store_true")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("start"); p.add_argument("prompt"); p.add_argument("--slug", required=True)
    p.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.cmd == "plan":
        r = plan(args.prompt)
        print(json.dumps(r, indent=1) if args.json else r["summary"])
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
    r = plan(args.prompt)
    cmd = [*COG, "--json", "episode", "new", "--slug", args.slug, "--kind", r["kind"], "--prompt", args.prompt,
           "--options", json.dumps(r["options"])]
    if r["duration"]:
        cmd += ["--duration", str(r["duration"])]
    if r["pillar"]:
        cmd += ["--pillar", r["pillar"]]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    if p.returncode:
        print(f"conductor: cog episode new failed: {p.stderr.strip()[:300]}", file=sys.stderr)
        return 2
    ep = json.loads(p.stdout)
    r["episode"] = ep
    d = ROOT / ep["folder"]
    (d / "run_plan.json").write_text(json.dumps(r, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(r, indent=1) if args.json else f"{ep['id']}\n{r['summary']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
