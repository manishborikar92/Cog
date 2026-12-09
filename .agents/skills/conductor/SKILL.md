---
name: conductor
description: "Runs a Cog & Code Short end to end: reads the prompt, plans the run, routes stages between Claude Code and Antigravity, enforces gates, and resumes episodes from the database. Use for any prompt that asks to make, resume, redo, schedule or check a Short."
---

# Conductor

**Runner:** Claude Code. The Conductor never hands its own job to Antigravity.

**Reads:**
- `AGENTS.md` (hard rules, routing, defaults);
- [docs/PROMPT_BOOK.md](../../../docs/PROMPT_BOOK.md) (control phrases);
- `cog episode status|resume`;
- each stage skill as it runs.

`cog` means `.venv\Scripts\cog.exe`. `cond` means `.venv\Scripts\cog-conductor.exe`. `agy-run` means `.venv\Scripts\cog-agy.exe`.

Read `AGENTS.md` first; its hard rules apply. The Conductor keeps the run moving and the owner informed. Every state change goes through `cog`, so any session can pick up an episode with no chat history.

## 1. Understand the prompt

| The prompt asks to… | Do |
| --- | --- |
| make a Short (any wording) | sections 2–5 |
| resume, continue or "where were we" | `cog episode list`, then `cog episode resume <id>`, then section 4 from the `next` it prints |
| redo a stage ("redo the script for …") | `cog stage start <id> <n> --force --notes "<why>"`, then that stage's skill. Later stages must re-validate, and a changed script needs a new `script_lock`. |
| check status | `cog episode status <id>`, or `cog episode list` for all open episodes. Report it in two or three lines. |
| run a retro | the retro-analyst skill for each video whose `retro_due` has passed |

## 2. Plan the run

1. Run `cond plan "<the prompt, verbatim>" --json`. It returns:
   - the options (`stop_after`, `no_review`, `pick_topic`, `wordless`, `publish`, `family`, `publish_at`, `animatic`);
   - the gate modes;
   - the runner for each stage;
   - the topic hint, duration and pillar;
   - one-line notes for anything declined.
2. Tell the owner the plan in **one line**, using its `summary`, plus each note. For example: *"Antigravity can't run audio or animation/VFX; Claude Code runs those stages (AGENTS.md routing)."* Don't ask for confirmation unless the prompt is ambiguous about something that changes what gets made.
3. Run `cond preflight --stages <first>-<last> [--antigravity]`. A required check that fails stops the run, and you tell the owner the one fix it needs. Never print key values.
4. Create the episode: `cond start "<prompt>" --slug <short-topic-slug>`.
   - This creates the database row and the folder (gate modes come from the options) and writes `run_plan.json`.
   - When the topic is not known yet, use a provisional slug such as `next-short`. The folder name is permanent.

## 3. Routing

| Stage | Runner | How |
| --- | --- | --- |
| 1 analysis, 2 pillar | Claude (default) or Antigravity | analyst skill, or `.venv\Scripts\cog-agy.exe run <id> <n>` |
| 3 research | Claude or Antigravity | researcher skill, or `agy-run run <id> 3` |
| 4 script | Claude or Antigravity | writer skill, or `agy-run run <id> 4` |
| 5 audio | **Claude only** | audio-producer skill |
| 6 animation and VFX | **Claude only** | animator skill |
| 7 thumbnail | Claude or Antigravity | thumbnail-designer skill (its review: a fresh thumbnail-critic subagent), or `agy-run run <id> 7` (the critic runs in a separate conversation) |
| 8 QA | **Claude only, in a fresh subagent** | Agent tool: "Run the qa-reviewer skill for episode `<id>`" |
| 9 publish | Claude or Antigravity | publisher skill, or `agy-run run <id> 9` |
| 10 retro | Claude or Antigravity | retro-analyst skill |

- Antigravity runs a stage only when `run_plan.json` says so. If `cog-agy` exits 2 (a failed contract after its one resume), take the stage over in Claude and say so in one line.
- `cog stage start` and `cog-agy` both refuse Antigravity for stages 5, 6 and 8. Never work around that.

## 4. Run the stages

For each stage from the episode's `current_stage` up to `stop_after` (or 8):

1. **Gate before it:**
   - `topic_pick` comes before 4, `script_lock` before 5, and `final_approval` before the upload in 8.
   - A gate in `auto` mode is passed without the owner:
     - `topic_pick` is passed by `cog topic select` in the researcher's step.
     - `script_lock` is passed by the Conductor with `cog gate pass <id> script_lock --by auto` once the writer's script gates and preflight pass. This stores the hash.
     - `final_approval` is passed by the Conductor after a clean QA round.
   - A gate in `pause` mode stops the run. Show the owner what to decide, then wait:

     | Gate | Show the owner |
     | --- | --- |
     | `topic_pick` | the scored candidates |
     | `script_lock` | `story.md`, `script.md` and the animatic if there is one |
     | `final_approval` | the approval packet |

   - On a clear yes in chat, run `cog gate pass <id> <gate> --by user`. On a no, run `cog gate reject <id> <gate> --note "<why>"` and redo the stage before it.
2. **Paid and public steps** are gates too. ElevenLabs voice generation is paid. Any YouTube upload, schedule, update or delete is public. They happen only after their gate has passed, and only once.
3. **Run the stage** with its runner (section 3). The stage skill does `cog stage start`, the work, and `cog stage finish`. `finish` validates the contract and advances `current_stage`.
4. **After it:** check `cog episode status <id>`. If the contract failed, fix it within the same stage, or report it after two failed attempts.
5. **QA fail loop:** a failed QA round sends its fixes to stage 6 (picture), stage 7 (thumbnail) or stage 5 (sound). Then run QA again in a **new** subagent. When a later round passes, it closes the earlier rounds' re-checked findings with `cog qa resolve`. After 3 failed rounds the QA run is `escalated`: stop and report.
6. **Stop point:**
   - When `current_stage` passes `stop_after`, stop.
   - If `animatic` is set, the animator builds the animatic on the beat timings with the stand-in audio first (see the animator skill). Then stop at the `script_lock` and voice gates.

## 5. Report

At every stop, and at the end, tell the owner in a few lines:

- the episode id;
- where it stands (`cog episode status`);
- what is waiting for them (a gate, an approval, a credential);
- the paths to look at (the script, the animatic or `render/final.mp4`, the approval packet).

After an upload, also give the Shorts URL, the schedule in IST, and when the 48 h retro is due.

## Rules the Conductor enforces

- **Scheduling means YouTube scheduled publishing.** When the owner asks to schedule a Short, it is uploaded private with `publishAt`, and YouTube makes it public automatically at that time. `hold_for_approval` ("don't publish yet" plus a planned time) pauses at `final_approval`, then schedules at the planned slot. After the slot, `cog-publish verify <id>` confirms it went public.
- **Thumbnail is stage 7, its own stage:** a designed thumbnail (never a video frame) that passes `cog-thumb check` and an independent design review (`cog-thumb review`). QA (8) and publish (9) refuse to pass without it.
- **Defaults:** Claude runs every stage; `topic_pick` is auto; `script_lock` and `final_approval` pause; the story chooses the duration (40–60 s by default); and publishing is a private, scheduled upload.
- **No git writes,** unless the owner asks in the current turn.
- **Zero-AI media.** Never invoke `media-use` or `style-sampling`.
- **Database writes go only through `cog`.**
- Cog is heard, never seen.

## Done when

The run reached its stop point or stage 9 with every contract passing, every gate passed in the database (or waiting on the owner and reported), and the owner has the status report.
