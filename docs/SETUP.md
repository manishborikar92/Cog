# Setup guide (Windows, PowerShell)

This guide covers everything a fresh machine, or a new collaborator, needs to run the Cog & Code Shorts system. Run the commands from the repo root in PowerShell 7. `[you]` marks a step only you can do: a sign-in, a payment, or a Studio setting.

**Contents:**

1. [Prerequisites](#1-prerequisites)
2. [Repository](#2-repository)
3. [PostgreSQL](#3-postgresql)
4. [Secrets](#4-secrets)
5. [YouTube API](#youtube-api)
6. [ElevenLabs](#elevenlabs)
7. [Antigravity CLI](#antigravity-cli)
8. [Claude Code](#claude-code)
9. [YouTube Studio checklist](#youtube-studio-checklist)
10. [Verification](#verification)
11. [Troubleshooting](#troubleshooting)

## 1. Prerequisites

| Tool | Version | Check |
| --- | --- | --- |
| Windows 11, PowerShell 7 | | `$PSVersionTable.PSVersion` |
| Git | any recent | `git --version` |
| Python | 3.10+ | `python --version` |
| Node.js | 22.19+ | `node --version` |
| Docker Desktop | running | `docker ps` |
| FFmpeg | 7.x with libx264 | `ffmpeg -hide_banner -encoders \| Select-String libx264` |
| Chrome or Chromium | for HyperFrames rendering | |
| MiKTeX `[you]` | before the first maths episode only | `winget install MiKTeX.MiKTeX`, then allow on-the-fly package installs |

## 2. Repository

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r scripts\requirements.txt
cmd /c mklink /J .claude\skills .agents\skills
.venv\Scripts\python.exe scripts\scenes.py styletest illustrated-diorama
.venv\Scripts\python.exe scripts\scenes.py styletest blueprint-cutaway
.venv\Scripts\python.exe scripts\scenes.py styletest editorial-paper
.venv\Scripts\python.exe scripts\scenes.py styletest micro-world
.venv\Scripts\python.exe scripts\scenes.py styletest live-interface
.venv\Scripts\python.exe scripts\scenes.py kit render\tests\seek --three
```

- **Render kit:** GSAP, Three.js and the OFL fonts are vendored and tracked in `render/vendor/` and `render/brand/fonts/`, so a clone renders without `npm`. Run `cd render; npm install; npm run vendor` only to change their versions (pinned in `render/package.json`).
- **Kit copies:** every HyperFrames project gets its own copy of the kit in `kit/`. These copies are gitignored, so a fresh clone re-creates them with the `styletest` and `kit` commands above, and `scenes.py sync <episode>` for an episode.

- **Skills junction:** `.claude\skills` must be a junction to `.agents\skills`, so Claude Code and Antigravity share one copy. Check it with `Get-Item .claude\skills | Select-Object LinkType,Target`. Recreate it if needed: `cmd /c mklink /J .claude\skills .agents\skills`.
- **HyperFrames CLI:** `node $env:USERPROFILE\.claude\skills\hyperframes\scripts\plugin-cli.mjs --version`

## 3. PostgreSQL

The database runs in the shared `local-postgres` Docker container (image `pgvector/pgvector:0.8.6-pg18`, port `127.0.0.1:5432`).

**One-time bootstrap (already done on this machine, 2026-12-08):**

- the `cogandcode` database;
- the `cogandcode_app` role (LOGIN, not a superuser, owns the database);
- the extensions `pg_trgm`, `pgcrypto` and `citext`;
- PUBLIC privileges revoked.

To repeat it on a new machine:

```powershell
$pw = python -c "import secrets; print(secrets.token_urlsafe(24))"
docker exec local-postgres psql -U postgres -c "CREATE ROLE cogandcode_app LOGIN PASSWORD '$pw' NOSUPERUSER NOCREATEDB NOCREATEROLE;"
docker exec local-postgres psql -U postgres -c "CREATE DATABASE cogandcode OWNER cogandcode_app;"
docker exec local-postgres psql -U postgres -d cogandcode -c "CREATE EXTENSION IF NOT EXISTS pg_trgm; CREATE EXTENSION IF NOT EXISTS pgcrypto; CREATE EXTENSION IF NOT EXISTS citext; REVOKE ALL ON DATABASE cogandcode FROM PUBLIC; ALTER SCHEMA public OWNER TO cogandcode_app;"
Copy-Item .env.example .env
(Get-Content .env) -replace "CHANGE_ME", $pw | Set-Content -Encoding ascii .env
.venv\Scripts\python.exe scripts\cog.py db migrate
```

`.env` starts from [`.env.example`](../.env.example), which lists every setting `cog.py` reads (the connection string, plus the optional container name, backup folder and token path) with placeholders only. The app never uses the `postgres` superuser. `cog db backup` and `restore-test` reach the database through `docker exec` as the app role.

**Backups:**

- Run `cog db backup` before risky changes. `cog db migrate` takes one automatically.
- Run `cog db restore-test` weekly.
- Dumps go to `%USERPROFILE%\Backups\cogandcode\`.

**If the container is down:** start Docker Desktop, then run `docker start local-postgres`, then `cog db status`.

## 4. Secrets

| Secret | Where it lives | Never |
| --- | --- | --- |
| Database URL (and optional `cog` settings) | `.env` in the repo root (gitignored), made from `.env.example` | committed, pasted in chat |
| YouTube OAuth client and token | `%USERPROFILE%\.config\cog-and-code\client_secret.json`, `token.json` | in the repo |
| ElevenLabs key | `%USERPROFILE%\.config\cog-and-code\elevenlabs_api_key`, or `$env:ELEVENLABS_API_KEY` | in the repo |
| Antigravity sign-in | managed by agy (`%USERPROFILE%\.gemini\`) | |

`.gitignore` blocks `.env` and `.env.*` (except the placeholder-only `.env.example`), `client_secret*.json`, `token.json`, `*.key` and `credentials/`.

**Environment variables:** [`.env.example`](../.env.example) documents all of them. `cog.py` reads `DATABASE_URL`, `COG_PG_CONTAINER`, `COG_BACKUP_DIR` and `YT_TOKEN_PATH` from `.env`. `ELEVENLABS_API_KEY`, `ELEVENLABS_KEY_PATH`, `YT_CLIENT_SECRETS`, `YT_TOKEN_PATH` and `AGY_MODEL` are read only from the real environment, and are optional because each tool falls back to its file in `%USERPROFILE%\.config\cog-and-code\` or its config.

**To rotate the database password:** run `ALTER ROLE cogandcode_app PASSWORD '…'` through `docker exec … -U postgres`, then update `.env`.

## YouTube API

1. `[you]` In Google Cloud Console, create the project `cog-and-code-cli`, and enable **YouTube Data API v3** and **YouTube Analytics API**.
2. `[you]` Set up the OAuth consent screen:
   - user type External, publishing status Testing;
   - add the managing account under Test users;
   - scopes: `youtube`, `youtube.force-ssl`, `yt-analytics.readonly`.
3. `[you]` Create an OAuth client ID of type **Desktop app**. Save the JSON as `%USERPROFILE%\.config\cog-and-code\client_secret.json`.
4. Run `.venv\Scripts\python.exe scripts\yt_cli.py auth login`. At the account picker, choose the **Cog & Code** Brand Account.
5. Check it with `.venv\Scripts\python.exe scripts\yt_cli.py auth status --verify`.

**Token expiry:** in Testing mode the refresh token expires every 7 days, so run `auth login --force` when it does. `cog preflight` warns once the token is 6 days old. To stop the weekly re-login, publish the OAuth app to "In production" (an unverified personal app is fine for your own channel).

## ElevenLabs

1. `[you]` Use a paid plan (Starter or Creator), because the free tier has no commercial rights.
2. `[you]` Create the API key `cog-and-code-cli` with these scopes: Text to Speech, Voices (read and write, for Voice Design), Models (read), User (read), History (read), Pronunciation Dictionaries. Leave Sound Effects, Music and Agents **off**.
3. Run `.venv\Scripts\python.exe scripts\elevenlabs_cli.py auth set-key`, then `account status`.

**Credit budget:** a 60 s script costs about 900 credits, and a 45 s script about 650. Voice Design previews cost credits too.

**The narrator voice:**

1. Claude runs `voices design` once you approve (a paid gate).
2. You pick from the previews.
3. `voices save-design` keeps it, and `cog voice add --role narrator` registers it.

## Antigravity CLI

Antigravity is optional. It is the runner for text stages 1–4, publishing and retros.

1. `[you]` Run `agy update`, then `agy --version`. The target is 1.5.x or newer; 1.0.7 lacks headless JSON output.
2. `[you]` Run `agy` once in the repo folder. Confirm the signed-in account is the one you want, then exit.
3. `[you]` Run `agy models` and pick a slug, for example a Gemini Pro-class model. Set it as `default_model` in `.agents\antigravity\config.json`, or as `$env:AGY_MODEL`.
4. Run `.venv\Scripts\python.exe scripts\agy_run.py install-permissions`. It is idempotent, and it was already run on this machine.
5. Run `.venv\Scripts\python.exe scripts\agy_run.py smoke`. It should print `"ok": true`.

**Global skills config:** `%USERPROFILE%\.gemini\config\skills.json` was re-saved without a BOM on 2026-12-08, and the backup is `skills.json.bom-backup`.

## Claude Code

- Project instructions: `CLAUDE.md` → `AGENTS.md`.
- Skills: `.agents\skills\`, reached through the `.claude\skills` junction.
- Recommended models:
  - the strongest available model for the Conductor, the Animator and the QA Reviewer;
  - a faster model is fine for read-only research subagents.
- Blocked in this project: the `media-use` and `style-sampling` skills (see `AGENTS.md`).

## YouTube Studio checklist

`[you]` These are settings the API can't make.

- [ ] Feature eligibility: Intermediate (phone) and Advanced verification are complete.
- [ ] Country of residence: India.
- [ ] Channel keywords set:
  - hidden mechanics
  - how things work
  - engineering explained
  - clever systems
  - algorithms visualized
  - applied physics
  - ux tricks
  - programmatic animation
- [ ] Audience: "No, not made for kids".
- [ ] Upload defaults:
  - Category: Science & Technology.
  - Video language, and title and description language: English (United States).
  - Comments: On, Basic moderation.
- [ ] Earn: "Get notified" on. AdSense is linked only inside Studio once eligible.
- [ ] Optional for each Short: pick the thumbnail frame in the Studio mobile app.

## Verification

```powershell
.venv\Scripts\python.exe scripts\conductor.py preflight
.venv\Scripts\python.exe scripts\cog.py db status
.venv\Scripts\python.exe scripts\cog.py db restore-test
.venv\Scripts\python.exe scripts\yt_cli.py auth status --verify
.venv\Scripts\python.exe scripts\elevenlabs_cli.py account status
.venv\Scripts\python.exe scripts\agy_run.py smoke
node $env:USERPROFILE\.claude\skills\hyperframes\scripts\plugin-cli.mjs check render\families\blueprint-cutaway\style-test
.venv\Scripts\python.exe tests\run_all.py
```

`conductor.py preflight` runs every machine check from `cog preflight` (Docker, PostgreSQL, the schema, FFmpeg, Node, agy, the YouTube token), plus the project checks: the blocked skills are absent, the HyperFrames CLI and vendored kit are present, and the ElevenLabs key is present (its value is never shown). `tests\run_all.py` takes about 4 minutes.

For a full dry run, give Claude the prompt: *"Make a Short about <topic>. Stop before audio."* (see [PROMPT_BOOK.md](PROMPT_BOOK.md)).

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `cog`: connection refused | Docker or the container is down. Run `docker start local-postgres`. |
| `cog`: password authentication failed | `.env` is out of sync with the role. Rotate the password (see [Secrets](#4-secrets)). |
| `cog stage finish` exits 2 | The contract failed. Read the error list, fix the files or rows, and finish again. |
| `agy_run` exits 2 with files missing | A soft-denied permission. Re-run `install-permissions`, or let Claude take the stage over. |
| `agy`: model error | The slug is wrong. Re-run `agy models` and update `default_model`. |
| `yt_cli`: `invalid_grant` | The token expired. Run `auth login --force`. |
| Render fails `check` | Fix every error that `hyperframes check --json` lists. Each one has a `Fix:` line. |
| QA loudness miss | Re-run `.venv\Scripts\python.exe -m audio_kit.build render <id>` (it re-masters to −14 LUFS), then `scripts\qa\finalize.py --episode <id>`. Never normalise in the encode. |
| A frame differs between renders | Something isn't seeded or was tweened from an unknown value. End every composition with `CC.register(id, tl)`, use `CC.rand`, and run `tests\test_seek_determinism.py`. |
| Text in a scene loads the wrong font | Fonts resolve only through `kit/brand/tokens.css`. Re-copy the kit with `scenes.py sync <id>`. |
| Quota error | Uploads are 100/day; the general pool is 10k units and resets at midnight Pacific. |
