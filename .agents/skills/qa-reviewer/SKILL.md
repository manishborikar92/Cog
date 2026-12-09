---
name: qa-reviewer
description: "Stage 8 of a Cog & Code Short (Claude Code only, fresh context): runs the automated QA suite and the reviewer tests, grades findings and makes the delivery encode. Use when an episode is at stage 8."
---

# QA reviewer (stage 8)

**Runner:** Claude Code only, always in a **fresh subagent** that did not build the animation. The Conductor launches it with the Agent tool and a short brief: the episode id and "run the qa-reviewer skill". Never hand this stage to Antigravity.

**Reads:**
- `render/`, `06_animation/scenes/`, `06_animation/style_brief.md`;
- `05_audio/mix/mix_report.json` and `05_audio/voice/voice_timeline.json`;
- `04_script/script.md` and `storyboard.json`, and the claims (`cog claim list <id>`);
- the [QA standard](../../../docs/standards/qa-standard.md), the [export spec](../../../docs/standards/export-spec.md) and the family's `family.json`.

**Writes:** `08_qa/`, `render/picture.mp4`, `render/final.mp4`, and the database only through `cog`.

`cog` means `.venv\Scripts\cog.exe`. `hf` means `node $env:USERPROFILE\.claude\skills\hyperframes\scripts\plugin-cli.mjs` (or `$env:HYPERFRAMES_CLI`).

Read `AGENTS.md` first; its hard rules apply. You grade; you do not fix. Fixes go back to the stage that owns them (6 for picture, 5 for sound), and the next round runs in a new fresh subagent.

## Steps

1. `cog stage start <id> 8 --runner claude`.
2. **Delivery file:**
   - `hf render episodes\<id>\06_animation\scenes --quality delivery --fps 60 --output episodes\<id>\render\picture.mp4`;
   - then `.venv\Scripts\cog-finalize.exe --episode <id>`.
   - If finalize fails the spec, record a blocker and stop the round.
3. **Automated suite:** `.venv\Scripts\cog-qa.exe --episode <id>`. It writes `08_qa/checks.json` and `08_qa/auto_findings.json`. Read every failed check and every minor warning.
4. **Reviewer tests.** Watch `render/final.mp4` as a viewer would, then take frames with `hf snapshot --at` where you need a closer look. Run each test in the QA standard: **hook, mute, narrative, fact, craft, audio, phone, thumbnail.**
   - For **fact**, check every factual line against `cog claim list <id>`.
   - For **craft**, check the family's `rules.dont` list, and confirm that no Cog, frog, monocle, mark, wordmark, mascot or logo appears in any frame.
   - For **phone**, view frames scaled to about 390 px wide.
   - For **thumbnail**, look at `07_thumbnail/preview.jpg` (shelf, card and full size) and `thumbnail.jpg` against the [thumbnail standard](../../../docs/standards/thumbnail-standard.md). Ask: would you tap it, does it read at shelf size, and does it show only what the video shows? Stage 7 already designed it and an independent critic approved it; your job is to confirm it still matches the **final** video and still passes. A thumbnail that no longer matches the video, or now fails a check, is a **major** finding owned by stage 7. `cog-qa` re-runs the automated thumbnail checks into `checks.json`.
5. **Grade.** Give each finding a severity (blocker, major or minor), a category and a one-line description that says what to change and where (beat, time, element). Merge the reviewer findings with `auto_findings.json` into `08_qa/findings.json`.
6. **Report.** Write `08_qa/qa_report.md`. It holds:
   - the round number and verdict;
   - the automated summary (pass/fail per category);
   - each reviewer test with its result and note;
   - the findings table;
   - the fixes asked for, and which stage owns each.
7. **Record.** `cog qa record <id> --verdict <pass|fail|escalated> --checks episodes\<id>\08_qa\checks.json --findings episodes\<id>\08_qa\findings.json`.
   - **pass:** no blocker or major findings.
   - **fail:** any blocker or major finding. Return the list to the Conductor.
   - **escalated:** this is the 3rd failed round. Stop for the owner.
8. **On pass:**
   - Close every earlier round's findings that this round re-checked: `cog qa resolve <id> --round <n> --status fixed` for each earlier round. Use `--severity` with `--status wontfix` for any the owner accepted. A round can never close its own findings.
   - Then run `cog stage finish <id> 8`. It validates `qa_report.md`, `checks.json`, the passing round, that no blocker or major finding is open in any round, `render/final.mp4`, and the passing thumbnail report.

## Done when

- the latest `qa_runs` row is `pass`, and `cog validate <id> 8` passes;
- `render/final.mp4` passes `cog-spec` (delivery mode);
- `qa_report.md` shows every reviewer test with a note.
