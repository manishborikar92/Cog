# AGENTS.md: Cog & Code Shorts system

Start here, whichever agent you are. **Cog & Code (`@cogandcode`)** makes original, story-driven YouTube Shorts about the hidden tricks inside everyday things, for smart, curious adults with no background in the subject. All visuals, VFX, SFX and music are made in code; ElevenLabs is the narrator's voice only.

## Hard rules

1. **Zero-AI media.** No AI or stock images, video, music, SFX or VFX, and no remote media URLs in scene code. ElevenLabs is the voice only, through `cog-voice` ([asset policy](docs/standards/asset-policy.md)).
2. **Blocked skills.** Never invoke `media-use` or `style-sampling`, nor the ElevenLabs `sound-effects`, `music` or `text-to-speech` skills.
3. **The narrator is heard, never seen.** No frog, monocle, mascot, mark or logo in any frame.
4. **Database writes go only through `cog`.** Never raw SQL, never the `postgres` superuser.
5. **Gates.** Paid actions (voice generation, Voice Design) and public actions (any YouTube upload, schedule, update or delete) happen only after their gate passes, exactly once, in the producer's session. The voice is generated once from the locked script: never regenerate it or change the script afterwards.
6. **Facts.** Every factual line maps to a sourced claim in the database, with at least two independent sources per episode. Never invent a source.
7. **Secrets.** `.env` and `%USERPROFILE%\.config\cog-and-code\` stay out of git and chat.
8. **No git writes** (`add`, `commit`, `push`) unless the owner asks in the current turn.

## Who does what

| Who | Does |
| --- | --- |
| **Producer**: the Claude main session, one fresh session per Short, effort `high` ([producer skill](.agents/skills/producer/SKILL.md)) | the story, script and direction; the sound and mix; the picture; fixes; the automated QA; every gate and every paid or public action; `notes.md` |
| **`viewer` agent** (`.claude/agents/viewer.md`) | a cold read of the script before `script_lock` |
| **`frame-reviewer` agent** (`.claude/agents/frame-reviewer.md`) | a frame-by-frame review of the draft render |
| **Antigravity** (`cog-agy`, `gemini-4-hydrogen-high`) | research gathering (3), the thumbnail (7), metadata (9) and retros (10). Never the script; never audio, animation or QA (5, 6, 8). |
| **Automated** | stages 1–2, validation, the voice preflight, the mix report, `hf check`, `cog-qa`, `cog-spec`, `cog-thumb check`, the publish dry run |
| **Owner** | `topic_pick`, `script_lock` and `final_approval` |

Each review gets at most 2 rounds; minor findings are fixed without a re-check. A subagent is never resumed past about 150k tokens.

## How a Short is made

State lives in PostgreSQL (`cogandcode`); creative files live in `episodes/<id>/`. The code's copy of this table is `src/cogandcode/core/episodes.py`.

| # | Stage | How-to | Output |
| --- | --- | --- | --- |
| 1–2 | Channel brief, pillar | automatic (`cog-conductor start`) | `01_analysis/`, `02_pillar/` |
| 3 | Research | [researcher](.agents/skills/researcher/SKILL.md) | candidates, then the dossier and claims |
| — | *`topic_pick`* | the owner picks from 3 one-sentence pitches | |
| 4 | Story, script, direction | [writer](.agents/skills/writer/SKILL.md) | `04_script/`, `viewer_read.json` |
| — | *`script_lock`* | the owner reads the script; the hash is stored | |
| 5 | Audio | [audio-producer](.agents/skills/audio-producer/SKILL.md) | `05_audio/mix/mix.wav` |
| 6 | Animation | [animator](.agents/skills/animator/SKILL.md) | `06_animation/scenes/`, `render/draft.mp4`, `frame_review.json` |
| 7 | Thumbnail | [thumbnail-designer](.agents/skills/thumbnail-designer/SKILL.md) | `07_thumbnail/thumbnail.jpg` |
| 8 | QA | the producer skill | `08_qa/`, `render/final.mp4` |
| — | *`final_approval`* | the owner approves the video, thumbnail, title and slot | |
| 9 | Publish | [publisher](.agents/skills/publisher/SKILL.md) | the scheduled upload |
| 10 | Retro (48 h, 7 d) | [retro-analyst](.agents/skills/retro-analyst/SKILL.md) | `retro.md`, learnings |

Every stage: `cog stage start <id> <n>`, the work, then `cog stage finish <id> <n>`, which validates the stage contract. `cog episode resume <id>` picks up any episode with no chat history.

## Defaults

- `script_lock` and `final_approval` pause for the owner ("no review needed" makes them automatic). `topic_pick` is automatic (the producer picks the strongest pitch) unless the prompt asks to pick.
- 40–60 s, unless the story earns more.
- **Publishing is YouTube scheduled publishing:** a private upload with `publishAt`, made public by YouTube at the slot. A time without a zone is IST. Nothing is uploaded public directly.
- Two days per Short: day 1 to the locked script, day 2 to the approval packet.

## Map

| Need | Read |
| --- | --- |
| Storytelling, house style, sound (required) | [creative bible](docs/creative/creative-bible.md) |
| Channel, pillars, KPIs | [channel](docs/strategy/channel.md) |
| Topic rubric, anti-repetition | [decision rules](docs/strategy/decision-rules.md) |
| Research notes behind the craft rules | [visual playbook](docs/creative/visual-playbook.md) · [thumbnail playbook](docs/creative/thumbnail-playbook.md) |
| Standards | [QA](docs/standards/qa-standard.md) · [export](docs/standards/export-spec.md) · [assets](docs/standards/asset-policy.md) · [metadata](docs/standards/metadata.md) · [thumbnail](docs/standards/thumbnail-standard.md) |
| CLI references | [cog](docs/reference/cog-cli.md) · [cog-yt](docs/reference/yt-cli.md) · [cog-voice](docs/reference/elevenlabs-cli.md) · [HyperFrames](docs/reference/hyperframes.md) · [Antigravity](docs/reference/antigravity.md) · [audio kit](docs/reference/audio-kit.md) |
| Prompts, recovery, maintenance | [README](README.md) · [setup](docs/SETUP.md) |

`docs/archive/` and `docs/proposals/` are background, not instructions.

## Repository layout

```text
AGENTS.md  CLAUDE.md  GEMINI.md     entry points (CLAUDE and GEMINI forward here)
.agents/skills/<name>/SKILL.md      the producer skill and the stage how-tos (.claude/skills is a junction)
.claude/agents/                     the viewer and frame-reviewer agent definitions
.agents/antigravity/                agy config and permission template
src/cogandcode/                     core/, cli/ (cog, conductor, scenes, cogscript, elevenlabs, yt, publish, agy_run), audio/, qa/
render/                             the house style: brand/ (tokens, captions, finish), lib/ (the component kit), vendor/, tools/
episodes/<YYYY-MM-DD-epNNN-slug>/   one folder per Short
db/migrations/  tests/  assets/  docs/  .build/ (gitignored)
```
