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
AGY_STAGES = {1, 2, 3, 4, 7, 9, 10}            # Antigravity may run these (thumbnail included)
CLAUDE_ONLY = {5: "audio", 6: "animation/VFX", 8: "QA"}
GATES = ("topic_pick", "script_lock", "final_approval")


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
