---
name: retro-analyst
description: "Post-publish retro (48 h and 7 d) for a Cog & Code Short: pulls metrics into the database, maps the retention curve to scenes and transitions, records the A/B arms and the budget, writes retro.md and updates learnings. Use when a published episode's retro is due."
---

# Retro analyst (stage 10)

**Runner:** Claude Code or Antigravity. **Reads:** `AGENTS.md`, [channel strategy KPIs](../../../docs/strategy/channel.md#kpis), [decision rules: learning loop](../../../docs/strategy/decision-rules.md#learning-loop), the episode's `story.md` (its scenes and A/B arms), `04_script/direction.md`, `04_script/scene_plan.json`, `08_qa/qa_report.md` and the `usage` line of `notes.md`. **Writes:** `retro.md` in the episode folder, section 7 of `docs/creative/visual-playbook.md`, plus metrics and learnings (through `cog`).

`cog` means `.venv\Scripts\cog.exe`. Never write SQL.

## When it runs

`cog video add` sets two retros, one at +48 h and one at +7 d. The producer runs it (in Antigravity, `cog-agy run <id> 10`) when `cog episode list` shows a retro whose due time has passed.

## Steps

1. `cog stage start <id> 10 --runner …`
2. **Check it went public:** `.venv\Scripts\cog-publish.exe verify <id>` must show `public`. If it doesn't, stop and tell the owner; there is nothing to analyse.
3. **Pull the numbers:** `cog metrics pull --video <video_id> --window 48h` (or `7d`). Add `--force` only to refresh a window that was already pulled.
4. **Studio-only metric:** "stayed to watch vs swiped away" is not in the API. Ask the owner for it, then record it with `cog metrics manual <video_id> --stayed <percent> --note "48h"`. If the owner hasn't given it, write "not entered" in the retro. Never guess it.
5. **Compare with the KPIs and with the channel:** `cog --json brief` gives the top and bottom performers. Check stayed (target ≥ 70%), APV (≥ 100%), engaged views (trend) and Tier-1 share (≥ 40%).
5b. **Map the retention curve to scenes:** `.venv\Scripts\cog-yt.exe --json analytics retention --video-id <video_id> --duration <final runtime s> --start-date <publish date>`. For each of the steepest drops, find what was playing at that second: the scene, the beat, the camera key and any transition (`04_script/scene_plan.json`, retimed to the real voice; if the episode has no scene plan, `05_audio/voice/voice_timeline.json` and `06_animation/shot_plan.md`). Name the likely cause in one line ("the explanation starts before the stake", "the dissolve into S3", "a 5 s hold on the map"). Check whether drops cluster at transitions or at the turn. If the API has no retention data yet, write "not available yet" and do it at the 7 d retro.
6. **Explain, don't just report.** Tie each hit or miss to something specific in the episode: the hook's first 2 s, the pillar, the scenes and transitions, the signature move, the acting beats, the light change, the sound, the duration, the loop seam.
6b. **The A/B arms.** Record the episode's arms from `story.md` (pace `current|fast`, captions `house|short`) with its stayed %, APV and engaged views, as evidence on the two A/B learnings (`cog learning update`). A winner becomes a rule only at n ≥ 5 per arm.
6c. **Budget.** Copy the `usage` line from `notes.md` (ElevenLabs credits, Antigravity calls, agent tokens, render minutes, producer hours) and compare it with the [budget bar](../../../docs/architecture.md#3-quality-bars-each-one-is-measured).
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
   ## Retention drops (time → scene, beat, camera key or transition → likely cause)
   ## Learnings added or updated
   - [hypothesis|rule, n=…] statement (id N)
   ## A/B arms   pace … · captions … → stayed, APV
   ## Budget      credits, calls, tokens, render minutes, hours vs the budget bar
   ## For the next Short and the library
   One or two concrete changes.
   ```

8b. **Calibrate the quality bar.** Add a row for this Short to section 7 of the [visual playbook](../../../docs/creative/visual-playbook.md#7-what-our-own-data-says) (viewed vs swiped, APV, drops → scene → cause). Compare the motion report (`08_qa/motion.json`: framing changes a minute, median speed, stills, cuts) and `08_qa/checks.json` with where viewers left. A measured bar ([architecture](../../../docs/architecture.md#3-quality-bars-each-one-is-measured)) changes only with evidence from at least 3 Shorts, recorded in the row's "Bar change" column; until then, record a `cog learning` hypothesis instead. A pattern in what holds viewers (a transition, an acting preset, a camera preset) is noted for the studio library in `retro.md`.
9. `cog stage finish <id> 10`

## Done when

`cog validate <id> 10` passes, the metrics for the window are in the database, and every learning change is recorded through `cog learning`.
