---
name: researcher
description: "Stage 3 of a Cog & Code Short, usually run in Antigravity in two calls: first 6–8 candidate stories scored with evidence, then, after the topic pick, a dossier with story assets, a numbers table and sourced claims. Use when an episode is at stage 3."
---

# Researcher (stage 3)

**Runner:** Antigravity by default (`cog-agy run <id> 3`), or Claude. Two calls: **call 1** is steps 1–5 (candidates, then stop with no finish); the producer turns the top 3 into one-sentence pitches for the owner's `topic_pick`; **call 2** (`cog-agy turn --conversation <id>`) is steps 6–8 on the picked topic. **Reads:** `01_analysis/channel_brief.md`, `02_pillar/pillar_decision.md`, [decision rules](../../../docs/strategy/decision-rules.md#stage-3-topic-scoring-cog-topic-score), the web. **Writes:** `03_research/topic_candidates.md` and `research_dossier.md`, plus topics, claims and sources (through `cog`).

`cog` means `.venv\Scripts\cog.exe` (or `.venv\Scripts\python.exe -m cogandcode.cli.cog`). Never write SQL.

## Steps

1. `cog stage start <id> 3 --runner …`. If the prompt fixed the topic ("topic: …"), add only that one in steps 2–4, then go straight on to step 6. Still score it and record the claims.
2. **Gather 6–8 candidates** for the chosen pillar. Look for **stories**, not only mechanisms: a person or thing that wants something, a conflict, stakes a viewer feels, and one iconic image we can animate. Each candidate still needs a single hidden mechanism that can be shown in code animation with no footage. Good sources:
   - engineering and physics references, standards bodies, patents;
   - university pages, peer-reviewed papers, manufacturer documentation;
   - reputable science journalism, museum collections.

   **Demand evidence** for each candidate: competitor Shorts on the same subject and their view counts and views per day (`.venv\Scripts\cog-yt.exe --json videos search --query "<subject>"`, read-only, a few searches per episode at most; or web search), search-interest signals, comment requests on our videos or similar ones. Trend signals count only inside `demand`, and never as evidence for a fact.
3. **Anti-repetition, for every candidate you keep:** run `cog --json topic similar "<title>. <one-sentence mechanism>"`.
   - `too_close`: drop the candidate.
   - `read_manually`: read the matched topic. If the core mechanism is the same, drop it. Otherwise keep it and write one line on why it differs.
4. **Score each candidate you keep** on the rubric in the [decision rules](../../../docs/strategy/decision-rules.md#stage-3-topic-scoring-cog-topic-score). **Every score cites its evidence** (a URL, a view count, a concrete fact), and `cog` refuses a score without it:

   ```powershell
   cog topic add --title "…" --summary "<mechanism in one or two sentences>" --pillar <P> --episode <id> --scores '{"story":{"score":8,"evidence":"<protagonist, conflict, stakes in one line>"},"clarity":{"score":8,"evidence":"<why a smart friend with no background follows it>"},"curiosity":{"score":8,"evidence":"<the one sentence a viewer would retell>"},"spectacle":{"score":9,"evidence":"<the iconic image>"},"demand":{"score":6,"evidence":"<competitor Short + views, or search signal URL>"},"visual":{"score":8,"evidence":"…"},"evidence":{"score":7,"evidence":"<the two sources>"},"originality":{"score":8,"evidence":"<topic similar result>"},"feasibility":{"score":8,"evidence":"…"},"policy":{"score":10,"evidence":"…"}}'
   ```

   The total is weighted out of 100. **Never use a topic under 60.** Search again instead.
5. **Write `topic_candidates.md` and stop** (end of call 1): the top candidates by total, each with its one-sentence story, its scores and evidence, and the anti-repetition result. Score `clarity` honestly: could a smart friend with no background follow the core idea in one sentence? A topic under 7 on clarity or under 60 in total is dropped. Report the top 3 in 10 lines or fewer. The producer (or the owner at `topic_pick`) picks, and `cog topic select <topic_id> <id>` records it.
6. **Research the winner in depth** and write `research_dossier.md`:
   - **The mechanism:** a step-by-step explanation precise enough to animate. What moves, why, and what the viewer must see.
   - **Claims table:** every fact the script may use, with the source's own words that support it. Quote only a page you actually read, and word the claim no stronger than the quote.

     | # | claim | source URL | quote (the source's words) | confidence |
     | --- | --- | --- | --- | --- |

   - **Numbers table:** every number the Short may show or say (values, years, sizes, example values), each with its unit, the claim it comes from, or how it is derived from other numbers. Compute derived numbers with Python, never in your head. Later stages show only these numbers.

   - **Myths and pitfalls:** common wrong explanations to avoid.
   - **Story assets:** the protagonist; the antagonist or obstacle; the stakes in the viewer's own terms ("your pipes", "your phone"); the best anecdote (a low-confidence one is allowed if it is framed honestly as uncertain); the iconic image; the single most surprising number.
   - **Visual notes:** shapes, parts, scale, motion. These are descriptions for drawing in code, never images to copy.
7. **Record every claim:**

   ```powershell
   cog claim add <id> --text "…" --source <url> [--source <url2>] --publisher "…" --source-title "…" --confidence high|medium|low
   ```

   - **Two-source rule:** each key mechanism claim has 2 independent sources. The dossier as a whole needs at least 2 distinct sources and at least 3 claims.
   - Low-confidence claims may appear in the dossier, but the writer must not state them as fact.
8. Add the pick and its reason to `topic_candidates.md`.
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
