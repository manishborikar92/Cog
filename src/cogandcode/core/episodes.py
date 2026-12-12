"""Shared episode constants and CLI lookup helpers."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from .paths import repo_root

STAGES = {
    1: "01_analysis",
    2: "02_pillar",
    3: "03_research",
    4: "04_script",
    5: "05_audio",
    6: "06_animation",
    7: "07_thumbnail",
    8: "08_qa",
    9: "09_publish",
}
STAGE_NAMES = {
    1: "analysis",
    2: "pillar",
    3: "research",
    4: "script",
    5: "audio",
    6: "animation",
    7: "thumbnail",
    8: "qa",
    9: "publish",
    10: "retro",
}
PUBLISH_STAGE, RETRO_STAGE = 9, 10             # current_stage 10 = published, retros pending
AUTO_STAGES = {1, 2}                         # written by cog-conductor start (no agent)
AGY_STAGES = {3, 7, 9, 10}                   # Antigravity may run these; never the script (4)
CLAUDE_ONLY = {4: "the script", 5: "audio", 6: "animation/VFX", 8: "QA"}
EARLY_START = {7: 5}   # the thumbnail may start once the episode reaches stage 5 (script locked) and run beside 5-6
GATES = ("topic_pick", "script_lock", "final_approval")

# Pipeline v5 (plan_version 5, docs/proposals/2026-12-12-v5-plan-of-record.md): stage 4 grows two steps inside it,
# 4b the scene and camera plan (04_script/scene_plan.json) and 4c the animatic (04b_animatic/), both before
# script_lock; delivery moves to 30 fps (D13). Earlier plan versions keep their rules.
V5 = 5
ANIMATIC_DIR = "04b_animatic"


def is_v5(options: dict | None) -> bool:
    return (options or {}).get("plan_version", 1) >= V5


def delivery_fps(options: dict | None) -> int:
    """The frame rate an episode renders and delivers at: 30 from v5 (D13), 60 before."""
    return 30 if is_v5(options) else 60

# what each stage folder must hold (the code's copy of the AGENTS.md stage table; cog validate enforces it)
STAGE_CONTRACTS = {
    1: "channel_brief.md (automatic: cog-conductor start)",
    2: "pillar_decision.md; pillar set in DB (automatic: cog-conductor start)",
    3: "topic_candidates.md, research_dossier.md; topic + claims with sources in DB; topic_pick gate",
    4: "story.md, script.md, storyboard.json, direction.md; v5 adds 4b scene_plan.json (plan_check PASS) and 4c "
       "04b_animatic/animatic.mp4 + motion.json (motion gate PASS) + frame_review.json; script_lock gate (hash)",
    5: "mix/mix.wav, voice/voice_timeline.json + captions.srt (unless wordless); assets in DB (Claude only)",
    6: "shot_plan.md, scenes/index.html, render/draft.mp4; episode_visuals in DB (Claude only)",
    7: "brief.md, concepts.md, 3+ designs, thumbnail.jpg; passing checks and design review; asset in DB",
    8: "qa_report.md, checks.json; passing qa_run in DB (Claude only, fresh context)",
    9: "metadata.json; final_approval gate; video row (unless no upload)",
}


def episode_readme(eid: str) -> str:
    rows = "\n".join(f"| {STAGES[n]}/ | {n} {STAGE_NAMES[n]} | {STAGE_CONTRACTS[n]} |" for n in STAGES)
    return (f"# {eid}\n\nEpisode folder (creative files only). State lives in PostgreSQL: `cog episode status {eid}`. "
            "The stage table is in AGENTS.md.\n\n"
            f"| Folder | Stage | Contract (checked by `cog validate {eid} <stage>`) |\n| --- | --- | --- |\n{rows}\n"
            "| render/ | outputs (gitignored) | draft.mp4, picture.mp4, final.mp4 |\n")


def cog_cmd() -> list[str]:
    return [sys.executable, "-m", "cogandcode.cli.cog"]


def run_cog_json(*args: str, root: Path | None = None) -> dict | list:
    base = root or repo_root()
    p = subprocess.run([*cog_cmd(), "--json", *args], capture_output=True, text=True, encoding="utf-8", cwd=base)
    if p.returncode:
        raise RuntimeError(f"cog {' '.join(args)} failed: {(p.stderr or p.stdout).strip()[:300]}")
    return json.loads(p.stdout)


def episode_status(eid: str, root: Path | None = None) -> dict:
    data = run_cog_json("episode", "status", eid, root=root)
    assert isinstance(data, dict)
    return data


def episode_dir(eid: str, root: Path | None = None) -> Path:
    base = root or repo_root()
    ep = episode_status(eid, root=base)
    ep_row = ep.get("episode", ep)
    return base / ep_row["folder_path"]
