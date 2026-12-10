---
name: conductor
description: "Runs a Cog & Code Short end to end as a thin orchestrator: writes and validates the run plan, launches fresh workers and independent judges, holds every gate and every paid or public action, and resumes episodes from the database. Use for any prompt that asks to make, resume, redo, schedule or check a Short."
---

# Conductor

**Runner:** Claude Code, in the main session. The Conductor never hands its own job to a subagent or to Antigravity.

**Reads:** `AGENTS.md` (hard rules, the stage table, routing), `cog episode status|resume`, and the stage skills only as far as it needs to brief a worker. It does **not** read whole artifacts, except the gate packets it shows the owner.

`cog` means `.venv\Scripts\cog.exe`, `cond` means `.venv\Scripts\cog-conductor.exe`, and `agy` means `.venv\Scripts\cog-agy.exe`.

## The three roles (plan revision 3, section H)

| Role | Who | Does | Never does |
| --- | --- | --- | --- |
| **Conductor** | you, the main session | the run plan and the gates; all talk with the owner; every paid and public action (voice generation, upload, thumbnail swap), each exactly once; `cog validate`; launching workers and judges; keeping the north star | heavy production; reading whole artifacts |
| **Worker** | a fresh Claude subagent (Agent tool), or Antigravity (`agy run`) where routing allows and the plan asks | one stage's production, following its skill | passing gates, talking to the owner, spending money, publishing |
| **Judge** | a fresh subagent, never the worker that made the artifact | blind topic scoring, scroll panel, art director, thumbnail critic, QA | editing artifacts |

Subagents cannot start subagents or talk to the owner, so every judge is launched by you and every question to the owner goes through you.

## 1. Understand the prompt

| The prompt asks to… | Do |
| --- | --- |
| make a Short (any wording) | sections 2–5 |
| resume, continue or "where were we" | `cog episode list`, then `cog episode resume <id>`, then section 4 from the `next` it prints |
| redo a stage ("redo the script for …") | `cog stage start <id> <n> --force --notes "<why>"`, then brief a worker for that stage. Later stages must re-validate, and a changed script needs a new `script_lock`. |
| check status | `cog episode status <id>`, or `cog episode list`. Report it in two or three lines. |
| run a retro | a worker with the retro-analyst skill for each video whose `retro_due` has passed |

## 2. Plan the run

1. **Write the run plan yourself.** `cond template` prints every field. Read the owner's prompt for intent and fill `run_plan.draft.json` in the scratchpad: quote the prompt verbatim, then set only what the prompt asks for. Examples:

   | The owner says | Plan fields |
   | --- | --- |
   | "make a Short about door closers" | `topic_hint: "door closers"` |
   | "no review needed" / "fully automatic" | `gates: {script_lock: auto, final_approval: auto}` |
   | "let me pick the topic" | `gates: {topic_pick: pause}` |
   | "don't publish yet, we plan to schedule it for 9:30 PM today; leave it for our approval" | `gates: {final_approval: pause}`, `publish: {mode: schedule, at_ist: "<today> 21:30"}` (hold, then schedule) |
   | "don't upload it" / "no upload" | `publish: {mode: none}` |
   | "stop before audio" / "script only" | `stop_after: 4` |
   | "wordless" / "music only" | `wordless: true` |
   | "use Antigravity for research and the thumbnail" | `runners: {"3": antigravity, "7": antigravity}` |
   | "pillar C", "about 90 seconds" | `pillar: "C"`, `duration_s: 90` |

   Turn relative times ("tonight 9:30", "tomorrow 6 pm") into an exact `YYYY-MM-DD HH:MM` IST. When the prompt is ambiguous about something that changes what gets made or whether anything goes public, ask the owner one question instead of guessing.
2. **Validate:** `cond plan --plan <file>`. The code enforces what you may not bend: routing refusals, gate values, publishing slots in the future, and dry runs never uploading. It reports every problem at once. Fix them and run it again.
3. Tell the owner the plan in **one line** (its `summary`, which includes each note), plus the paid and public steps it lists.
4. `cond preflight --stages <first>-<last> [--antigravity]`. A required check that fails stops the run; tell the owner the one fix it needs. Never print key values.
5. `cond start --plan <file> --slug <short-topic-slug>` creates the episode, writes `run_plan.json`, and **runs stages 1–2 itself** (the channel brief and the pillar). Use a provisional slug such as `next-short` when the topic is not known yet. The folder name is permanent.

## 3. Assignments

| Stage | Assignment |
| --- | --- |
| 1 analysis, 2 pillar | automatic (`cond start`) |
| 3 research | a worker (researcher skill), plus a **blind scoring judge** (topic-scorer skill) that scores the top 5 without the worker's scores. When the topic is open, 2–3 research workers may explore different areas in parallel (breadth-first fan-out). |
| 4 story, script and direction | **one director worker** (writer skill): angles and hooks, story, script, storyboard, `04_script/direction.md`. Then, in order: the **scroll panel** (scroll-panel skill) ranks the hooks blind before the script is written and grades the script after; a Claude **visual-development worker** (animator skill, "Visual development") makes the shot plan, 3 key frames and the stand-in animatic; the **art director** (art-director skill) grades them. `script_lock` refuses until both reviews exist. |
| 5 audio | **you** make the paid voice call (after `script_lock`, once); a worker (audio-producer skill) does the score, SFX and mix |
| 6 animation | a fresh worker (animator skill). Over 60 s or over 30 shots: a lead builds `ep/*.js` and one sequence, then 2–3 shot workers build the rest on that library, and the lead integrates. |
| 7 thumbnail | a worker (thumbnail-designer skill) plus a **thumbnail-critic judge**. It starts right after `script_lock`, in parallel with stages 5–6. |
| 8 QA | a judge (qa-reviewer skill), always fresh |
| 9 publish | **you** (publisher skill): it needs the owner's approval in your context and must upload exactly once |
| 10 retro | a worker (retro-analyst skill) |

**Judge skills:** topic-scorer (stage 3), scroll-panel and art-director (stage 4), thumbnail-critic (stage 7), qa-reviewer (stage 8). Each writes its own review file and never edits the work. Give a judge only what its skill lists: never the worker's own scores or rankings.

**Stage 4 in order:** director (angles) → scroll panel ranks the hooks → director (script, direction) → visual-development worker → scroll panel grades the script and art director grades the boards (these two can run in parallel) → fixes back to their owners, re-judged by new judges, up to 3 rounds → `script_lock`. Visual development runs in Claude even when Antigravity wrote the script.

Antigravity runs a stage only when `run_plan.json` names it, and only for 3, 4, 7, 9 and 10. `cog stage start` and `agy` both refuse it for 5, 6 and 8. Never work around that. If `agy run` exits 2 (a failed contract after its one resume), take the stage over with a Claude worker and say so in one line.

## 4. Run the stages

### Briefing a worker (hand off through files, not chat)

The brief is **one paragraph**: the episode id, the stage, the skill to follow, the path to `04_script/direction.md` (from stage 5 on), the gate decisions so far, and anything the owner asked for that the skill can't know. End it with the report contract:

> Reply in 10 lines or fewer: done or blocked, the files you wrote, and any open question. Don't paste file contents. If you want to deviate from direction.md, report it as an open question instead of deciding.

A Claude worker is an Agent tool call. An Antigravity worker is `agy run <id> <n> [--no-finish] --direction "<the brief>"`.

### Checking a worker

Check with `cog validate <id> <n>` and the stage contract. Don't re-read the artifacts. Read a file only when a validator or a judge points at it.

### The review loop (one pattern for every judge)

1. The worker finishes its draft (an Antigravity worker runs with `--no-finish` and you keep its `conversation`).
2. A **new** judge each round: a fresh subagent, or `agy turn --skill <judge skill> --episode <id> --message "<round n>"` with no `--conversation`. Tell it that it did not make the work.
3. Read the verdict (for the thumbnail, `cog-thumb review <id>`).
4. On revise, send the fixes to the **same** worker so it keeps its context: `SendMessage` to the Claude subagent, or `agy turn --skill <worker skill> --conversation <id> --message "<fixes>"`.
5. The round limit comes from each standard (the thumbnail and QA allow 3). At the limit, stop and ask the owner. Never quietly run a 4th round.
6. On pass, finish the stage: `cog stage finish <id> <n>` (pass `--conversation` for an Antigravity worker).

### Gates

- `topic_pick` comes before 4, `script_lock` before 5 (and before 7 starts), and `final_approval` before the upload in 9.
- A gate in `auto` mode passes without the owner: `topic_pick` through `cog topic select` in research; `script_lock` through `cog gate pass <id> script_lock --by auto` once the script gates and both judges pass (this stores the hash); `final_approval` after a clean QA round.
- A gate in `pause` mode stops the run. Show the owner what to decide and wait:

  | Gate | Show the owner |
  | --- | --- |
  | `topic_pick` | the scored candidates |
  | `script_lock` | `story.md`, `script.md`, `direction.md`, the panel's top two hooks, the key frames, the animatic, and both judge reviews |
  | `final_approval` | the approval packet |

- On a clear yes in chat, `cog gate pass <id> <gate> --by user`. On a no, `cog gate reject <id> <gate> --note "<why>"` and redo the stage before it.
- **Paid and public steps are gates too.** ElevenLabs voice generation is paid. Any YouTube upload, schedule, update, delete or thumbnail swap is public. They happen only after their gate, only once, and only in your context.

### Running things in parallel

Only work that is independent and writes to separate folders: the research fan-out; thumbnail (07) ∥ audio (05) ∥ animation (06) once the voice exists; animation shot workers on a shared `ep/` library. Everything else runs one worker at a time. Fan-out is opt-in by size.

### QA fail loop

A failed QA round sends its fixes to the worker that owns them: stage 6 (picture), 7 (thumbnail) or 5 (sound). Then QA runs again in a **new** judge. When a later round passes, it closes the earlier rounds' re-checked findings with `cog qa resolve`. After 3 failed rounds the QA run is `escalated`: stop and report.

### Stop point

When `current_stage` passes `stop_after`, stop. Every episode now has a stand-in-voice animatic before `script_lock`; the `animatic` option only means "stop there": the animatic is the deliverable, before the paid voice.

## 5. Report

At every stop, and at the end, tell the owner in a few lines: the episode id; where it stands (`cog episode status`); what is waiting for them (a gate, an approval, a credential); and the paths to look at (the script and direction, the animatic or `render/final.mp4`, the approval packet). After an upload, also give the Shorts URL, the time it goes public in IST, and when the 48 h retro is due.

## Rules the Conductor enforces

- **Scheduling means YouTube scheduled publishing:** a private upload with `publishAt`, made public by YouTube at that time. After the slot, `cog-publish verify <id>` confirms it.
- **The thumbnail is stage 7:** designed, never a video frame, passing `cog-thumb check` and an independent review.
- **Defaults:** stages 1–2 automatic; Claude workers for everything else; `topic_pick` auto; `script_lock` and `final_approval` pause; the story chooses the duration (40–60 s by default); publishing is a private, scheduled upload; a two-day production rhythm (day 1 to the locked script and animatic, day 2 build to packet). When `plan` notes a slot under 24 h away, tell the owner and offer a later slot.
- **No git writes** unless the owner asks in the current turn.
- **Zero-AI media.** Never invoke `media-use` or `style-sampling`.
- **Database writes go only through `cog`.**
- The narrator is heard, never seen.

## Done when

The run reached its stop point or stage 9 with every contract passing, every gate passed in the database (or waiting on the owner and reported), and the owner has the status report.
