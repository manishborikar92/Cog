"""Shared PostgreSQL connection and database settings."""
from __future__ import annotations

import os
from pathlib import Path

from .env import load_env


class CogError(Exception):
    """Domain or CLI error in Cog & Code database/workflow operations."""


def pg_container() -> str:
    load_env()
    return os.environ.get("COG_PG_CONTAINER", "local-postgres")


def backup_dir() -> Path:
    load_env()
    return Path(os.environ.get("COG_BACKUP_DIR", Path.home() / "Backups" / "cogandcode"))


def connect(timeout: int = 5):
    """Open a psycopg dict_row connection to PostgreSQL using DATABASE_URL."""
    load_env()
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise CogError("DATABASE_URL is not set. Create .env.local from .env.local.example (see docs/SETUP.md).")
    try:
        import psycopg
        from psycopg.rows import dict_row
    except ImportError as exc:  # pragma: no cover
        raise CogError('psycopg is missing: run `.venv\\Scripts\\python.exe -m pip install -e ".[dev]"`') from exc
    container = pg_container()
    try:
        return psycopg.connect(url, row_factory=dict_row, connect_timeout=timeout)
    except psycopg.OperationalError as exc:
        raise CogError(
            f"Cannot reach PostgreSQL ({exc.__class__.__name__}). Is Docker Desktop running and the "
            f"'{container}' container up? Try: docker start {container}"
        ) from exc
