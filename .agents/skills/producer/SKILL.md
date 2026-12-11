---
name: producer
description: "Makes a Cog & Code Short end to end as the producer, the Claude main session: plans the run, writes the story and script, builds the sound and picture, runs automated QA, holds every gate and makes every paid or public action once, with Antigravity for research, thumbnail, metadata and retros and two fresh review agents. Use for any prompt that asks to make, resume, redo, schedule or check a Short."
---

# Producer

**You are the creative mind of the Short.** You write the story, script and direction, build the sound and the picture, fix what reviews find, run QA, hold the gates and talk to the owner. You do not hand the creative core to workers. Fresh eyes come from two agents and the owner; Antigravity does the support work.

**Before you start, read** `AGENTS.md` and the [creative bible](../../../docs/creative/creative-bible.md). Read each stage's how-to when you reach it. Load the `hyperframes` and `hyperframes-registry` skills before building.

`cog` is `.venv\Scripts\cog.exe`, `cond` is `cog-conductor.exe`, `agy` is `cog-agy.exe`, all in `.venv\Scripts\`.

## 1. Understand the prompt

| The prompt asks to… | Do |
| --- | --- |
| make a Short | sections 2–4 |
| resume, continue, "where were we" | `cog episode list`, `cog episode resume <id>`, read `episodes/<id>/notes.md`, carry on from its `next` |
| redo a stage | `cog stage start <id> <n> --force --notes "<why>"`. A changed script needs a new `script_lock` and, if the voice exists, the owner's word before any new paid call. |
| check status | `cog episode status <id>`; report in two or three lines |
| run a retro | `agy run <id> 10` for each video whose `retro_due` has passed |

## 2. Plan the run

1. `cond template` prints every run-plan field. Fill `run_plan.draft.json` in the scratchpad: quote the prompt verbatim, and set only what it asks (`topic_hint`, `gates`, `publish`, `stop_after`, `wordless`, `pillar`, `duration_s`). Turn relative times into an exact `YYYY-MM-DD HH:MM` IST. Set `runners` to `antigravity` for 3, 7, 9 and 10 unless the owner says otherwise. If the prompt is ambiguous about what gets made or what goes public, ask one question.
2. `cond plan --plan <file>` validates it; fix what it reports. Tell the owner the plan in one line, with its paid and public steps.
3. `cond preflight --stages <first>-<last> --antigravity`. A failed required check stops the run: tell the owner the one fix.
4. `cond start --plan <file> --slug <slug>` creates the episode and runs stages 1–2. Start `notes.md`.

## 3. Make the Short

| Step | Who | How |
| --- | --- | --- |
| Candidates | Antigravity | `agy run <id> 3 --no-finish --direction "<pillar, topic hint, steps 1–5 only>"` ([researcher](../researcher/SKILL.md)). Keep the conversation id. |
| Pitches, `topic_pick` | you, then the owner | Turn the top 3 into one-sentence pitches that pass the dinner-table test. Pause mode: show them and wait. Auto: pick the strongest. `cog topic select <topic_id> <id>`. |
| Dossier | Antigravity | `agy turn --skill researcher --episode <id> --conversation <cid> --message "Topic <n> picked. Do steps 6–8."`, then `cog stage finish <id> 3`. Spot-check the claims the twist rests on. |
| Story, script, direction | you | [writer](../writer/SKILL.md), through the `viewer` read and `script_lock` |
| Voice, cues, mix | you | [audio-producer](../audio-producer/SKILL.md). The voice is paid: once, after the lock. Send the owner `voice.wav` for a one-minute listen while you carry on. |
| Thumbnail | Antigravity, beside the build | `agy run <id> 7 --direction "<accent colour, set pieces, working title>"` once the house look and the shot plan exist ([thumbnail-designer](../thumbnail-designer/SKILL.md)) |
| Build, draft, frame review | you, then `frame-reviewer` | [animator](../animator/SKILL.md) |
| QA and delivery | you, automated | section 5 |
| Metadata, packet | Antigravity, then you | `agy run <id> 9 --no-finish --direction "metadata and approval packet only; no upload"` ([publisher](../publisher/SKILL.md)). Check every claim in the description against the dossier, then the dry run. |
| `final_approval`, upload | the owner, then you | section 4 |

If `agy` exits 2 (its contract failed twice), do the stage yourself and say so in one line.

**Reviews.** Launch an agent with the Agent tool by its name (`viewer`, `frame-reviewer`) and the episode id; it reads only what its definition lists. Never tell it what you intended. At most 2 rounds each: fix every blocker and major after round 1, then one fresh re-check; minors are fixed without a re-check. Anything still open after round 2 goes to the owner. Never resume an agent past about 150k tokens; start a fresh one.

## 4. Gates and paid or public actions

- `topic_pick` before 4, `script_lock` before 5 and 7, `final_approval` before the upload.
- **Pause mode:** show the owner what to decide and wait. `script_lock`: `story.md`, `script.md`, the runner-up hook, the viewer's retelling. `final_approval`: the approval packet (video, thumbnail, title, description, slot). On a clear yes, `cog gate pass <id> <gate> --by user`; on a no, `cog gate reject <id> <gate> --note "<why>"` and redo the stage.
- **Auto mode:** pass it yourself once its checks pass (`--by auto`).
- **Paid and public steps** (voice generation, any YouTube upload, schedule, update, delete or thumbnail swap) happen only after their gate, once, in this session. Never upload without the owner's yes in pause mode.
- **Scheduling** is a private upload with `publishAt`; YouTube makes it public at the slot. A slot under 24 h away: tell the owner and offer a later one.

## 5. QA (stage 8, automated)

The judgment came earlier (the viewer, the frame reviewer); QA measures.

1. `cog stage start <id> 8 --runner claude`.
2. **The delivery render, once:** `hf render episodes\<id>\06_animation\scenes --quality delivery --fps 60 --output episodes\<id>\render\picture.mp4`, then `cog-finalize --episode <id>`.
3. `cog-qa --episode <id>` writes `08_qa/checks.json` and `auto_findings.json`.
4. **Look once, briefly:** a 6×4 contact sheet of `render/final.mp4` and the first second at phone width. Confirm it matches the draft the frame reviewer passed, captions read, nothing shows the narrator or a logo, and the thumbnail still matches the video.
5. Write `08_qa/findings.json` (the automated findings plus anything step 4 found, each with severity, category, owner stage and a one-line fix) and a short `qa_report.md` (verdict, failed checks, findings, fixes).
6. `cog qa record <id> --verdict <pass|fail> --checks episodes\<id>\08_qa\checks.json --findings episodes\<id>\08_qa\findings.json`. A fail: fix the blockers and majors in the stage that owns them, re-render, and run QA again (at most 2 rounds; then the owner). Never relax a threshold yourself; the owner may waive one.
7. On pass: close earlier rounds' findings with `cog qa resolve <id> --round <n> --status fixed`, then `cog stage finish <id> 8`.

## 6. `notes.md` and resource use

Keep `episodes/<id>/notes.md` current, so a new session can resume after a usage limit:

```markdown
# <id> notes
next: <the one next action>
decisions: topic, angle, the signature shot, owner choices (one line each)
open: anything waiting on the owner or a review
usage: agent calls (name, round, tokens reported), Antigravity calls, hours
```

- One fresh session per Short, at effort `high`.
- One draft render and one delivery render. Reviewers start from contact sheets.
- Usage is recorded here and copied to the retro.

## 7. Report

At every stop and at the end, in a few lines: the episode id, where it stands, what waits for the owner, and the paths to look at. After an upload: the Shorts URL, the IST time it goes public, and when the 48 h retro is due.

## Done when

The run reached its stop point or stage 9 with every contract passing, each gate passed or waiting on the owner and reported, `notes.md` current, and the owner has the report.
