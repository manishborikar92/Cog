"""HyperFrames CLI resolution and pinned version helper."""
from __future__ import annotations

import json
import os
from pathlib import Path

from .env import load_env
from .paths import repo_root


def hyperframes_version(root: Path | None = None) -> str:
    pkg_path = (root or repo_root()) / "package.json"
    if not pkg_path.is_file():
        return "0.10.23"
    pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
    return str(pkg.get("config", {}).get("hyperframes") or pkg.get("hyperframes") or "0.10.23")


def _npx_cached_cli(version: str) -> Path | None:
    roots = []
    local_app = os.environ.get("LOCALAPPDATA", "").strip()
    if local_app:
        roots.append(Path(local_app) / "npm-cache" / "_npx")
    roots.append(Path.home() / ".npm" / "_npx")
    for npx_root in roots:
        if not npx_root.is_dir():
            continue
        for pkg_json in npx_root.glob("*/node_modules/hyperframes/package.json"):
            try:
                if json.loads(pkg_json.read_text(encoding="utf-8")).get("version") != version:
                    continue
            except (OSError, ValueError):
                continue
            for entry in ("bin/hyperframes.mjs", "dist/cli.js"):
                candidate = pkg_json.parent / entry
                if candidate.is_file():
                    return candidate
    return None


def find_cli(root: Path | None = None) -> Path | None:
    """Locate HyperFrames CLI: HYPERFRAMES_CLI -> local node_modules -> pinned npx cache -> plugin-cli."""
    base = root or repo_root()
    load_env(base)
    env = os.environ.get("HYPERFRAMES_CLI", "").strip()
    if env:
        p = Path(env).expanduser()
        if p.is_file():
            return p
    local_candidates = [
        base / "node_modules" / "hyperframes" / "bin" / "hyperframes.mjs",
        base / "node_modules" / "hyperframes" / "dist" / "cli.js",
        base / "node_modules" / ".bin" / ("hyperframes.cmd" if os.name == "nt" else "hyperframes"),
    ]
    for c in local_candidates:
        if c.is_file():
            return c
    pinned = _npx_cached_cli(hyperframes_version(base))
    if pinned is not None:
        return pinned
    skill_candidates = [
        Path.home() / ".claude" / "skills" / "hyperframes" / "scripts" / "plugin-cli.mjs",
        Path.home() / ".agents" / "skills" / "hyperframes" / "scripts" / "plugin-cli.mjs",
    ]
    for c in skill_candidates:
        if c.is_file():
            return c
    return None


def cli_cmd(cli_path: Path, *args: str) -> list[str]:
    if cli_path.suffix.lower() in (".mjs", ".js"):
        return ["node", str(cli_path), *args]
    return [str(cli_path), *args]
