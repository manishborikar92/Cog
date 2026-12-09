"""Canonical repository and runtime path resolution."""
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


def episodes_dir(root: Path | None = None) -> Path:
    return (root or repo_root()) / "episodes"


def render_dir(root: Path | None = None) -> Path:
    return (root or repo_root()) / "render"


def build_dir(root: Path | None = None) -> Path:
    return (root or repo_root()) / ".build"


def migrations_dir(root: Path | None = None) -> Path:
    return (root or repo_root()) / "db" / "migrations"


def assets_dir(root: Path | None = None) -> Path:
    return (root or repo_root()) / "assets"


def agents_dir(root: Path | None = None) -> Path:
    return (root or repo_root()) / ".agents"


def tests_dir(root: Path | None = None) -> Path:
    return (root or repo_root()) / "tests"


def user_config_dir() -> Path:
    return Path.home() / ".config" / "cog-and-code"
