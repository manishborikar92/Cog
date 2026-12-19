"""Shared episode constants and CLI lookup helpers for the Cog & Code functional pipeline."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from .paths import repo_root

# Functional directory names; integer keys preserve sequential ordering in episode.json stage_runs.
STAGES = {
    1: "research",
    2: "story",
    3: "audio",
    4: "animation",
    5: "qa",
    6: "publish",
}
STAGE_NAMES = {
    1: "research",
    2: "story",
    3: "audio",
    4: "animation",
    5: "qa",
    6: "publish",
    7: "retro",
}
THUMBNAIL_DIR = "thumbnail"
RETRO_FILE = "retro.md"
PUBLISH_STAGE, RETRO_STAGE = 6, 7
AUTO_PREP = "cog-conductor start writes research/channel_brief.md and research/pillar_decision.md automatically"
AGY_RUN_STAGES = {1, 7}  # research and retro run directly through `cog-agy run`
AGY_TURN_SKILLS = {"researcher", "thumbnail-designer", "publisher", "visual-researcher", "video-reviewer"}
CLAUDE_ONLY = {
    2: "story, script and creative direction",
    3: "single narrator TTS, base.en verification and master mix",
    4: "HyperFrames animation and delivery render",
    5: "automated QA suite and verdict recording",
    6: "single scheduled private YouTube upload",
}
GATES = ("topic_pick", "script_lock", "audio_listen", "final_approval")

STAGE_CONTRACTS = {
    1: "research/channel_brief.md, pillar_decision.md, topic_candidates.md, research_dossier.md; "
       "pillar + topic in episode.json + >= 3 claims (>= 2 independent sources) in research/claims.json; topic_pick gate",
    2: "story/story.md, script.md, direction.md, storyboard.json (auto-generated), viewer_read.json (1 cold read); "
       "script_lock gate (SHA-256)",
    3: "audio/voice/voice.wav, voice_timeline.json, words.json (ElevenLabs timing + base.en check), captions.srt, "
       "pacing_report.json (pauses opened after the take) and passing delivery_report.json (unless wordless); audio/mix/mix.wav & passing mix_report.json; generations.json + audio assets in assets.json; "
       "audio_listen owner gate before animation",
    4: "animation/shot_plan.md, animation/scenes/index.html, scenes/data/timeline.js, render/final.mp4, "
       "visual fingerprint in episode.json; plus thumbnail/brief.md, designs/main/index.html, thumbnail.jpg & passing "
       "non-deferred thumbnail_report.json + asset in assets.json",
    5: "qa/qa_report.md, checks.json, auto_findings.json, video_review.json (1 AI reviewer: antigravity OR claude, never both); "
       "passing entry in qa/history.json; publish/metadata.json, upload_plan.json & approval_packet.md ready for final_approval",
    6: "final_approval gate; single scheduled private upload verified + video recorded in episode.json (unless publish=none); "
       "retro.md at episode root completes +7d post-publish retro",
}


def episode_readme(eid: str) -> str:
    rows = "\n".join(f"| {STAGES[n]}/ | {STAGE_NAMES[n]} | {STAGE_CONTRACTS[n]} |" for n in STAGES)
    return (
        f"# {eid}\n\n"
        f"Episode folder (creative files and local manifests). Summary synced in `episodes/catalog.json`.\n"
        f"Check state with `cog episode status {eid}`.\n"
        "Pipeline rules and numeric specs live in `AGENTS.md` and `docs/specs/canonical.md`.\n\n"
        f"| Folder | Role | Contract (checked by `cog validate {eid} <index>`) |\n"
        f"| --- | --- | --- |\n"
        f"{rows}\n"
        f"| {THUMBNAIL_DIR}/ | thumbnail (parallel) | Custom 1-design 9:16 HTML/SVG thumbnail + `thumbnail_report.json` |\n"
        "| render/ | outputs (gitignored) | `picture.mp4`, `final.mp4` |\n"
        f"| {RETRO_FILE} | retro (+7d) | Single consolidated post-publish retrospective |\n"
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
