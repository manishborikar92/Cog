"""Shared episode constants and CLI lookup helpers for the 6-stage lean pipeline."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from .paths import repo_root

STAGES = {
    1: "01_research",
    2: "02_script",
    3: "03_audio",
    4: "04_animation",
    5: "05_qa",
    6: "06_publish",
}
STAGE_NAMES = {
    1: "research",
    2: "script",
    3: "audio",
    4: "animation",
    5: "qa",
    6: "publish",
    7: "retro",
}
THUMBNAIL_DIR = "04_thumbnail"
PUBLISH_STAGE, RETRO_STAGE = 6, 7
AUTO_PREP = "cog-conductor start writes 01_research/channel_brief.md and pillar_decision.md automatically"
AGY_RUN_STAGES = {1, 7}  # full stages cog-agy run handles; support turns cover thumbnail-designer & metadata
AGY_TURN_SKILLS = {"researcher", "thumbnail-designer", "publisher", "visual-researcher"}
CLAUDE_ONLY = {
    2: "the script and creative direction",
    3: "audio, alignment and master mix",
    4: "HyperFrames animation and delivery render",
    5: "QA suite and approval verdict",
    6: "the single public YouTube upload",
}
GATES = ("topic_pick", "script_lock", "final_approval")

STAGE_CONTRACTS = {
    1: "channel_brief.md & pillar_decision.md (cog-conductor), topic_candidates.md, research_dossier.md; "
       "pillar + topic + >= 3 sourced claims (>= 2 sources) in DB; topic_pick gate",
    2: "script.md, direction.md, storyboard.json (auto-generated), viewer_read.json (1 cold read); "
       "script_lock gate (hash)",
    3: "voice/voice.wav, voice/voice_timeline.json, voice/words.json, voice/captions.srt (unless wordless); "
       "mix/mix.wav & passing mix_report.json (master/stereo/masking); voice_generations + audio assets in DB (Claude only)",
    4: "04_animation/shot_plan.md, 04_animation/scenes/index.html, scenes/data/timeline.js, render/final.mp4, "
       "episode_visuals in DB; plus 04_thumbnail/brief.md, designs/main/index.html, thumbnail.jpg & passing "
       "non-deferred thumbnail_report.json + asset in DB",
    5: "05_qa/qa_report.md, checks.json, findings.json, frame_review.json (1 cold review); passing qa_run in DB; "
       "06_publish/metadata.json, upload_plan.json & approval_packet.md ready for final_approval (Claude only)",
    6: "final_approval gate; single scheduled upload verified + videos row in DB (unless publish=none); "
       "retro.md at episode root completes post-publish retro (+7d, stage 7)",
}


def episode_readme(eid: str) -> str:
    rows = "\n".join(f"| {STAGES[n]}/ | {n} {STAGE_NAMES[n]} | {STAGE_CONTRACTS[n]} |" for n in STAGES)
    return (
        f"# {eid}\n\n"
        f"Episode folder (creative files only). State lives in PostgreSQL: `cog episode status {eid}`.\n"
        "The lean one-pass stage contract is defined in `AGENTS.md` and `src/cogandcode/core/episodes.py`.\n\n"
        f"| Folder | Stage | Contract (checked by `cog validate {eid} <stage>`) |\n"
        f"| --- | --- | --- |\n"
        f"{rows}\n"
        f"| {THUMBNAIL_DIR}/ | 4 (parallel) | Custom 1-design 9:16 HTML/SVG thumbnail + `thumbnail_report.json` |\n"
        "| render/ | outputs (gitignored) | `picture.mp4`, `final.mp4` |\n"
        "| retro.md | 7 retro | Single consolidated +7d post-publish retrospective |\n"
    )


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
