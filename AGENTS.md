# AGENTS.md: Cog & Code Shorts system (pipeline v5)

Start here, whichever agent you are. **Cog & Code (`@cogandcode`)** makes original, story-driven YouTube Shorts about the hidden tricks inside everyday things, for smart, curious adults with no background in the subject.

**Pipeline v5** (locked by the owner on 2026-12-12) makes each Short as a small animated film: a lit **3D world** (sets, weather, light, one moving camera) with **2D cut-out characters** standing in it as lit, shadow-casting cards, and explanations drawn on surfaces inside that world. A studio library (cast, sets, acting, camera, VFX and sound presets) is built once; each Short is mostly data compiled by the director engine. The [plan of record](docs/proposals/2026-12-12-v5-plan-of-record.md) is the source of truth for v5: its decisions D1–D16, its measured quality bars (§3) and its build order (§5).

**Build status.** The studio library is being built (plan of record §5, phase 1). Progress, the one next action and what is open are in [`docs/v5-build-log.md`](docs/v5-build-log.md). No new Short is started until the library passes acceptance 1 (§5 step 7); acceptance 2 (step 8) is the first new Short. The two retros already scheduled still run on their dates.

## Hard rules

1. **Zero AI-generated media.** No AI-made image, video, music, SFX or VFX, anywhere. Licensed **human-made** CC0 or royalty-free assets (set kits, character art parts, SFX, music, fonts) are allowed, each with its licence recorded through `cog asset add`. ElevenLabs is the voice only, through `cog-voice`. No remote media URL in scene code ([asset policy](docs/standards/asset-policy.md)).
2. **Blocked skills.** Never invoke `media-use` or `style-sampling`, nor the ElevenLabs `sound-effects`, `music` or `text-to-speech` skills.
3. **The narrator is heard, never seen.** No frog, monocle, mascot, mark or logo in any frame.
4. **Database writes go only through `cog`.** Never raw SQL, never the `postgres` superuser.
5. **Gates, paid and public actions.** Paid actions (the voice, Voice Design) and public actions (any YouTube upload, schedule, update or delete) happen only after their gate, **exactly once**, in the producer's session. The voice is generated once, from the script locked at the animatic; never regenerate it or change the script afterwards. Cast voices are designed once for the whole channel, not per Short.
6. **Facts.** Every factual line maps to a claim in the database with **at least 2 independent sources**. Where sources disagree (a date, a number), the script hedges ("early 1900s"). Never invent a source.
7. **Secrets.** `.env` and `%USERPROFILE%\.config\cog-and-code\` stay out of git and chat.
8. **Git.** No `add`, `commit` or `push` unless the owner asks in the current turn. Commits use the repo-local `user.name manishborikar92` and `user.email manishborikar92@gmail.com`, carry no AI co-author line, and are checked with `git log -1` afterwards. Commit only permanent project files: never scratch renders, review rounds, comparisons, spikes or anything meant to be deleted later.
9. **Downloads.** Download only what the owner approved by name (approved so far: Open Peeps, the whisperx alignment model, `wheel`, `whisperx`, `faster-whisper`; kits already in the repo keep their recorded licences). Every new library, kit or package is asked for first, in one chat message naming it, its source and its size. Never route around a refused download.
10. **Never overwrite a render the owner has seen.** New outputs get new names (`animatic_v2.mp4`, `draft_r2.mp4`).

## Who does what

| Who | Does |
| --- | --- |
| **Producer**: the Claude main session, one fresh session per Short, effort `high` ([producer skill](.agents/skills/producer/SKILL.md)) | the pitches, story, script and **scene and camera plan**; the animatic; the sound and mix; the picture (polishing the signature move and key acting); fixes; automated QA; every gate and every paid or public action; `notes.md` |
| **Conductor** (`cog-conductor`) | plans a run from the prompt (`cond plan`), checks the tools (`cond preflight`), creates the episode and writes stages 1–2 automatically (`cond start`) |
| **Director engine** (code, phase 1) | compiles `scene_plan.json` into a HyperFrames project: sets, cast, blocking, acting presets, lip sync, camera paths, transitions, light and VFX, with no scene code per episode |
| **`viewer` agent** (`.claude/agents/viewer.md`) | a cold read of the script before the scene plan is built |
| **`frame-reviewer` agent** (`.claude/agents/frame-reviewer.md`) | a cold review of the **animatic** (stage 4c) and of the **draft** (stage 6b), from contact sheets, motion strips and the motion report |
| **Antigravity** (`cog-agy`, `gemini-4-hydrogen-high`) | research (3a, 3c), the thumbnail (7), metadata (9a), retros (10); an **advisory** watch of the animatic and the draft (about 1 frame a second, no sound, no vote). Never the script, the plan, audio, animation or QA. |
| **Machine checks** | `plan_check` (the plan: jumps, pops, line of action, subject size), `cog-framing` (the caption band and the subject band), `cog-acting` (the acting log: foot slide, rig faults, a gesture and an expression for every beat, m/b/p closure, and the lip-sync score against the whisperx alignment), `cog-motion` (the motion gate, also a blocker inside `cog-qa` for v5), `cog-script` and `cog-voice preflight` (the script, 0 credits), the mix report, `hf check`, `cog-qa`, `cog-spec`, `cog-thumb check`, the publish dry run. `cog validate` runs the framing, acting and lip-sync checks at stages 4 and 6. The frame reviewer still judges what no machine can: story clarity, acting quality and light. |
| **Owner** | three touchpoints per Short, about 5 minutes in all: pick a pitch (`topic_pick`), watch the animatic (`script_lock`, which also authorises the paid voice), approve the final (`final_approval`). No technical questions go to the owner. |

Each review gets at most 2 rounds; minors are fixed without a re-check; anything still open after round 2 goes to the owner. Reviewers are never told what was intended. A subagent is never resumed past about 150k tokens: start a fresh one.

## How a Short is made

State lives in PostgreSQL (`cogandcode`); creative files live in `episodes/<id>/`. The stage numbers are 1–10; v5 adds lettered steps inside stages 3–6. The code's copy is `src/cogandcode/core/episodes.py` (episodes with `plan_version` 5 get the v5 contracts).

| # | Step | Who | Output | Gate or check | Paid? |
| --- | --- | --- | --- | --- | --- |
| 1–2 | Channel brief, pillar | conductor | `01_analysis/`, `02_pillar/` | — | no |
| 3a | Candidate stories | Antigravity | 6–8 true stories that pass the **6 hard filters**, each with a **scene budget** (about 5 place or time jumps in 60 s at most) | filters | no |
| 3b | Three pitches | producer | one sentence each, with its **signature shot** and **signature move** | — | no |
| ★1 | **Pick a pitch** (owner, about 1 min) | owner | `topic_pick` | | |
| 3c | Dossier | Antigravity | sourced claims, 2+ independent sources each | the producer spot-checks the twist's claims | no |
| 4a | Story and script, **written in scenes** | producer | `story.md` (with its scene list), `script.md`, `storyboard.json`, `direction.md` | `cog-script`; `cog-voice preflight` (0 credits); then the `viewer` cold read, before 4b starts | no |
| 4b | **Scene and camera plan** | producer | `04_script/scene_plan.json`: set maps, blocking, line of action, world-state timeline, one camera path per scene, transitions, light | `plan_check` PASS | no |
| 4c | **Animatic** (540×960) | producer + engine | `04b_animatic/animatic.mp4` with a free local stand-in voice (Windows speech, never published), temp music, ambience and key SFX | motion gate (`motion.json` PASS); `frame-reviewer` (`frame_review.json`); Antigravity watch (advisory) | no |
| ★2 | **Watch the animatic** (owner, about 2 min) | owner | `script_lock`: the script hash is stored and the paid voice is authorised | | |
| 5a | Voice, generated once | producer | `05_audio/voice/` | voice preflight; transcript check | **yes, once** |
| 5b | Alignment and retime | engine | word and phoneme times (whisperx); the camera plan's landings retimed to the real voice; mouth tracks | lip-sync score | no |
| 5c | Sound | producer + engine | SFX from plan events, music cut on bar lines, ambience with J-cuts, `05_audio/mix/mix.wav` | mix report | no |
| 6a | Full build | engine + producer | `06_animation/scenes/` at 1080×1920, 30 fps | `hf check`; `plan_check` again | no |
| 6b | Draft render and review | producer | `render/draft.mp4` | motion gate; `frame-reviewer`; Antigravity watch (advisory) | no |
| 7 | Thumbnail | Antigravity, beside 5–6 | `07_thumbnail/thumbnail.jpg` from real frames | `cog-thumb check` | no |
| 8 | QA and the one delivery render | producer, automated | `render/final.mp4`, `08_qa/` | `cog-qa` plus the motion gate | no |
| 9a | Metadata and approval packet | Antigravity, then producer | `09_publish/` | every claim checked; publish dry run | no |
| ★3 | **Approve the final** (owner, about 2 min) | owner | `final_approval` | | |
| 9b | Scheduled upload, once | producer | a private upload with `publishAt` | — | public |
| 10 | Retros (48 h, 7 d) | Antigravity | `retro.md`; the retention curve mapped to scenes and transitions; learnings | feeds the filters, presets and A/B tests | no |

Every stage: `cog stage start <id> <n>`, the work, then `cog stage finish <id> <n>`, which validates the stage contract. For a v5 episode, stage 4 does not finish and `script_lock` cannot pass until the scene plan passes `plan_check`, the animatic passes the motion gate and the frame reviewer has written its review (the owner may lock over a `revise` after watching). `cog episode resume <id>` picks up any episode with no chat history.

## The picture, in one table

| Layer | Method |
| --- | --- |
| World: sets, light, weather, camera | 3D in Three.js inside HyperFrames; one set per place, built in full; at least 2 light states per Short, the light change carrying the story turn |
| Characters | 2D cut-outs as lit, shadow-casting cards in the world, about 4.6 heads tall with a neck, jaw, elbows and knees ([characters doc §10](docs/proposals/2026-12-11-characters-3d-vs-2d.md)); a drawn face system, lip sync from the word alignment, acting presets with anticipation, accent and settle |
| Explanations | 2D on surfaces in the world (a map on a table, a plan on the ground), reached by a camera move or a push-through |
| Text | captions in screen space at the house position; labels projected into the world beside what they name; a chip only for a number or date the voice also says |
| Camera | one continuous camera path per scene, landing before its word and holding still during payoffs; scene changes only through the allowed transitions (continuous move, cut on an action, locked relight, push-through, foreground wipe, match cut, rewind, at most 2 short dissolves) |
| VFX | in the world, with causes (dust in light, rain, smoke, lantern glow, time-lapse skies); one big VFX moment per Short; screen-space effects only grain, vignette and depth of field |

The measured bars every Short must meet (cuts, camera speed, landings, continuity, framing, characters, lip sync, light, sound, delivery, budget) are the plan of record's §3; the six story filters and the camera, transition and continuity rules are in the creative bible. The stage skills name every command.

## Defaults

- `topic_pick`, `script_lock` and `final_approval` pause for the owner ("no review needed" makes the first two automatic; `final_approval` always waits for the owner before an upload).
- 40–60 s, unless the story earns more. Delivery is **1080×1920 at 30 fps**.
- **A/B tests under way** (each Short records its arms in `story.md`; the retros decide): pacing, the script header's `pace: current` (≤ 130 words/min) against `pace: fast` (150–165), alternating Short by Short, starting with `fast`; captions, the house style against the 1–2 word style, alternating every 2 Shorts.
- **Publishing is YouTube scheduled publishing:** a private upload with `publishAt`, made public by YouTube at the slot. A time without a zone is IST. Nothing is uploaded public directly.
- About one producer day, about 5 owner minutes and about 700–900 ElevenLabs credits per Short; renders about 3 min (animatic) and 7 min (draft, delivery).

## Map

| Need | Read |
| --- | --- |
| v5 decisions, quality bars, build order (binding) | [plan of record](docs/proposals/2026-12-12-v5-plan-of-record.md) · [build log](docs/v5-build-log.md) |
| Storytelling, the look, camera, sound (required) | [creative bible](docs/creative/creative-bible.md) |
| Camera grammar, transitions, continuity (detail) | [continuity and camera](docs/proposals/2026-12-11-continuity-and-camera.md) §5 |
| Channel, pillars, KPIs | [channel](docs/strategy/channel.md) |
| Topic rubric, anti-repetition | [decision rules](docs/strategy/decision-rules.md) |
| Research notes behind the craft rules | [visual playbook](docs/creative/visual-playbook.md) · [thumbnail playbook](docs/creative/thumbnail-playbook.md) |
| Standards | [QA](docs/standards/qa-standard.md) · [export](docs/standards/export-spec.md) · [assets](docs/standards/asset-policy.md) · [metadata](docs/standards/metadata.md) · [thumbnail](docs/standards/thumbnail-standard.md) |
| CLI references | [cog](docs/reference/cog-cli.md) · [cog-yt](docs/reference/yt-cli.md) · [cog-voice](docs/reference/elevenlabs-cli.md) · [HyperFrames](docs/reference/hyperframes.md) · [Antigravity](docs/reference/antigravity.md) · [audio kit](docs/reference/audio-kit.md) |
| Prompts, recovery, maintenance | [README](README.md) · [setup](docs/SETUP.md) |

The plan of record is binding. The other files in `docs/proposals/` hold the reasoning behind it, and `docs/archive/` is history: read them for detail, not as instructions.

## Repository layout

```text
AGENTS.md  CLAUDE.md  GEMINI.md     entry points (CLAUDE and GEMINI forward here)
.agents/skills/<name>/SKILL.md      the producer skill and the stage how-tos (.claude/skills is a junction)
.claude/agents/                     the viewer and frame-reviewer agent definitions
.agents/antigravity/                agy config and permission template
src/cogandcode/                     core/, cli/ (cog, conductor, scenes, cogscript, elevenlabs, yt, publish, agy_run), audio/, qa/ (incl. plan_check, motion_gate)
render/                             brand/ and lib/ (the v4 house style and kit); spike/ (the v5 spikes, untracked, becoming the library)
episodes/<YYYY-MM-DD-epNNN-slug>/   one folder per Short; 04b_animatic/ holds the stage 4c animatic and its reports
db/migrations/  tests/  assets/  docs/  .build/ (gitignored)
```
