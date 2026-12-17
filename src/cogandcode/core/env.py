"""Unified .env loader shared by all Cog & Code CLIs."""
from __future__ import annotations

import os
from pathlib import Path


def repo_root(start: Path | None = None) -> Path:
    """Locate the repository root (COG_ROOT env override, or walk up to pyproject.toml/.git)."""
    override = os.environ.get("COG_ROOT", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    here = (start or Path(__file__)).resolve()
    if here.is_file():
        here = here.parent
    for candidate in (here, *here.parents):
        if (candidate / "pyproject.toml").is_file() or (
            (candidate / ".git").exists() and (candidate / "AGENTS.md").is_file()
        ):
            return candidate
    return Path(__file__).resolve().parents[3]


def load_env(root: Path | None = None) -> None:
    """Read the repo's .env (plain KEY=value lines). Real environment variables always win."""
    env_file = (root or repo_root()) / ".env"
    if not env_file.is_file():
        return
    for raw in env_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())
