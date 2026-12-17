# Setup Guide (Windows, PowerShell)

Setup guide for the Cog & Code repository (`cog-yt`, `cog-voice`, and PostgreSQL `covered_topics` deduplication).

## 1. Prerequisites

| Tool | Version / Notes | Check |
| --- | --- | --- |
| Windows 11, PowerShell | PowerShell 5.1+ / 7+ | `$PSVersionTable.PSVersion` |
| Python | 3.10+ | `python --version` |
| Docker Desktop | Running `local-postgres` | `docker ps` |
| FFmpeg | Optional (`cog-voice cast` / `generate --normalize`) | `ffmpeg -version` |

## 2. Python Environment

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

This installs only the two project CLIs: `cog-yt` and `cog-voice`.

## 3. PostgreSQL (`covered_topics`)

PostgreSQL runs in the `local-postgres` Docker container on `127.0.0.1:5432`, holding the `cogandcode` database owned by `cogandcode_app` (non-superuser) with a single `covered_topics` table defined in [`db/schema.sql`](../db/schema.sql).

If the container is stopped:

```powershell
docker start local-postgres
```

To initialize the schema on a fresh database:

```powershell
$pw = python -c "import secrets; print(secrets.token_urlsafe(24))"
docker exec local-postgres psql -U postgres -c "CREATE ROLE cogandcode_app LOGIN PASSWORD '$pw' NOSUPERUSER NOCREATEDB NOCREATEROLE;"
docker exec local-postgres psql -U postgres -c "CREATE DATABASE cogandcode OWNER cogandcode_app;"
docker exec local-postgres psql -U postgres -d cogandcode -c "CREATE EXTENSION IF NOT EXISTS pg_trgm; REVOKE ALL ON DATABASE cogandcode FROM PUBLIC; ALTER SCHEMA public OWNER TO cogandcode_app;"
Get-Content db\schema.sql -Raw | docker exec -i local-postgres psql -U cogandcode_app -d cogandcode -v ON_ERROR_STOP=1
Copy-Item .env.local.example .env.local
(Get-Content .env.local) -replace "CHANGE_ME", $pw | Set-Content -Encoding ascii .env.local
```

To back up or query `covered_topics`:

```powershell
docker exec local-postgres pg_dump -U cogandcode_app -d cogandcode -Fc -f /tmp/cogandcode.dump
docker exec local-postgres psql -U cogandcode_app -d cogandcode -c "SELECT episode_id, youtube_video_id, title, published_at FROM covered_topics ORDER BY published_at;"
```

## 4. Secrets

All project credentials live in gitignored [`.env.local`](../.env.local) in the repo root (created from [`.env.local.example`](../.env.local.example)), and must never be committed or pasted in chat:

- `DATABASE_URL` — PostgreSQL connection string for `cogandcode_app`
- `ELEVENLABS_API_KEY` — ElevenLabs API key (`cog-voice`)
- `YT_CLIENT_SECRETS_JSON` & `YT_TOKEN_JSON` — Google OAuth Desktop client & user token JSON (`cog-yt`)

## 5. YouTube API (`cog-yt`)

1. In Google Cloud Console, enable **YouTube Data API v3** and **YouTube Analytics API**, configure the OAuth consent screen (`youtube`, `youtube.force-ssl`, `yt-analytics.readonly`), and set `YT_CLIENT_SECRETS_JSON` in `.env.local` (single-line JSON of the Desktop OAuth client).
2. Sign in and pick the **Cog & Code** Brand Account (`cog-yt` stores `YT_TOKEN_JSON` in `.env.local`):

```powershell
.venv\Scripts\cog-yt.exe auth login --force
.venv\Scripts\cog-yt.exe auth status --verify
```

> **Token expiry:** While the OAuth consent app is in Testing mode, refresh tokens expire every 7 days (`invalid_grant`). Run `.venv\Scripts\cog-yt.exe auth login --force` to refresh, or publish the OAuth app to *In production* in Google Cloud Console.

## 6. ElevenLabs (`cog-voice`)

1. Store your ElevenLabs API key in `.env.local` (`ELEVENLABS_API_KEY`) via `auth set-key` (Text to Speech, Voices, Voice Generation, Models, User, History, Pronunciation Dictionaries enabled):

```powershell
.venv\Scripts\cog-voice.exe auth set-key
.venv\Scripts\cog-voice.exe account status
```

2. Active narrator voice reference: **Archel – Calm, Clear Narrator** (`voice_id`: `iLODXmmvhNvcXUUOnMgO`, default model `eleven_v4`).

## 7. Verification

```powershell
.venv\Scripts\cog-yt.exe auth status --verify
.venv\Scripts\cog-voice.exe auth status --verify
.venv\Scripts\cog-voice.exe account status
.venv\Scripts\pytest.exe
```
