"""Unified .env.local loader and atomic updater shared by all Cog & Code CLIs."""
from __future__ import annotations

import os
import stat
from pathlib import Path

from .paths import repo_root


def env_file_path(root: Path | None = None) -> Path:
    return (root or repo_root()) / ".env.local"


def _strip_quotes(val: str) -> str:
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1]
    return val


def load_env(root: Path | None = None) -> None:
    """Read the repo's .env.local (plain KEY=value lines). Real environment variables always win."""
    env_file = env_file_path(root)
    if not env_file.is_file():
        return
    for raw in env_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), _strip_quotes(v.strip()))


def set_env_var(key: str, value: str, root: Path | None = None) -> Path:
    """Atomically set or update KEY=value inside .env.local while preserving comments and other keys."""
    if "\n" in value or "\r" in value:
        raise ValueError(f"Environment value for {key} must be single-line.")
    env_file = env_file_path(root)
    lines = env_file.read_text(encoding="utf-8").splitlines() if env_file.is_file() else []
    new_line = f"{key}={value}"
    updated = False
    out: list[str] = []
    for raw in lines:
        stripped = raw.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            k, _ = stripped.split("=", 1)
            if k.strip() == key:
                out.append(new_line)
                updated = True
                continue
        out.append(raw)
    if not updated:
        if out and out[-1].strip():
            out.append("")
        out.append(new_line)
    tmp = env_file.with_suffix(".local.tmp")
    tmp.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    try:
        os.chmod(tmp, stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass
    os.replace(tmp, env_file)
    os.environ[key] = value
    return env_file


def unset_env_var(key: str, root: Path | None = None) -> bool:
    """Remove KEY=... from .env.local and os.environ. Returns True if the key existed in the file."""
    env_file = env_file_path(root)
    existed_env = os.environ.pop(key, None) is not None
    if not env_file.is_file():
        return existed_env
    lines = env_file.read_text(encoding="utf-8").splitlines()
    out: list[str] = []
    removed = False
    for raw in lines:
        stripped = raw.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            k, _ = stripped.split("=", 1)
            if k.strip() == key:
                removed = True
                continue
        out.append(raw)
    if removed:
        tmp = env_file.with_suffix(".local.tmp")
        tmp.write_text(("\n".join(out) + "\n") if out else "", encoding="utf-8", newline="\n")
        try:
            os.chmod(tmp, stat.S_IRUSR | stat.S_IWUSR)
        except OSError:
            pass
        os.replace(tmp, env_file)
    return removed or existed_env
