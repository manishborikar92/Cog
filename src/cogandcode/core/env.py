"""Unified .env.local loader shared by all Cog & Code CLIs."""
from __future__ import annotations

import os
from pathlib import Path

from .paths import repo_root


def load_env(root: Path | None = None) -> None:
    """Read the repo's .env.local (plain KEY=value lines). Real environment variables always win."""
    env_file = (root or repo_root()) / ".env.local"
    if not env_file.is_file():
        return
    for raw in env_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())
