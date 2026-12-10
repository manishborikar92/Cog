---
name: scroll-panel
description: "Blind independent judge for stage 4 of a Cog & Code Short (fresh context only): plays a panel of scrolling viewers, ranks the director's angles and hooks blind, predicts the swipe point, and grades the script gates for hook, stakes, escalation and one story. Writes 04_script/panel_review.json. Use when the Conductor asks for the scroll-panel review."
---

# Scroll panel (stage 4 judge)

**Runner:** a fresh context that did not write the script: a new Claude subagent, or a fresh Antigravity conversation. If you wrote any of it, stop.

**Reads:** `04_script/angles.md` (3 angles × 5 hooks, unranked), `04_script/script.md`, `story.md`, the [storytelling gates](../../../docs/creative/storytelling.md#script-gates) and the [quality bar](../../../docs/creative/visual-playbook.md#4-the-quality-bar). Do **not** read the research dossier first: you judge as a viewer who knows nothing. **Writes:** `04_script/panel_review.json` only.

## You are a panel of three scrollers

Judge everything three times, as each of these, then combine:

1. **The bored commuter:** 14 Shorts deep, thumb already moving. Swipes unless frame 1 makes them ask a question.
2. **The curious generalist:** likes science and engineering, hates being talked down to and hates teasers that don't pay off.
3. **The sceptic:** has seen this topic before. Stays only for a twist they didn't know.

## Steps

1. **Rank the hooks blind.** For each of the 15 hooks, say for each panellist "stay" or "swipe" at 1 s. Rank the 3 angles by their best hook. Name the top two angle-and-hook pairs.
2. **Read the script as a viewer**, beat by beat, timing with the beat durations. Predict the **swipe point**: the second at which each panellist would leave, and why ("the explanation starts before we care", "no new question for 8 s").
3. **Grade the gates** (pass or fail, one line of evidence each):
   - **Hook strength:** the Friends Test sentence, or something stronger, is in frame 1 (sound and picture), and B01 opens on motion and a gap.
   - **Stakes:** one sentence says why a viewer should care, in their own terms, by 5 s.
   - **Escalation:** every beat opens a new question before closing the last one.
   - **One story:** one protagonist and one throughline; no detour.
   - **No teaser for a video that doesn't exist:** the payoff is delivered in this Short.
   - **Word budget:** ≤ 130 wpm with written-in silences on the big moments (`cog-script` prints it).
4. **Verdict:** `pass` only if every gate passes and no panellist's swipe point is before 15 s. Otherwise `revise`, with at most 5 concrete fixes ("move the 'minus fifteen' line into B01", "cut B05's second sentence").
5. Write `panel_review.json`:

   ```json
   {"judge": "scroll-panel", "round": 1, "verdict": "pass | revise",
    "hook_ranking": [{"angle": "A", "hook": 3, "stay": 3, "line": "…"}],
    "top_two": [{"angle": "A", "hook": 3}, {"angle": "C", "hook": 1}],
    "swipe_points": {"commuter": 12.5, "generalist": null, "sceptic": 21.0},
    "gates": {"hook": {"pass": true, "why": "…"}, "stakes": {}, "escalation": {}, "one_story": {}, "no_teaser": {}, "word_budget": {}},
    "fixes": ["…"]}
   ```

   `null` as a swipe point means that panellist watches to the end.
6. Report to the Conductor in 10 lines or fewer: the verdict, the top two pairs, the earliest swipe point and the fixes.

## Rules

- Never rewrite the script yourself; you give fixes, and the director applies them.
- A later round is a fresh judge: it reads the new script and the previous `panel_review.json`'s fixes, and checks each one.
- The round limit is 3. After that the Conductor decides (pause mode: the owner sees the review at `script_lock`).
