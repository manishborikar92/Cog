# Antigravity CLI (`agy`): Support Role Runner

Antigravity handles only bounded, non-producer roles (canonical rules in [AGENTS.md](../../AGENTS.md) and `src/cogandcode/core/episodes.py`):

- **`cog-agy run <ep> 1`**: `research/` topic discovery (`researcher`);
- **`cog-agy run <ep> 7`**: `+7d` post-publish `retro.md` (`retro-analyst`);
- **`cog-agy turn --skill <skill> --message "<msg>" [--episode <ep>]`**: single-turn helper for `researcher`, `thumbnail-designer`, `publisher` (`publish/metadata.json` draft only), `video-reviewer` (default sole native `.mp4` + audio reviewer), or `visual-researcher`.

`story/`, `audio/`, `animation/`, automated `qa/`, and `publish` upload always belong to Claude Code.

## Usage

```powershell
.venv\Scripts\cog-agy.exe run <episode> <1|7> [--model SLUG] [--direction "..."] [--timeout 30m] [--no-finish] [--dry-run]
.venv\Scripts\cog-agy.exe turn --skill <name> --message "<msg>" [--episode <ep>] [--conversation ID] [--model SLUG]
.venv\Scripts\cog-agy.exe smoke [--model SLUG]
.venv\Scripts\cog-agy.exe install-permissions [--dry-run]
```

**Strict one-pass:** exits `2` on failure or contract miss without retrying.

## Scoped Permissions (`.agents/antigravity/permissions.template.json`)

Installed into `%USERPROFILE%\.gemini\config\projects\<uuid>.json` via `cog-agy install-permissions`.

| Allowed | Explicitly Denied |
| --- | --- |
| `cog`, `cog-yt analytics/videos list/videos get/auth status`, `cog-publish dry-run/plan/verify`, `cog-script`, `cog-thumb`, `git status`, `git diff`, `read_file` | `cog-publish upload`, `cog-yt videos upload/delete/update/thumbnail`, `ffmpeg`, `npx hyperframes`, `cog-audio`, `cog-align`, `cog-voice`, `cog-scene`, `cog-qa`, `cog-spec`, `cog-finalize`, `git add/commit/push` |
