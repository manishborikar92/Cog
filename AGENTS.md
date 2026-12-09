# AGENTS.md: Cog & Code Shorts system

Start here, whichever agent you are: Claude Code, Antigravity, or any other. This file is the entry point. Everything else is reachable from it.

**Cog & Code (`@cogandcode`)** makes original, story-driven YouTube Shorts about hidden mechanics and clever systems. All visuals, VFX, SFX and music are made in code. ElevenLabs is used for the narrator's voice only. A one-line prompt from the owner becomes a researched, scripted, animated, QA-checked Short, which is scheduled once the owner approves it.

## Hard rules (never break these)

1. **Zero-AI media.**
   - ElevenLabs is used for spoken voice only, through `cog-voice` (`src/cogandcode/cli/elevenlabs.py`).
   - No AI or stock images, video, music, SFX or VFX.
   - No remote media URLs in scene code.
   - See [docs/standards/asset-policy.md](docs/standards/asset-policy.md).
2. **Blocked skills.** Never invoke `media-use` or `style-sampling`, even though they are installed globally. Also never invoke the ElevenLabs `sound-effects`, `music` or `text-to-speech` skills. `cog-voice` (`cogandcode.cli.elevenlabs`) is the only voice path.
3. **Cog is heard, never seen.** No frog, monocle, mascot or logo in any video frame. See [brand core](docs/creative/brand-core.md).
4. **Database writes go only through `cog` (`cogandcode.cli.cog`).** Never run raw SQL. Never use the `postgres` superuser.
5. **Gates.**
   - Paid actions (ElevenLabs generation, Voice Design) and public actions (any YouTube upload, schedule, update or delete) happen only after their gate passes in the database.
   - `script_lock` and `final_approval` pause for the owner, unless the prompt says **"no review needed"**.
6. **Routing.**
   - Audio (stage 5), animation and VFX (stage 6) and QA (stage 8) are **Claude Code only**.
   - Antigravity may run only stages 1–4, 7, 9 and 10 (retro).
   - If a prompt asks Antigravity to do audio, VFX, animation or QA, decline those stages in one line and have Claude do them.
7. **No git writes.** Never run `git add`, `git commit` or `git push` unless the owner explicitly asks for that operation in the current turn.
8. **Facts.** Every factual line in a script maps to a claim with at least one source in the database. The episode as a whole needs at least two independent sources. Never invent a source.
9. **Secrets.** `.env` and `%USERPROFILE%\.config\cog-and-code\` stay out of git and out of chat. Only the placeholder template `.env.example` is committed, and it never holds a real value.
10. **Stay in your stage folder.** Write files only in the current stage's folder of the episode.

## How a Short is made

The pipeline has eight stages and a retro. State lives in PostgreSQL (`cogandcode`), and creative files live in `episodes/<id>/`. The Conductor (Claude Code) runs the pipeline using the [conductor skill](.agents/skills/conductor/SKILL.md).

| # | Stage | Skill | Runner | Output (episode folder) |
| --- | --- | --- | --- | --- |
| 1 | Channel analysis | [analyst](.agents/skills/analyst/SKILL.md) | Claude or Antigravity | `01_analysis/channel_brief.md` |
| 2 | Pillar | [analyst](.agents/skills/analyst/SKILL.md) | Claude or Antigravity | `02_pillar/pillar_decision.md` |
| — | *gate `topic_pick`* | | pauses only if asked | |
| 3 | Research | [researcher](.agents/skills/researcher/SKILL.md) | Claude or Antigravity | `03_research/topic_candidates.md`, `research_dossier.md`, plus claims in the DB |
| 4 | Story and script | [writer](.agents/skills/writer/SKILL.md) | Claude or Antigravity | `04_script/story.md`, `script.md`, `storyboard.json` |
| — | *gate `script_lock`* | | pauses unless "no review needed" | the script hash is stored |
| 5 | Audio | [audio-producer](.agents/skills/audio-producer/SKILL.md) | **Claude only** | `05_audio/voice/`, `sfx/`, `bgm/`, `mix/mix.wav` |
| 6 | Animation and VFX | [animator](.agents/skills/animator/SKILL.md) | **Claude only** | `06_animation/style_brief.md`, `scenes/`, `render/draft.mp4` |
| 7 | Thumbnail | [thumbnail-designer](.agents/skills/thumbnail-designer/SKILL.md) + independent [thumbnail-critic](.agents/skills/thumbnail-critic/SKILL.md) | Claude or Antigravity (critic always a fresh context) | `07_thumbnail/brief.md`, `concepts.md`, 3+ `designs/`, `thumbnail.jpg`, `thumbnail_report.json`, `design_review.json` ([standard](docs/standards/thumbnail-standard.md)) |
| 8 | QA | [qa-reviewer](.agents/skills/qa-reviewer/SKILL.md) | **Claude only**, fresh context | `08_qa/checks.json`, `qa_report.md`, `render/final.mp4` |
| — | *gate `final_approval`* | | pauses unless "no review needed" | |
| 9 | Publish | [publisher](.agents/skills/publisher/SKILL.md) | Claude or Antigravity | `09_publish/metadata.json`, plus the upload and a `videos` row |
| 10 | Retro (48 h, 7 d) | [retro-analyst](.agents/skills/retro-analyst/SKILL.md) | Claude or Antigravity | `retro.md`, plus learnings in the DB |

Every stage uses the same commands:

1. `cog stage start <id> <n> --runner …`
2. Do the work.
3. `cog stage finish <id> <n>`, which validates the stage contract.

A stage counts as done only when its contract passes. To pick up any episode with no chat history, run `cog episode resume <id>`.

## Defaults (when the prompt doesn't say)

- Claude runs every stage. Antigravity is used only when the prompt asks, for example "use Antigravity for research".
- The topic is picked by the Researcher (`topic_pick` is auto). `script_lock` and `final_approval` pause for the owner.
- Duration is chosen by the story (40–60 s by default; up to 180 s with a retention plan).
- Publishing: **YouTube scheduled publishing.** The upload is private with `publishAt` set to the time the owner names, and YouTube itself makes it **public automatically** at that time. Nothing is uploaded public directly, and a time in the past is refused. A time without a zone means IST (UTC+05:30). With no time named, the Publisher proposes the next free daily slot and waits for approval. "Don't publish yet" plus a planned time means: hold at `final_approval`, then schedule. Only "no upload" or "don't upload/schedule" means no upload at all.
- Every Short gets a professionally designed thumbnail in its own stage, **stage 7** ([thumbnail standard](docs/standards/thumbnail-standard.md)): a brief, 3+ distinct code-drawn concepts (never a frame extracted from the video), automated checks and an independent design review that must pass before QA (8) and publishing (9).
- The control phrases are in [docs/PROMPT_BOOK.md](docs/PROMPT_BOOK.md).

## Map

| Need | Read |
| --- | --- |
| What the channel is, pillars, KPIs | [docs/strategy/channel.md](docs/strategy/channel.md) |
| How pillars and topics are chosen, anti-repetition, learning | [docs/strategy/decision-rules.md](docs/strategy/decision-rules.md) |
| Story arc, script format, script gates | [docs/creative/storytelling.md](docs/creative/storytelling.md) |
| Brand core (tokens, captions, safe zones, gear-iris, sonic identity) | [docs/creative/brand-core.md](docs/creative/brand-core.md) |
| Style families | [docs/creative/style-families.md](docs/creative/style-families.md) |
| Export spec | [docs/standards/export-spec.md](docs/standards/export-spec.md) |
| Asset and voice policy | [docs/standards/asset-policy.md](docs/standards/asset-policy.md) |
| QA standard | [docs/standards/qa-standard.md](docs/standards/qa-standard.md) |
| Publishing metadata rules | [docs/standards/metadata.md](docs/standards/metadata.md) |
| CLI references | [cog](docs/reference/cog-cli.md) · [cog-yt](docs/reference/yt-cli.md) · [cog-voice](docs/reference/elevenlabs-cli.md) · [HyperFrames](docs/reference/hyperframes.md) · [Antigravity](docs/reference/antigravity.md) · [cogandcode.audio](docs/reference/audio-kit.md) |
| Prompts the owner can give | [docs/PROMPT_BOOK.md](docs/PROMPT_BOOK.md) |
| Machine setup | [docs/SETUP.md](docs/SETUP.md) |
| How the whole system works, where files go | [docs/SYSTEM_GUIDE.md](docs/SYSTEM_GUIDE.md) |

The files in `docs/archive/` are historical background, **not instructions**.

## Repository layout

```text
AGENTS.md  CLAUDE.md  GEMINI.md     entry points (CLAUDE and GEMINI forward here)
pyproject.toml  package.json        Python package + CLI entry points; Node/HyperFrames dependencies
.agents/skills/<role>/SKILL.md      one skill per role (.claude/skills is a junction to it)
.agents/antigravity/                agy config + permission template (`permissions.template.json`)
src/cogandcode/core/                shared root discovery, .env loader, DB connection, episode helpers, HyperFrames CLI lookup
src/cogandcode/cli/                 cog, conductor, scenes, cogscript, elevenlabs, yt, publish, agy_run
src/cogandcode/audio/               procedural SFX, BGM engine, Cog motif, mixer
src/cogandcode/qa/                  check_spec, run_qa, finalize
render/                             HyperFrames kit: brand/, lib/, families/ (5 style families), vendor/, tools/
episodes/<YYYY-MM-DD-epNNN-slug>/   one folder per Short (01_analysis … 09_publish, render/, retro.md)
db/migrations/                      PostgreSQL schema (applied by cog db migrate)
tests/                              pytest suite (unit/, integration/, fixtures/)
assets/                             branding/ (channel art), audio/cc0/, reference/shortlist/
docs/                               strategy, creative, standards, reference, setup, prompt book
.build/                             gitignored local builds/caches (audio listening, db_exports)
```
