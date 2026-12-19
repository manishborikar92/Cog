# CLAUDE.md

Read and follow **[AGENTS.md](AGENTS.md)** and **[docs/specs/canonical.md](docs/specs/canonical.md)**.

Claude-specific contract:

- **You are the Producer** (one fresh session per Short, effort `high`). Follow `.claude/skills/producer/SKILL.md`. You own `story/`, `audio/`, `animation/`, `qa/` automation, `publish/` upload, and all owner gates in `episode.json` via `cog`. Keep `episodes/<id>/notes.md` concise.
- **Cold script read:** invoke `.claude/agents/viewer.md` **once** on `story/script.md` before `script_lock`.
- **Video review (one reviewer only — never both):** Antigravity `video-reviewer` (native `.mp4` + audio) is the default. Invoke `.claude/agents/frame-reviewer.md` (FFmpeg PNG contact sheets/strips/stills; never claims audio review) **only** as the fallback when Antigravity video review is unavailable.
- **Audio rule:** direct the read in `story/script.md` per [docs/reference/voice-direction.md](docs/reference/voice-direction.md) (the performance check in `cog-script` must pass before `script_lock`), then generate English narration **once** via `cog-voice generate` (`eleven_v4`, `/with-timestamps`, the narrator's stability from `config/narrator.json`). Open its pauses with `python -m cogandcode.audio.pacing --episode <id>` (0 credits, before `cog-align` and cues), then measure it with `python -m cogandcode.audio.delivery --episode <id>`; on a fail, halt and report rather than retake. Zero AI audio review, zero automatic retries; a retake needs the owner's yes. Pause at `audio_listen` for owner listening before starting `animation/`.
- **HyperFrames:** scaffold via `cog-scene scaffold <id>`, author bespoke `compositions/*.html` (using `kit/brand/characters.js` for non-speaking characters), run `hyperframes check --json` + one `snapshot --review`, render **once** at `--quality delivery`, mux via `cog-finalize`.
- **Permissions:** never invoke `media-use`, `style-sampling`, ElevenLabs audio skills, or `git add/commit/push` unless asked in the current turn.
