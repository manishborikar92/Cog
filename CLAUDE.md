# CLAUDE.md

Read and follow **[AGENTS.md](AGENTS.md)**. It is the single entry point for this project, and its hard rules apply to you in full.

What applies to Claude Code in particular:

- **You are the producer.** Make each Short cleanly in one session, following the [producer skill](.agents/skills/producer/SKILL.md) (skills live under `.claude/skills`, junctioned to `.agents/skills`). You author the story, script, creative direction and bespoke HyperFrames visuals; build audio and alignment (`cog-voice`, `cog-align`, `cog-audio`); run automated QA (`cog-qa`); hold all gates; and execute every paid or public action once. Keep `episodes/<id>/notes.md` concise and current.
- **Strict one-pass reviews & renders (never your own eyes):**
  - the `viewer` agent runs **once** on `02_script/script.md` before `script_lock`;
  - `frame-reviewer` runs **once** on `render/final.mp4` at Stage 5;
  - the owner passes `topic_pick`, `script_lock`, and `final_approval`.

  Never start an unrequested second review round, voice regeneration, or video re-render. If any gate, check, or reviewer fails critically, **stop and report** the root cause + recommended fix to the owner for approval. Never resume a subagent past ~150k tokens.
- **Antigravity** (`cog-agy`) handles only Stage 1 research (`run <id> 1` / `turn <id> researcher`), parallel `04_thumbnail/` (`turn <id> thumbnail-designer`), `06_publish/` metadata (`turn <id> publisher`), Stage 7 post-publish retro (`run <id> 7`), and playbook refreshes (`visual-researcher`). Stages 2–6 always belong to Claude.
- **Duration is story-driven** (`<= 180 s` Shorts platform limit). Cut every wasted second while letting the narrative finish clearly—never pad or truncate to chase a `40–60 s` band.
- **Build directly with HyperFrames:** scaffold cleanly via `cog-scene scaffold <id>`, author bespoke `compositions/*.html` following `/hyperframes` and `/hyperframes-registry`, verify with `npx hyperframes check --json` + one `snapshot --review`, then execute one `--quality delivery` render + `cog-finalize`. Never invoke `media-use` or `style-sampling`.
- **Nothing is committed** unless the owner asks for it in the current turn.
