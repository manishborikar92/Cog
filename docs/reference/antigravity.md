# Antigravity CLI (`agy`): support stage & skill runner

Antigravity runs only non-coding research, thumbnail, metadata, and retrospective support steps (canonical rules live in [AGENTS.md](../../AGENTS.md) and `src/cogandcode/core/episodes.py`):

- **`cog-agy run <ep> 1`**: Stage 1 research discovery (`researcher`);
- **`cog-agy run <ep> 7`**: Stage 7 `+7 d` consolidated retro (`retro-analyst`);
- **`cog-agy turn <ep> <skill>`**: single-turn helper for `researcher` (dossier after `topic_pick`), `thumbnail-designer` (`04_thumbnail/` parallel with Stage 4), `publisher` (`06_publish/` metadata prep during Stage 5), or `visual-researcher`.

Stages 2–6 (script, audio, HyperFrames animation, QA, upload) always belong to Claude. Code enforces this across `cog-agy`, `cog stage start --runner antigravity`, and `.agents/antigravity/permissions.template.json`.

## Usage

```powershell
.venv\Scripts\cog-agy.exe run <episode> <stage> [--model SLUG] [--direction "..."] [--timeout 30m] [--no-finish] [--dry-run]
.venv\Scripts\cog-agy.exe turn <episode> <skill> [--message "..."] [--conversation ID] [--model SLUG]
.venv\Scripts\cog-agy.exe smoke [--model SLUG]
.venv\Scripts\cog-agy.exe install-permissions [--dry-run]
```

**Strict one-pass discipline:** `cog-agy` executes **once**—never silently retrying failed runs or re-validating in loops. If Antigravity returns an error or `cog stage finish` fails, `cog-agy` reports the failure immediately (exit code `2`) and halts for Producer/Owner review.

**Model:** resolved from `--model`, `AGY_MODEL`, or `.agents/antigravity/config.json` (`default_model`).

## Permissions

`.agents/antigravity/permissions.template.json` expands `{{REPO_ROOT}}` when installing into `%USERPROFILE%\.gemini\config\projects\<uuid>.json`.

| Allowed | Denied |
| --- | --- |
| `cog`, `cog-yt`, `cog-thumb`, `cog-publish --dry-run`, `cog-script`, read-only repo inspection | `ffmpeg`, `npx hyperframes`, `cog-audio`, `cog-align`, `cog-voice`, `cog-scene`, `cog-qa`, `cog-spec`, `cog-finalize`, `git add/commit/push` |

Global blocked skills (`media-use`, `style-sampling`) remain forbidden via `GEMINI.md` -> `AGENTS.md`.
