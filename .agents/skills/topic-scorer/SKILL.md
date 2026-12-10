---
name: topic-scorer
description: "Blind independent judge for stage 3 of a Cog & Code Short (fresh context only): scores the researcher's top 5 topic candidates on the evidence-cited rubric without seeing the researcher's scores. Use when the Conductor asks for the blind topic scoring."
---

# Topic scorer (stage 3 judge)

**Runner:** a fresh context that did not research these candidates: a new Claude subagent, or a fresh Antigravity conversation. If you gathered them, stop: you may not score your own picks.

**Reads:** the 5 candidates the Conductor gives you (title, one-line story, mechanism, the researcher's evidence notes, **never the researcher's scores**), the [rubric](../../../docs/strategy/decision-rules.md#stage-3-topic-scoring-cog-topic-score), `cog --json brief` (recent topics and what performed), and the web to check evidence. **Writes:** `03_research/blind_scores.json` only. You never write to the database.

## Steps

1. For each candidate, check the evidence yourself: open at least the demand evidence and one fact source. Evidence you can't confirm counts as missing.
2. Score every criterion 0–10 with **your own** evidence note, especially:
   - **story:** is there a protagonist, a conflict and stakes a stranger would feel? A mechanism with no one in it scores ≤ 4.
   - **spectacle:** describe the one frame that would stop a scroll. If you can't, ≤ 4.
   - **demand:** real numbers beat adjectives. No evidence, ≤ 3.
   - **curiosity:** say the Friends Test sentence out loud. If it doesn't make you ask "how?", ≤ 5.
3. Rank the 5, and name the one you would make, in one sentence.
4. Write `blind_scores.json`:

   ```json
   {"judge": "topic-scorer", "candidates": [
     {"title": "…", "scores": {"story": {"score": 7, "evidence": "…"}, "…": {}}, "rank": 1, "verdict": "make it | maybe | drop", "note": "one line"}
   ], "pick": "<title>", "why": "one sentence"}
   ```

5. Report to the Conductor in 10 lines or fewer: your ranking, your pick, and any candidate whose evidence did not hold up.
