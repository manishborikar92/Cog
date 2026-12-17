# Cog & Code

Story-driven YouTube Shorts (`@cogandcode`) explaining hidden mechanics, engineering tricks, and clever systems inside everyday things (`<= 180 s`, 1080×1920).

## Repository Structure

```text
AGENTS.md                 Agent instructions & topic-dedup workflow (CLAUDE.md / GEMINI.md forward here)
pyproject.toml            Minimal Python package exposing `cog-yt` and `cog-voice`
db/schema.sql             Single PostgreSQL table (`covered_topics`) + pg_trgm/tsvector GIN indexes
src/cogandcode/
  core/env.py             Shared `.env` loader & repo root helper
  cli/yt.py               `cog-yt` — YouTube Data API v3 & Analytics API v2 CLI
  cli/elevenlabs.py       `cog-voice` — ElevenLabs TTS CLI
docs/
  SETUP.md                Windows setup for `.venv`, `local-postgres`, YouTube OAuth, and ElevenLabs
  reference/
    yt-cli.md             `cog-yt` command reference
    elevenlabs-cli.md     `cog-voice` command reference
assets/branding/          Channel banner and mascot art
episodes/                 Archives of published YouTube Shorts (`render/final.mp4`, thumbnails, scripts, receipts)
tests/                    Unit tests (`test_cli_surface.py`, `test_cast_offline.py`)
```

## Quick Start

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
.venv\Scripts\cog-yt.exe --help
.venv\Scripts\cog-voice.exe --help
.venv\Scripts\pytest.exe
```

See [docs/SETUP.md](docs/SETUP.md) for PostgreSQL (`local-postgres`), `.env.local`, YouTube OAuth, and ElevenLabs key setup.
