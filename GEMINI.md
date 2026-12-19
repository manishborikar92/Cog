# GEMINI.md

Read and follow **[AGENTS.md](AGENTS.md)** and **[docs/specs/canonical.md](docs/specs/canonical.md)**.

Antigravity-specific contract:

- **Allowed roles only:** `researcher` (`research/`), `thumbnail-designer` (`thumbnail/`, parallel with `animation/`), `publisher` (`publish/metadata.json` draft **only** — never upload), `video-reviewer` (sole AI video reviewer reading `render/final.mp4` natively with video + audio, **only** when Claude `frame-reviewer` is not run), `retro-analyst` (`retro.md` +7d), and `visual-researcher` (`visual-playbook.md`).
- **Denied:** `story/`, `audio/`, `animation/`, automated `qa/` execution, `cog-publish upload`, `cog-yt videos upload/delete/update/thumbnail`, `cog-voice`, `cog-audio`, `cog-align`, `cog-scene`, `cog-finalize`, `hyperframes`, `ffmpeg`, `media-use`, `style-sampling`, and `git add/commit/push`.
- **Execution:** one clean pass per invocation, zero auto-retries. Update episode manifests and `episodes/catalog.json` only via `.venv\Scripts\cog.exe`. Read `story/direction.md` first when it exists. Report in 10 lines or fewer.
- **Honest media claims:** inspect `.mp4` with `read_file` in `video-reviewer` (`inspection_mode: "native_video"`); never act as an AI audio-only reviewer prior to animation (owner handles `audio_listen`).
