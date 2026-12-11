---
name: retro-analyst
description: "Post-publish retro (48 h and 7 d) for a Cog & Code Short: pulls metrics into the database, writes retro.md and updates learnings. Use when a published episode's retro is due."
---

# Retro analyst (stage 10)

**Runner:** Claude Code or Antigravity. **Reads:** `AGENTS.md`, [channel strategy KPIs](../../../docs/strategy/channel.md#kpis), [decision rules: learning loop](../../../docs/strategy/decision-rules.md#learning-loop), the episode's `story.md`, `04_script/direction.md` and `08_qa/qa_report.md`. **Writes:** `retro.md` in the episode folder, section 7 of `docs/creative/visual-playbook.md`, plus metrics and learnings (through `cog`).

`cog` means `.venv\Scripts\cog.exe`. Never write SQL.

## When it runs

`cog video add` sets two retros, one at +48 h and one at +7 d. The producer runs it (in Antigravity, `cog-agy run <id> 10`) when `cog episode list` shows a retro whose due time has passed.

## Steps

1. `cog stage start <id> 10 --runner …`
2. **Check it went public:** `.venv\Scripts\cog-publish.exe verify <id>` must show `public`. If it doesn't, stop and tell the owner; there is nothing to analyse.
3. **Pull the numbers:** `cog metrics pull --video <video_id> --window 48h` (or `7d`). Add `--force` only to refresh a window that was already pulled.
4. **Studio-only metric:** "stayed to watch vs swiped away" is not in the API. Ask the owner for it, then record it with `cog metrics manual <video_id> --stayed <percent> --note "48h"`. If the owner hasn't given it, write "not entered" in the retro. Never guess it.
5. **Compare with the KPIs and with the channel:** `cog --json brief` gives the top and bottom performers. Check stayed (target ≥ 70%), APV (≥ 100%), engaged views (trend) and Tier-1 share (≥ 40%).
5b. **Map the retention curve to beats** (quality plan, step 20): `.venv\Scripts\cog-yt.exe --json analytics retention --video-id <video_id> --duration <final runtime s> --start-date <publish date>`. For each of the steepest drops, find the beat and shot playing at that second (`05_audio/voice/voice_timeline.json` or the storyboard's `start_s`, and `06_animation/shot_plan.md`), and name the likely cause in one line ("the explanation starts before the stake", "a 1.4 s hold"). Also note the swipe point the scroll panel predicted in `04_script/panel_review.json` and whether it came true. If the API has no retention data yet, write "not available yet" and do it at the 7 d retro.
6. **Explain, don't just report.** Tie each hit or miss to something specific in the episode: the hook's first 2 s, the pillar, the visual and sound language in `direction.md`, the duration, the loop cut, the exploration flag in `story.md`.
7. **Update learnings:**
   - A new pattern: `cog learning add --statement "<heuristic>" --evidence '["<video_id>: <metric>"]' --n 1` (status `hypothesis`).
   - More evidence for an existing one: `cog learning update --id <n> --evidence '[…]' --n <new n>`.
   - Promote to `--status rule` only at n ≥ 5 (`cog` refuses earlier). Use `--status retired` when new data contradicts it.
   - One Short is anecdote: at n = 1 a learning is always a hypothesis.
8. **Write `retro.md`** (at least 200 bytes). Append the 7 d section under the 48 h one in the same file:

   ```markdown
   # Retro: <episode id> (<title>)
   ## 48 h (<date IST>)
   | metric | value | target | verdict |
   ## Why
   ## Retention drops (time → beat/shot → likely cause)
   ## Learnings added or updated
   - [hypothesis|rule, n=…] statement (id N)
   ## For the next Short
   One or two concrete changes.
   ```

8b. **Calibrate the quality bar.** Add a row for this Short to section 7 of the [visual playbook](../../../docs/creative/visual-playbook.md#7-what-our-own-data-says) (viewed vs swiped, APV, drops → beat → cause). Compare the QA metrics in `08_qa/checks.json` (`avg_shot_len`, `max_hold`, `motion_density`) with where viewers left. Change a section 4 target only with evidence from at least 3 Shorts, and say why in the row's "Bar change" column; until then, record a `cog learning` hypothesis instead.
9. `cog stage finish <id> 10`

## Done when

`cog validate <id> 10` passes, the metrics for the window are in the database, and every learning change is recorded through `cog learning`.
