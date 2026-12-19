# AGENTS.md: Cog & Code Shorts system

Start here, whichever agent you are. **Cog & Code (`@cogandcode`)** makes original, story-driven YouTube Shorts about the hidden tricks inside everyday things, for smart, curious adults with no background in the subject.

Each Short is animated directly in code (HTML/CSS/SVG/Canvas/GSAP, with Three.js when 3D depth serves the explanation) inside HyperFrames, using bespoke episode craft (`render/brand/` typography, captions, and finish layer) plus layered studio audio. [docs/architecture.md](docs/architecture.md) holds the decisions and quality bars.

## Hard rules

1. **Zero AI-generated media.** No AI-made image, video, music, SFX or VFX, anywhere. Licensed **human-made** CC0 or royalty-free assets (3D kits, SFX, music, fonts) are allowed, each with its licence recorded through `cog asset add`. ElevenLabs is the voice only, through `cog-voice`. No remote media URL in scene code ([asset policy](docs/standards/asset-policy.md)).
2. **Blocked skills.** Never invoke `media-use` or `style-sampling`, nor the ElevenLabs `sound-effects`, `music` or `text-to-speech` skills.
3. **The narrator is heard, never seen.** No frog, monocle, mascot, mark or logo in any frame.
4. **Database writes go only through `cog`.** Never raw SQL, never the `postgres` superuser.
5. **One-pass execution & gates.** Every stage, automated validation, review agent (`viewer`, `frame-reviewer`), voice synthesis (`cog-voice cast`), delivery render (`hf render --quality delivery`), and scheduled YouTube upload runs **once** after its gate, in the producer's session. Never auto-retry, re-synthesize, or re-render silently: if a critical gate or check fails, **stop immediately**, report the defect and recommended fix to the owner, and wait for explicit approval before continuing.
6. **Facts.** Every factual line maps to a claim in the database with **at least 2 independent sources**. Where sources disagree (a date, a number), the script hedges ("early 1900s"). Never invent a source.
7. **Secrets.** `.env.local` and `%USERPROFILE%\.config\cog-and-code\` stay out of git and chat.
8. **Git.** No `add`, `commit` or `push` unless the owner asks in the current turn. Commits use the repo-local `user.name manishborikar92` and `user.email manishborikar92@gmail.com`, carry no AI co-author line, and are checked with `git log -1` afterwards. Commit only permanent project files: never scratch renders, audio WAVs or anything gitignored.
9. **Downloads.** Download only what the owner approved by name (kits and libraries already in the repo keep their recorded licences). Every new library, kit or package is asked for first, in one chat message naming it, its source and its size. Never route around a refused download.
10. **Never overwrite a render the owner has seen.** Preserve approved deliveries; new owner-requested revisions get explicit approval first.

## Who does what

| Who | Does |
| --- | --- |
| **Producer**: the Claude main session, one fresh session per Short, effort `high` ([producer skill](.agents/skills/producer/SKILL.md)) | `story.md`, `script.md`, `direction.md`, `storyboard.json`; Stage 3 audio (`cog-voice`, `cog-align`, `cog-audio`); Stage 4 bespoke HyperFrames picture (`cog-scene`, HTML/SVG/GSAP/Three.js, `hf check`, one `hf snapshot --review`, one delivery render + `cog-finalize`); Stage 5 `cog-qa`; Stage 6 single scheduled upload; `notes.md` |
| **Conductor** (`cog-conductor`) | validates the run plan (`cond plan`), checks tools (`cond preflight`), creates the episode and prepares `01_research/` (`cond start`) |
| **`viewer` agent** (`.claude/agents/viewer.md`) | **one** cold read of `02_script/script.md` -> `02_script/viewer_read.json` before `script_lock` |
| **`frame-reviewer` agent** (`.claude/agents/frame-reviewer.md`) | **one** cold review of `render/final.mp4` -> `05_qa/frame_review.json` against `checks.json`, `script.md` and `direction.md` |
| **Antigravity** (`cog-agy`, `gemini-4-hydrogen-high`) | `run <id> 1` research candidates & dossier (`researcher`); `turn <id> thumbnail-designer` (`04_thumbnail/`, in parallel with Stage 4); `turn <id> publisher` (`06_publish/` metadata); `run <id> 7` post-publish retro (`retro.md`); playbook refreshes (`visual-researcher`). Never stages 2–6 directly. |
| **Machine checks** | `cog-script`, `cog-voice preflight` (0 credits), `cog claim check`, `cog-align` (local `faster-whisper` transcript check), `cog-audio` (LUFS, TP, stereo width, word masking), `hf check --json`, `cog-thumb check`, `cog-finalize`, `cog-qa` (export spec, dead frames, silence, caption sync, provenance, `max_hold`, `motion_density`, `sfx_visual_sync`), `cog-publish --dry-run` |
| **Owner** | three concise touchpoints: pick topic (`topic_pick`), lock script (`script_lock`), approve final cut & thumbnail (`final_approval`). No technical questions go to the owner. |

A subagent is never resumed past about 150k tokens; start a fresh one.

## How a Short is made (6 Stages + Retro)

State lives in PostgreSQL (`cogandcode`); creative files live in `episodes/<id>/`. The canonical stage table is `src/cogandcode/core/episodes.py`.

| # | Stage | Who | Output | Check or gate | Paid / Public? |
| --- | --- | --- | --- | --- | --- |
| 1 | Research | conductor prep + Antigravity + Producer (`topic_pick`) + Antigravity dossier | `01_research/` (`channel_brief.md`, `pillar_decision.md`, `topic_candidates.md`, `research_dossier.md`) | `cog verify` (>= 3 claims, >= 2 sources each); **★1 `topic_pick`** | no |
| 2 | Script | Producer + `viewer` | `02_script/` (`story.md`, `script.md`, `direction.md`, `storyboard.json`, `viewer_read.json`) | `cog-script`, `cog-voice preflight`, 1 cold `viewer` read; **★2 `script_lock`** | no |
| 3 | Audio | Producer | `03_audio/` (`voice/voice.wav`, `words.json`, `captions.srt`, `cues.json`, `sfx/`, `bgm/`, `mix/mix.wav`, `mix_report.json`) | `cog-align` (`faster-whisper` transcript fidelity), `cog-audio render` (LUFS / width / masking) | **yes, once** |
| 4 | Animation & Thumbnail | Producer (`04_animation/`) & Antigravity (`04_thumbnail/`, parallel) | `04_animation/` (`shot_plan.md`, `scenes/`, `render/picture.mp4`, `render/final.mp4`); `04_thumbnail/` (`brief.md`, `designs/main/index.html`, `thumbnail.jpg`, `thumbnail_report.json`) | `cog-scene scaffold`, `hf check --json`, 1 `hf snapshot --review`, 1 delivery render, `cog-finalize`, `cog-thumb check` | no |
| 5 | QA & Packet | Producer + `frame-reviewer` + Antigravity (`publisher` metadata) | `05_qa/` (`checks.json`, `findings.json`, `frame_review.json`, `qa_report.md`), `06_publish/` (`metadata.json`, `upload_plan.json`, `approval_packet.md`) | `cog-qa --episode <id>`, 1 cold `frame-reviewer` review, `cog-publish --dry-run`; **★3 `final_approval`** | no |
| 6 | Publish | Producer | verified YouTube scheduled private upload + `videos` DB row | `cog-publish --slot` + `cog-yt status` | **public (scheduled)** |
| 7 | Retro (+7 d) | Antigravity | `retro.md` at episode root + DB metrics/learnings | retention mapped to beats/shots; updates playbooks once | no |

Every stage: `cog stage start <id> <n>`, complete work in one clean pass, then `cog stage finish <id> <n>` (which validates the stage contract via `cog validate <id> <n>`). `cog episode resume <id>` picks up any episode without chat history.

## Defaults & Visual Craft

- `topic_pick`, `script_lock` and `final_approval` pause for the owner ("no review needed" auto-passes `topic_pick` and `script_lock`; `final_approval` always waits before an upload).
- **Duration is story-driven** up to YouTube Shorts' **180 s** platform ceiling—never stretched or squeezed to hit a fixed 40–60 s quota.
- Delivery is **1080×1920 at 30 fps**, H.264 4:2:0 (`yuv420p`, BT.709) with `-14 LUFS` stereo AAC (`384k`).
- **Captions:** always mounted via `render/brand/captions.js` against `04_animation/scenes/data/timeline.js`.
- **Publishing:** private upload with `publishAt` (IST default if no timezone is given). Never uploaded public directly.

## Map

| Need | Read |
| --- | --- |
| Decisions, quality bars, studio kit (binding) | [architecture](docs/architecture.md) |
| Storytelling, look, motion craft, sound (required) | [creative bible](docs/creative/creative-bible.md) |
| Camera grammar, transitions, continuity | [camera and continuity](docs/creative/camera-and-continuity.md) |
| Channel, pillars, KPIs | [channel](docs/strategy/channel.md) |
| Topic rubric, anti-repetition | [decision rules](docs/strategy/decision-rules.md) |
| Visual & thumbnail craft notes | [visual playbook](docs/creative/visual-playbook.md) · [thumbnail playbook](docs/creative/thumbnail-playbook.md) |
| Standards | [QA](docs/standards/qa-standard.md) · [export](docs/standards/export-spec.md) · [assets](docs/standards/asset-policy.md) · [metadata](docs/standards/metadata.md) · [thumbnail](docs/standards/thumbnail-standard.md) |
| CLI references | [cog](docs/reference/cog-cli.md) · [cog-yt](docs/reference/yt-cli.md) · [cog-voice](docs/reference/elevenlabs-cli.md) · [HyperFrames](docs/reference/hyperframes.md) · [Antigravity](docs/reference/antigravity.md) · [audio kit](docs/reference/audio-kit.md) |
| Prompts, recovery, maintenance | [README](README.md) · [setup](docs/SETUP.md) |

## Repository layout

```text
AGENTS.md  CLAUDE.md  GEMINI.md       entry points (CLAUDE and GEMINI forward here)
.agents/skills/<name>/SKILL.md        stage and producer skills (.claude/skills is a junction)
.claude/agents/                       one-pass viewer and frame-reviewer agents
.agents/antigravity/                  agy config and permission template
src/cogandcode/                       core/, cli/ (cog, conductor, cogscript, elevenlabs, scene, yt, publish, thumb, agy_run), audio/ (align, build, bgm, sfx, library, mixer, masking), qa/ (run_qa, check_spec, finalize)
render/                               brand/ (tokens, captions, finish, cc-runtime, fonts), vendor/ (GSAP, Three.js)
episodes/<YYYY-MM-DD-epNNN-slug>/     one folder per Short (01_research..06_publish, 04_thumbnail, render/, retro.md)
db/migrations/  tests/  assets/  docs/  .build/ (gitignored)
```
