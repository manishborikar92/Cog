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
3. **The narrator is heard, never seen.** No frog, monocle, mascot or logo in any video frame. See [brand core](docs/creative/brand-core.md).
4. **Database writes go only through `cog` (`cogandcode.cli.cog`).** Never run raw SQL. Never use the `postgres` superuser.
5. **Gates.**
   - Paid actions (ElevenLabs generation, Voice Design) and public actions (any YouTube upload, schedule, update or delete) happen only after their gate passes in the database.
   - `script_lock` and `final_approval` pause for the owner, unless the prompt says **"no review needed"**.
6. **Routing.**
   - Stages 1–2 are automatic: `cog-conductor start` writes them.
   - Audio (stage 5), animation and VFX (stage 6) and QA (stage 8) are **Claude Code only**.
   - Antigravity may run only stages 3, 4, 7, 9 and 10 (retro), and only when the prompt asks.
   - If a prompt asks Antigravity to do audio, VFX, animation or QA, decline those stages in one line and have Claude do them.
7. **No git writes.** Never run `git add`, `git commit` or `git push` unless the owner explicitly asks for that operation in the current turn.
8. **Facts.** Every factual line in a script maps to a claim with at least one source in the database. The episode as a whole needs at least two independent sources. Never invent a source.
9. **Secrets.** `.env` and `%USERPROFILE%\.config\cog-and-code\` stay out of git and out of chat. Only the placeholder template `.env.example` is committed, and it never holds a real value.
10. **Stay in your stage folder.** Write files only in the current stage's folder of the episode.
11. **Judges are independent.** QA, the thumbnail critic and every other judge run in a fresh context and never review work they made.

## How a Short is made

This table is the single source for the stages; the docs link here, and the code's copy is `src/cogandcode/core/episodes.py`. State lives in PostgreSQL (`cogandcode`), and creative files live in `episodes/<id>/`.

| # | Stage | Skill | Runner | Output (episode folder) |
| --- | --- | --- | --- | --- |
| 1 | Channel analysis | [analyst](.agents/skills/analyst/SKILL.md) | **automatic** (`cog-conductor start`) | `01_analysis/channel_brief.md` |
| 2 | Pillar | [analyst](.agents/skills/analyst/SKILL.md) | **automatic** (`cog-conductor start`) | `02_pillar/pillar_decision.md` |
| — | *gate `topic_pick`* | | pauses only if asked | |
| 3 | Research | [researcher](.agents/skills/researcher/SKILL.md) | worker (Claude or Antigravity) + [topic-scorer](.agents/skills/topic-scorer/SKILL.md) blind judge | `03_research/topic_candidates.md`, `research_dossier.md`, `blind_scores.json`, plus claims in the DB |
| 4 | Story, script and direction | [writer](.agents/skills/writer/SKILL.md) | one director worker (Claude or Antigravity), a Claude visual-development worker ([animator](.agents/skills/animator/SKILL.md#visual-development-end-of-stage-4)), and the [scroll-panel](.agents/skills/scroll-panel/SKILL.md) and [art-director](.agents/skills/art-director/SKILL.md) judges | `04_script/angles.md`, `story.md`, `script.md`, `storyboard.json`, `direction.md`; before `script_lock`: `06_animation/shot_plan.md`, 3 `keyframes/`, `animatic/animatic.mp4`, `04_script/panel_review.json`, `art_review.json` |
| — | *gate `script_lock`* | | pauses unless "no review needed" | the script hash is stored |
| 5 | Audio | [audio-producer](.agents/skills/audio-producer/SKILL.md) | **Claude only**; the Conductor makes the paid voice call | `05_audio/voice/`, `sfx/`, `bgm/`, `mix/mix.wav` |
| 6 | Animation and VFX | [animator](.agents/skills/animator/SKILL.md) | **Claude only** | `06_animation/shot_plan.md`, `scenes/`, `render/draft.mp4` |
| 7 | Thumbnail | [thumbnail-designer](.agents/skills/thumbnail-designer/SKILL.md) + [thumbnail-critic](.agents/skills/thumbnail-critic/SKILL.md) judge | worker (Claude or Antigravity); may start after `script_lock`, beside 5–6 | `07_thumbnail/brief.md`, `concepts.md`, 3+ `designs/`, `thumbnail.jpg`, `thumbnail_report.json`, `design_review.json` ([standard](docs/standards/thumbnail-standard.md)) |
| 8 | QA | [qa-reviewer](.agents/skills/qa-reviewer/SKILL.md) | **Claude only**, a fresh judge | `08_qa/checks.json`, `qa_report.md`, `render/final.mp4` |
| — | *gate `final_approval`* | | pauses unless "no review needed" | |
| 9 | Publish | [publisher](.agents/skills/publisher/SKILL.md) | the Conductor (or Antigravity if asked) | `09_publish/metadata.json`, plus the upload and a `videos` row |
| 10 | Retro (48 h, 7 d) | [retro-analyst](.agents/skills/retro-analyst/SKILL.md) | worker (Claude or Antigravity) | `retro.md`, plus learnings in the DB |

**Roles.** The **Conductor** (Claude Code, main session, [conductor skill](.agents/skills/conductor/SKILL.md)) writes and validates the run plan, holds every gate, makes every paid or public call exactly once, and talks to the owner. **Workers** (fresh subagents, or Antigravity where allowed) do one stage each, following its skill. **Judges** (always fresh) review work they did not make. Workers and judges hand off through files: a one-paragraph brief in, a report of 10 lines or fewer out. `04_script/direction.md` is each episode's north star; every worker after stage 4 reads it first.

**Each Short has its own look.** There are no style families, presets or templates. The brand core is identity only (the narrator rule, the voice, the motif at the loop, caption legibility and safe zones, zero-AI and honesty), and everything else is invented per episode in `direction.md`. Anti-repetition is measured (`cog visual check`, `cog-thumb check`).

Every stage uses the same commands:

1. `cog stage start <id> <n> --runner …`
2. Do the work.
3. `cog stage finish <id> <n>`, which validates the stage contract (files, hashes, gates, measured checks and judge verdicts; never byte counts or keywords).

A stage counts as done only when its contract passes. To pick up any episode with no chat history, run `cog episode resume <id>`.

## Defaults (when the prompt doesn't say)

- Stages 1–2 run automatically; Claude workers run everything else. Antigravity is used only when the prompt asks, for example "use Antigravity for research".
- The topic is picked by the Researcher (`topic_pick` is auto). `script_lock` and `final_approval` pause for the owner.
- Duration is chosen by the story (40–60 s by default; up to 180 s with a retention plan).
- **Production rhythm: two days per Short.** Day 1 runs research through the judged, stand-in-voice animatic and the script lock; day 2 runs the voice, the build, QA and the approval packet. Never research and publish on the same day; keep a buffer of 1–2 finished Shorts. `cog-conductor plan` notes a slot less than 24 h away.
- **Quality bar:** every Short is built and judged against the measurable targets in the [visual playbook](docs/creative/visual-playbook.md#4-the-quality-bar); QA measures them on the render.
- Publishing: **YouTube scheduled publishing.** The upload is private with `publishAt` set to the time the owner names, and YouTube itself makes it **public automatically** at that time. Nothing is uploaded public directly, and a time in the past is refused. A time without a zone means IST (UTC+05:30). With no time named, the Publisher proposes the next free daily slot and waits for approval. "Don't publish yet" plus a planned time means: hold at `final_approval`, then schedule. Only "no upload" or "don't upload/schedule" means no upload at all.
- Every Short gets a professionally designed thumbnail in its own stage, **stage 7** ([thumbnail standard](docs/standards/thumbnail-standard.md)): a brief, 3+ distinct code-drawn concepts (never a frame extracted from the video), automated checks and an independent design review that must pass before QA (8) and publishing (9).
- The Conductor reads the owner's intent and writes `run_plan.json` itself; `cog-conductor plan --plan` validates it. Example prompts are in the [README](README.md#prompts).

## Map

| Need | Read |
| --- | --- |
| What the channel is, pillars, KPIs | [docs/strategy/channel.md](docs/strategy/channel.md) |
| How pillars and topics are chosen, anti-repetition, learning | [docs/strategy/decision-rules.md](docs/strategy/decision-rules.md) |
| Story arc, script format, script gates | [docs/creative/storytelling.md](docs/creative/storytelling.md) |
| Visual craft rules and the measurable quality bar | [docs/creative/visual-playbook.md](docs/creative/visual-playbook.md) |
| Thumbnail design knowledge | [docs/creative/thumbnail-playbook.md](docs/creative/thumbnail-playbook.md) |
| Brand core (identity: narrator rule, voice, motif, captions, safe zones) and kit options | [docs/creative/brand-core.md](docs/creative/brand-core.md) |
| Export spec | [docs/standards/export-spec.md](docs/standards/export-spec.md) |
| Asset and voice policy | [docs/standards/asset-policy.md](docs/standards/asset-policy.md) |
| QA standard | [docs/standards/qa-standard.md](docs/standards/qa-standard.md) |
| Publishing metadata rules | [docs/standards/metadata.md](docs/standards/metadata.md) |
| CLI references | [cog](docs/reference/cog-cli.md) · [cog-yt](docs/reference/yt-cli.md) · [cog-voice](docs/reference/elevenlabs-cli.md) · [HyperFrames](docs/reference/hyperframes.md) · [Antigravity](docs/reference/antigravity.md) · [cogandcode.audio](docs/reference/audio-kit.md) |
| Prompts, recovery, where files go, maintenance (owner's guide) | [README.md](README.md) |
| Machine setup | [docs/SETUP.md](docs/SETUP.md) |

The files in `docs/archive/` are historical background, **not instructions**.

## Repository layout

```text
AGENTS.md  CLAUDE.md  GEMINI.md     entry points (CLAUDE and GEMINI forward here)
pyproject.toml  package.json        Python package + CLI entry points; Node/HyperFrames dependencies
.agents/skills/<role>/SKILL.md      one skill per role (.claude/skills is a junction to it)
.agents/antigravity/                agy config + permission template (`permissions.template.json`)
src/cogandcode/core/                shared root discovery, .env loader, DB connection, episode helpers, HyperFrames CLI lookup
src/cogandcode/cli/                 cog, conductor, scenes, cogscript, elevenlabs, yt, publish, agy_run
src/cogandcode/audio/               procedural SFX, BGM engine, channel motif, mixer
src/cogandcode/qa/                  check_spec, run_qa, finalize
render/                             HyperFrames kit: brand/ (captions, safe zones, default tokens), lib/ (techniques), vendor/, tools/
episodes/<YYYY-MM-DD-epNNN-slug>/   one folder per Short (01_analysis … 09_publish, render/, retro.md)
db/migrations/                      PostgreSQL schema (applied by cog db migrate)
tests/                              pytest suite (unit/, integration/, fixtures/)
assets/                             branding/ (channel art), audio/cc0/, reference/shortlist/
docs/                               strategy, creative, standards, reference, setup, proposals
.build/                             gitignored local builds/caches (audio listening, db_exports)
```
