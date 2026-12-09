---
name: researcher
description: "Stage 3 of a Cog & Code Short: gathers and scores topic candidates with the 7-criterion rubric, checks anti-repetition, selects the topic and records sourced claims. Use when an episode is at stage 3."
---

# Researcher (stage 3)

**Runner:** Claude Code or Antigravity. **Reads:** `01_analysis/channel_brief.md`, `02_pillar/pillar_decision.md`, [decision rules](../../../docs/strategy/decision-rules.md#stage-3-topic-scoring-cog-topic-score), the web. **Writes:** `03_research/topic_candidates.md` and `research_dossier.md`, plus topics, claims and sources (through `cog`).

`cog` means `.venv\Scripts\cog.exe` (or `.venv\Scripts\python.exe -m cogandcode.cli.cog`). Never write SQL.

## Steps

1. `cog stage start <id> 3 --runner …`. If the prompt fixed the topic ("topic: …"), skip to step 5 with that topic. Still score it and record the claims.
2. **Gather 8–12 candidates** for the chosen pillar. Each one must have a single hidden mechanism that can be shown in 2.5D code animation with no footage. Good sources:
   - engineering and physics references, standards bodies, patents;
   - university pages, peer-reviewed papers, manufacturer documentation;
   - reputable science journalism, museum collections.

   Use trend signals (news, anniversaries, seasonal hooks) for freshness only, never as evidence.
3. **Anti-repetition, for every candidate you keep:** run `cog --json topic similar "<title>. <one-sentence mechanism>"`.
   - `too_close`: drop the candidate.
   - `read_manually`: read the matched topic. If the core mechanism is the same, drop it. Otherwise keep it and write one line on why it differs.
4. **Score the top 3–5.** For each:

   ```powershell
   cog topic add --title "…" --summary "<mechanism in one or two sentences>" --pillar <P> --episode <id> --scores '{"curiosity":8,"visual":9,"evidence":7,"freshness":5,"originality":8,"feasibility":8,"policy":10}'
   ```

   The total is weighted out of 100. **Never use a topic under 60.** Search again instead.
5. **Pick:**
   - If `topic_pick` is in pause mode (the prompt said "show me the topics"), write `topic_candidates.md`, finish the stage as far as the contract allows, and stop for the owner. The Conductor reports the top 3.
   - Otherwise pick the best total, breaking ties on curiosity, then visual. Run `cog topic select <topic_id> <id>`. It refuses `too_close` matches, and it auto-passes `topic_pick` in auto mode.
6. **Research the winner in depth** and write `research_dossier.md`:
   - **The mechanism:** a step-by-step explanation precise enough to animate. What moves, why, and what the viewer must see.
   - **Numbers:** real values with units, and sources for each.
   - **Claims table:** every fact the script may use.

     | # | claim | source URL | confidence |
     | --- | --- | --- | --- |

   - **Myths and pitfalls:** common wrong explanations to avoid.
   - **Visual notes:** shapes, parts, scale, motion. These are descriptions for drawing in code, never images to copy.
7. **Record every claim:**

   ```powershell
   cog claim add <id> --text "…" --source <url> [--source <url2>] --publisher "…" --source-title "…" --confidence high|medium|low
   ```

   - **Two-source rule:** each key mechanism claim has 2 independent sources. The dossier as a whole needs at least 2 distinct sources and at least 3 claims.
   - Low-confidence claims may appear in the dossier, but the writer must not state them as fact.
8. Write `topic_candidates.md`: the top 3 with their scores, the anti-repetition results, and the pick with its reason.
9. `cog stage finish <id> 3`

## Quality bar

- **Sources:** never invent a URL, title or number. If you can't confirm something, write "unverified" and leave it out of the claims.
- **Policy:**
  - no medical, legal or financial advice;
  - no real-person likeness (historical figures appear only as stylised archetypes);
  - nothing about recent tragedies.
- **Mechanism-first:** if you can't explain the mechanism in 3 steps, the topic isn't ready.

## Done when

`cog validate <id> 3` passes. That needs both files, a selected topic, ≥ 3 claims each with a source, and ≥ 2 distinct sources.
