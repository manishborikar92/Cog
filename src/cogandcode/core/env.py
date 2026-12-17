"""Unified .env.local loader and secret persistence helper shared by Cog & Code CLIs."""
from __future__ import annotations

import os
import stat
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


def env_local_path(root: Path | None = None) -> Path:
    """Return the canonical project .env.local path."""
    return (root or repo_root()) / ".env.local"


def _parse_env_value(raw_val: str) -> str:
    val = raw_val.strip()
    if len(val) >= 2 and val[0] == "'" and val[-1] == "'":
        return val[1:-1]
    if len(val) >= 2 and val[0] == '"' and val[-1] == '"' and not val[1:-1].lstrip().startswith("{"):
        return val[1:-1]
    return val


def load_env(root: Path | None = None) -> None:
    """Load variables from .env.local (with .env fallback). Real environment variables always win."""
    base = root or repo_root()
    for fname in (".env.local", ".env"):
        env_file = base / fname
        if not env_file.is_file():
            continue
        for raw in env_file.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), _parse_env_value(v))


def upsert_env_var(key: str, value: str | None, root: Path | None = None) -> Path:
    """Set or remove a KEY=VALUE entry inside .env.local and sync os.environ."""
    env_file = env_local_path(root)
    lines = env_file.read_text(encoding="utf-8").splitlines() if env_file.is_file() else []
    out: list[str] = []
    replaced = False
    for raw in lines:
        stripped = raw.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            existing_k, _ = stripped.split("=", 1)
            if existing_k.strip() == key:
                if value is not None and not replaced:
                    out.append(f"{key}={value}")
                    replaced = True
                continue
        out.append(raw)
    if value is not None and not replaced:
        out.append(f"{key}={value}")
    content = "\n".join(out) + ("\n" if out else "")
    env_file.write_text(content, encoding="utf-8")
    try:
        os.chmod(env_file, stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass
    if value is None:
        os.environ.pop(key, None)
    else:
        os.environ[key] = value
    return env_file
