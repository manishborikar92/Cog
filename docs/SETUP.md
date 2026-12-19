# Setup guide (Windows, PowerShell)

This guide covers everything a fresh machine, or a new collaborator, needs to run the Cog & Code Shorts system. Run the commands from the repo root in PowerShell 7. `[you]` marks a step only you can do: a sign-in, a payment, or a Studio setting.

**Contents:**

1. [Prerequisites](#1-prerequisites)
2. [Repository](#2-repository)
3. [Episode Storage (JSON Catalog)](#3-episode-storage-json-catalog)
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
| FFmpeg | 7.x with libx264 | `ffmpeg -hide_banner -encoders \| Select-String libx264` |
| Chrome or Chromium | for HyperFrames rendering | |
| MiKTeX `[you]` | before the first maths episode only | `winget install MiKTeX.MiKTeX`, then allow on-the-fly package installs |

## 2. Repository

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
cmd /c mklink /J .claude\skills .agents\skills
```

*(Note: `npm ci` is only needed if changing vendored GSAP/Three.js/font versions in `package.json`; `render/vendor/` and `render/brand/fonts/` are already vendored and tracked.)*

- **Render kit:** GSAP, Three.js and the OFL fonts are vendored and tracked in `render/vendor/` and `render/brand/fonts/`, so a clone renders without `npm`. Run `npm install; npm run vendor` at the repo root only to change their versions (pinned in `package.json`).
- **Kit copies:** every HyperFrames project gets its own copy of `render/brand/` and `render/vendor/` in `scenes/kit/` via `.venv\Scripts\cog-scene.exe scaffold <episode>`.

- **Skills junction:** `.claude\skills` must be a junction to `.agents\skills`, so Claude Code and Antigravity share one copy. Check it with `Get-Item .claude\skills | Select-Object LinkType,Target`. Recreate it if needed: `cmd /c mklink /J .claude\skills .agents\skills`.
- **HyperFrames CLI:** `node $env:USERPROFILE\.claude\skills\hyperframes\scripts\plugin-cli.mjs --version`

## 3. Episode Storage (JSON Catalog)

Cog & Code requires **no database server or Docker**. Channel state is stored in Git-tracked UTF-8 JSON managed atomically (temp file + `fsync` + `os.replace` + lockfile) by `cog` via `src/cogandcode/core/store.py`:

- **`episodes/catalog.json`** — slim channel-wide index (seeded with verified archive entries for `ep001`–`ep003`) used for pillar balance and duplicate-topic detection. Rebuild anytime from per-episode manifests with `.venv\Scripts\cog.exe index rebuild`.
- **`episodes/<id>/episode.json`**, `research/claims.json`, `research/topics.json`, `assets.json`, `audio/voice/generations.json`, `qa/history.json`, `metrics.json` — per-episode state next to the creative files.
- **`config/narrator.json`** and **`config/learnings.json`** — single active English narrator settings and durable learnings.

If a shared `local-postgres` Docker container exists on this machine for other projects, leave it untouched — Cog & Code does not connect to or depend on it.

Copy the environment template before configuring API keys:

```powershell
Copy-Item .env.local.example .env.local
.venv\Scripts\cog.exe index check
```

`.env.local` lists every secret and override read across the pipeline (`ELEVENLABS_API_KEY`, `YT_CLIENT_SECRETS_JSON`, `YT_TOKEN_JSON`, optional `AGY_MODEL` and `HYPERFRAMES_CLI`) with placeholders only. Nothing project-related is stored in or read from `%USERPROFILE%\.config\cog-and-code\`.

## 4. Secrets

| Secret | Where it lives | Never |
| --- | --- | --- |
| Project config & secrets | `.env.local` in the repo root (gitignored), from `.env.local.example` | committed, pasted in chat |
| YouTube OAuth client & token | `YT_CLIENT_SECRETS_JSON` & `YT_TOKEN_JSON` in `.env.local` (single-line JSON) | in `%USERPROFILE%\.config\cog-and-code\` or committed |
| ElevenLabs API key | `ELEVENLABS_API_KEY` in `.env.local` (set via `cog-voice auth set-key`) | in `%USERPROFILE%\.config\cog-and-code\` or committed |
| Antigravity sign-in | managed by `agy` itself (`%USERPROFILE%\.gemini\`) | |

`.gitignore` blocks `.env` and `.env.*` (except the placeholder-only `.env.local.example`), `client_secret*.json`, `token.json`, `*.key`, and `credentials/`.

**Environment variables:** [`.env.local.example`](../.env.local.example) documents all of them. `cogandcode.core.env` loads `.env.local` for all CLIs (and real environment variables win). Zero profile-directory secret fallbacks exist in code.

## YouTube API

1. `[you]` In Google Cloud Console, create the project `cog-and-code-cli`, and enable **YouTube Data API v3** and **YouTube Analytics API**.
2. `[you]` Set up the OAuth consent screen:
   - user type External, publishing status Testing;
   - add the managing account under Test users;
   - scopes: `youtube`, `youtube.force-ssl`, `yt-analytics.readonly`.
3. `[you]` Create an OAuth client ID of type **Desktop app**. Paste its single-line JSON into `.env.local` as `YT_CLIENT_SECRETS_JSON={...}`.
4. Run `.venv\Scripts\cog-yt.exe auth login` (saves `YT_TOKEN_JSON` into `.env.local`). At the account picker, choose the **Cog & Code** Brand Account.
5. Check it with `.venv\Scripts\cog-yt.exe auth status --verify`.

**Token expiry:** in Testing mode the refresh token expires every 7 days, so run `auth login --force` when it does. To stop the weekly re-login, publish the OAuth app to "In production" (an unverified personal app is fine for your own channel).

## ElevenLabs

1. `[you]` Use a paid plan (Starter or Creator), because the free tier has no commercial rights.
2. `[you]` Create the API key `cog-and-code-cli` with these scopes: Text to Speech, Voices (read and write), Voice Generation (only needed for Voice Design), Models (read), User (read), History (read), Pronunciation Dictionaries. Leave Sound Effects, Music and Agents **off**.
3. Run `.venv\Scripts\cog-voice.exe auth set-key`, then `account status`.

**Credit budget:** a 60 s script costs about 900 credits, and a 45 s script about 650. Voice Design previews cost credits too.

**The narrator voice:** one voice you choose, registered with `cog voice add --role narrator --name <name> --voice-id <id> --model eleven_v4` (only one narrator is active). Either:

- a Voice Library voice: add it to your ElevenLabs voices, then register its id (today: "Archel – Calm, Clear Narrator", `iLODXmmvhNvcXUUOnMgO`); or
- a designed voice: Claude runs `voices design` once you approve (a paid gate), you pick from the previews, and `voices save-design` keeps it.

**Changing ElevenLabs accounts:** voices and pronunciation dictionaries belong to one account; everything already rendered is unaffected.

1. `[you]` Create the key on the new account (step 2) and run `.venv\Scripts\cog-voice.exe auth set-key`.
2. `[you]` Add the narrator to the new account: a library voice from the Voice Library; a designed voice has to be designed again (or another voice chosen).
3. If the voice id changed, register it with `cog voice add --role narrator`; recreate any pronunciation dictionary with `cog-voice dict create`.
4. Run `.venv\Scripts\cog-conductor.exe preflight --stages 3`: the check "narrator voice on this ElevenLabs account" must pass before a voice run.

## Antigravity CLI

Antigravity runs `research/`, parallel `thumbnail/`, `publish/metadata.json` draft, default native `video-reviewer`, and `+7d` `retro.md` in one strict pass without automatic retries.

1. `[you]` Run `agy update`, then `agy --version`. The target is 1.5.x or newer; 1.0.7 lacks headless JSON output.
2. `[you]` Run `agy` once in the repo folder. Confirm the signed-in account is the one you want, then exit.
3. `[you]` Run `agy models` and pick a slug, for example a Gemini Pro-class model. Set it as `default_model` in `.agents\antigravity\config.json`, or as `$env:AGY_MODEL`.
4. Run `.venv\Scripts\cog-agy.exe install-permissions`. It is idempotent, and it was already run on this machine.
5. Run `.venv\Scripts\cog-agy.exe smoke`. It should print `"ok": true`.

**Global skills config:** `%USERPROFILE%\.gemini\config\skills.json` was re-saved without a BOM on 2026-12-08, and the backup is `skills.json.bom-backup`.

## Claude Code

- Project instructions: `CLAUDE.md` → `AGENTS.md`.
- Skills: `.agents\skills\`, reached through the `.claude\skills` junction.
- Recommended models:
  - the strongest available model for the producer session and the two review agents (set in `.claude/agents/`);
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
.venv\Scripts\cog-conductor.exe preflight
.venv\Scripts\cog.exe index check
.venv\Scripts\cog-yt.exe auth status --verify
.venv\Scripts\cog-voice.exe account status
.venv\Scripts\cog-agy.exe smoke
.venv\Scripts\pytest.exe
```

`cog-conductor preflight` runs every machine check from `cog preflight` (catalog JSON, config files, FFmpeg, Node, agy, the YouTube token, skills junction), plus the project checks: `cog index check`, blocked skills absent, HyperFrames CLI and vendored kit present, and the ElevenLabs key/narrator check (no secret value is ever shown). Use `.venv\Scripts\pytest.exe -m "not slow"` for fast checks, or omit `-m` for the full suite.

For a full dry run, give the Producer the prompt: *"Make a Short about <topic>. Stop before audio."*

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `cog`: catalog drift or invalid JSON | Run `.venv\Scripts\cog.exe index rebuild` (rebuilds `episodes/catalog.json` while preserving archived `ep001`–`ep003`). |
| `cog`: timed out waiting for `.lock` | Check no other `cog` process is running; stale locks (> 60 s) auto-recover. |
| `cog stage finish` exits 2 | The contract failed. Fix the reported defect only after reviewing cause with owner (one-pass halt rule). |
| `agy_run` exits 2 with files missing | Antigravity failed or hit a soft-denied permission cleanly in one pass. Check permissions or proceed in Claude with owner go-ahead. |
| `agy`: model error | The slug is wrong. Re-run `agy models` and update `default_model`. |
| `cog-yt`: `invalid_grant` | The token expired. Run `auth login --force`. |
| Render fails `check` | Fix every error that `hyperframes check --json` lists. Each one has a `Fix:` line. |
| QA loudness miss | Re-run `.venv\Scripts\python.exe -m cogandcode.audio.build render <id>` (it re-masters to −14 LUFS), then `.venv\Scripts\cog-finalize.exe --episode <id>`. Never normalise in the encode. |
| A frame differs between renders | Something isn't seeded or was tweened from an unknown value. Register every composition's timeline paused, use a seeded generator, and re-run the render. |
| Text in a scene loads the wrong font | Fonts resolve only through `render/brand/tokens.css` and `render/brand/fonts/`. |
| Quota error | Uploads are 100/day; the general pool is 10k units and resets at midnight Pacific. |
