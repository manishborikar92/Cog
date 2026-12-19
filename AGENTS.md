# AGENTS.md — Cog & Code Shorts System

Single source of truth for **Cog & Code (`@cogandcode`)**: original, **English-only (`en-US`)** YouTube Shorts about the hidden mechanics and clever systems inside everyday science, engineering, and technology.

All numeric constants, safe zones, schemas, rubric weights, and quality bars live **once** in [docs/specs/canonical.md](docs/specs/canonical.md). Do not duplicate them in skills or other docs.

## Hard Rules

1. **Zero AI-generated media.** No AI-made image, video, music, SFX, or VFX. Only code-drawn visuals (HTML/CSS/SVG/Canvas/GSAP, optional Three.js) and licensed human-made CC0/royalty-free assets recorded with `cog asset add`. ElevenLabs is voice only (`cog-voice`). Zero remote media URLs in scenes.
2. **Blocked skills.** Never invoke `media-use`, `style-sampling`, or ElevenLabs `sound-effects`/`music`/`text-to-speech` skills.
3. **English-only, one narrator, never seen.** Exactly one English narrator voice (`voices_one_active_narrator`). No spoken character dialogue or character-specific voice synthesis. No frog, monocle, mascot, or logo in any frame. Non-speaking story characters may appear visually via `render/brand/characters.js`.
4. **State writes only through `cog`.** Never hand-edit `episodes/catalog.json` or episode manifests (`episode.json`, `research/claims.json`, `assets.json`); use `cog` (`cog index rebuild` regenerates the catalog).
5. **Strict one-pass discipline.** Voice synthesis (`cog-voice generate`), script cold read (`viewer`), video review (Antigravity `video-reviewer` **OR** Claude `frame-reviewer`, **never both**), delivery render, and YouTube upload run **once**. Never auto-retry or add AI audio review; the narration is measured instead (`cogandcode.audio.delivery`) and a second paid voice take needs the owner's approval. On a critical failure, halt immediately, report root cause + fix plan, and wait for owner approval.
6. **Verified facts.** Every factual claim maps to a recorded claim in `research/claims.json` (`cog claim add`) with `>= 2` independent sources (`>= 3` claims per episode). Hedge where credible sources disagree. Never invent a source.
7. **Secrets & git.** `.env.local` holds all project secrets and configuration (nothing in `%USERPROFILE%\.config\cog-and-code\`) and stays out of git and chat. Never run `git add`, `git commit`, or `git push` unless asked in the current turn.
8. **Downloads & preserved renders.** Ask the owner by name/source/size before downloading any new library, kit, or model. Never overwrite an approved render or modify historical archive episodes (`episodes/2026-12-09-ep001-*`, `ep002-*`, `ep003-*`).

## Roles & Functional Workflow

| Folder | Role | Owner | Gate Before Entry |
| --- | --- | --- | --- |
| `research/` | Topics, scoring, multi-source dossier, `claims.json` | Antigravity (`researcher`) | — |
| `story/` | `story.md`, `script.md`, `direction.md`, `storyboard.json`, `viewer_read.json` | Producer (Claude) + `viewer` | `topic_pick` (Owner) |
| `audio/` | Single `eleven_v4` TTS run, `base.en` verify, SFX/BGM/mix | Producer (Claude) | `script_lock` (Owner, SHA-256) |
| `animation/` | Bespoke HyperFrames + 2.5D character kit + 1 render + `cog-finalize` | Producer (Claude) | `audio_listen` (Owner; skipped if `wordless`) |
| `thumbnail/` | Parallel 1-design coded 9:16 HTML/SVG thumbnail | Antigravity (`thumbnail-designer`) | `audio_listen` (parallel with `animation/`) |
| `qa/` | Automated `cog-qa` + **1** AI video review (`video_review.json`) | Producer (Claude) + **1** reviewer (`antigravity` OR `claude`) | — |
| `publish/` | `metadata.json` draft + `cog-publish dry-run` packet + private scheduled upload | Antigravity (`publisher` draft) + Producer (upload) | `final_approval` (Owner — always waits) |
| `retro.md` | `+7d` retention/metrics retro & durable learnings | Antigravity (`retro-analyst`) | — |

## Exact CLI Entry Points (Verify via `--help` if unsure)

- State & validation: `.venv\Scripts\cog.exe` (`index`, `episode`, `stage`, `gate`, `topic`, `claim`, `voice`, `visual`, `asset`, `qa`, `video`, `metrics`, `learning`, `validate`)
- Bootstrap & preflight: `.venv\Scripts\cog-conductor.exe` (`template`, `plan`, `preflight`, `start`)
- Antigravity bridge: `.venv\Scripts\cog-agy.exe` (`run <id> <1|7>`, `turn --skill <name> --message "<msg>" [--episode <id>]`, `smoke`, `install-permissions`)
- Script / Voice / Align / Audio: `cog-script`, `cog-voice` (`preflight --cog-script`, `generate --with-timestamps`), `cog-align <id>`, `cog-audio` (`scaffold`, `render`)
- Picture / Thumbnail / QA / Publish: `cog-scene` (`scaffold`, `timeline`), `cog-thumb` (`init`, `build`, `check`), `cog-finalize`, `cog-qa --episode <id>`, `cog-publish` (`plan`, `dry-run`, `upload --yes`, `verify`), `cog-yt`

## Map

- Canonical numeric specs & schemas: [docs/specs/canonical.md](docs/specs/canonical.md)
- Templates: [docs/templates/](docs/templates/)
- Channel strategy & rubric: [channel.md](docs/strategy/channel.md) · [decision-rules.md](docs/strategy/decision-rules.md)
- Creative & craft: [creative-bible.md](docs/creative/creative-bible.md) · [camera-and-continuity.md](docs/creative/camera-and-continuity.md) · [visual-playbook.md](docs/creative/visual-playbook.md) · [thumbnail-playbook.md](docs/creative/thumbnail-playbook.md)
- Setup & CLI references: [SETUP.md](docs/SETUP.md) · [docs/reference/](docs/reference/)
- Skills: `.agents/skills/<name>/SKILL.md` (`.claude/skills` is a junction to `.agents/skills`)
