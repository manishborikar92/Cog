---
name: qa-reviewer
description: "Stage 8 of a Cog & Code Short (Claude Code only, fresh context): runs the automated QA suite and the reviewer tests, grades findings and makes the delivery encode. Use when an episode is at stage 8."
---

# QA reviewer (stage 8)

**Runner:** Claude Code only, always in a **fresh subagent** that did not build the animation. The Conductor launches it with the Agent tool and a short brief: the episode id and "run the qa-reviewer skill". Never hand this stage to Antigravity.

**Reads:**
- `render/`, `06_animation/scenes/`, `06_animation/shot_plan.md` and `04_script/direction.md` (what the episode promised), **but only after the blind hook test in step 3**;
- `05_audio/mix/mix_report.json` and `05_audio/voice/voice_timeline.json`;
- `04_script/script.md` and `storyboard.json`, and the claims (`cog claim list <id>`);
- the [QA standard](../../../docs/standards/qa-standard.md) (its engagement section is part of every round), the [export spec](../../../docs/standards/export-spec.md), and the quality bar in the [visual playbook](../../../docs/creative/visual-playbook.md#4-the-quality-bar).

**Writes:** `08_qa/`, `render/picture.mp4`, `render/final.mp4`, and the database only through `cog`.

`cog` means `.venv\Scripts\cog.exe`. `hf` means `node $env:USERPROFILE\.claude\skills\hyperframes\scripts\plugin-cli.mjs` (or `$env:HYPERFRAMES_CLI`).

Read `AGENTS.md` first; its hard rules apply. You grade excellence, not only correctness: a correct but basic Short fails on the engagement tests. You grade; you do not fix. Fixes go back to the stage that owns them (6 for picture, 5 for sound), and the next round runs in a new fresh subagent.

## Steps

1. `cog stage start <id> 8 --runner claude`.
2. **Delivery file:**
   - `hf render episodes\<id>\06_animation\scenes --quality delivery --fps 60 --output episodes\<id>\render\picture.mp4`;
   - then `.venv\Scripts\cog-finalize.exe --episode <id>`.
   - If finalize fails the spec, record a blocker and stop the round.
3. **Blind hook test (before you open `script.md`, `story.md`, `storyboard.json` or `direction.md`).** You judge the first second as a stranger would.
   - Make the strip: `ffmpeg -v error -y -t 1.2 -i episodes\<id>\render\final.mp4 -vf "fps=4,scale=390:-1,tile=5x1" -frames:v 1 episodes\<id>\08_qa\hook_strip.png` (frames at 0, 0.25, 0.5, 0.75 and 1.0 s, at phone width). Look at it, and at frames up to 2 s if you need them; the captions carry what is said. Nothing else yet.
   - Answer "would you swipe at 1 s?" in one line, and write it down now (it goes into `qa_report.md` unchanged). Pass only if frame 1 already shows something in motion that raises a question you want answered. A statement over an abstract object, a slow build or an empty frame is a **major** finding (category `engagement`, owned by stage 4 if the idea is weak, stage 6 if the picture is).
4. **Automated suite:** `.venv\Scripts\cog-qa.exe --episode <id>`. It writes `08_qa/checks.json` and `08_qa/auto_findings.json`. Read every failed check and every minor warning.
   - Read the **engagement** checks and the `motion` block in `checks.json`: `avg_shot_len` (with the longest shot), `max_hold` (every hold with its time), `motion_density` and `sfx_visual_sync` (the SFX table: each hit and the offset of its visual impact, or none). Each failure is major; turn it into a fix at a time ("B05 18.2–28.1 s is one 10 s shot: cut it into 3–5 shots").
   - Spot-check two or three of the listed holds and SFX misses by eye (`hf snapshot --at` or the video). If a metric is plainly wrong for this picture, keep the finding, say why in `qa_report.md`, and leave the waiver to the owner; never relax a threshold yourself.
5. **Engagement tests** (now read the script and `direction.md`). Run the rest of the engagement section of the QA standard:
   - **stakes clarity:** by about 5 s, can you say who or what is at risk and why it matters?
   - **visual variety:** does a composition repeat as the default shot? Do shot sizes, angles and set pieces follow the energy curve in `direction.md`?
   - **motion standard:** every shot has primary, secondary and camera motion; every SFX hit has a visual impact (squash, shake, flash or cut); no hold over 1.0 s.
6. **Reviewer tests.** Watch `render/final.mp4` as a viewer would, then take frames with `hf snapshot --at` where you need a closer look. Run each test in the QA standard: **hook, mute, narrative, fact, craft, audio, phone, thumbnail.**
   - For **fact**, check every factual line against `cog claim list <id>`.
   - For **craft**, check the picture against `direction.md` and the shot plan, and confirm that no frog, monocle, mark, wordmark, mascot or logo appears in any frame.
   - For **phone**, view frames scaled to about 390 px wide.
   - For **thumbnail**, look at `07_thumbnail/preview.jpg` (shelf, card and full size) and `thumbnail.jpg` against the [thumbnail standard](../../../docs/standards/thumbnail-standard.md). Ask: would you tap it, does it read at shelf size, and does it show only what the video shows? Stage 7 already designed it and an independent critic approved it; your job is to confirm it still matches the **final** video and still passes. A thumbnail that no longer matches the video, or now fails a check, is a **major** finding owned by stage 7. `cog-qa` re-runs the automated thumbnail checks into `checks.json`.
7. **Grade.** Give each finding a severity (blocker, major or minor), a category and a one-line description that says what to change and where (beat, time, element). Merge the reviewer findings with `auto_findings.json` into `08_qa/findings.json`.
8. **Report.** Write `08_qa/qa_report.md`. It holds:
   - the round number and verdict;
   - the blind hook verdict exactly as you wrote it in step 3;
   - the automated summary (pass/fail per category), with the engagement metrics and their bars;
   - each engagement test with its result and note;
   - each reviewer test with its result and note;
   - the findings table;
   - the fixes asked for, and which stage owns each.
9. **Record.** `cog qa record <id> --verdict <pass|fail|escalated> --checks episodes\<id>\08_qa\checks.json --findings episodes\<id>\08_qa\findings.json`.
   - **pass:** no blocker or major findings.
   - **fail:** any blocker or major finding. Return the list to the Conductor.
   - **escalated:** this is the 3rd failed round. Stop for the owner.
10. **On pass:**
   - Close every earlier round's findings that this round re-checked: `cog qa resolve <id> --round <n> --status fixed` for each earlier round. Use `--severity` with `--status wontfix` for any the owner accepted. A round can never close its own findings.
   - Then run `cog stage finish <id> 8`. It validates `qa_report.md`, `checks.json`, the passing round, that no blocker or major finding is open in any round, `render/final.mp4`, and the passing thumbnail report.

## Done when

- the latest `qa_runs` row is `pass`, and `cog validate <id> 8` passes;
- `render/final.mp4` passes `cog-spec` (delivery mode);
- `qa_report.md` shows the blind hook verdict and every engagement and reviewer test with a note.
