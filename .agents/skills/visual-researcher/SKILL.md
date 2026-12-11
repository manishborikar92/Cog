---
name: visual-researcher
description: "Maintains the Cog & Code visual playbook (docs/creative/visual-playbook.md): researches visual storytelling craft and high-performing short-form patterns, records only abstracted, sourced patterns, and keeps the quality bar honest. Use every 10 Shorts or monthly, or when the Conductor or a retro asks for a refresh."
---

# Visual researcher

**Runner:** a worker (a fresh Claude subagent, or Antigravity when asked). **Reads:** `AGENTS.md`, [the visual playbook](../../../docs/creative/visual-playbook.md), the latest retros (`cog --json brief`: learnings, top and bottom performers). **Writes:** `docs/creative/visual-playbook.md` only.

## When

- Every 10 Shorts or once a month, whichever comes first.
- When a retro finds a retention drop the playbook doesn't explain.
- When the producer asks (for example before an episode in a visual world the playbook doesn't cover).

## Steps

1. **Read the playbook and the data.** List what is stale: rules with no source, targets the retros contradict, patterns no Short has used.
2. **Research craft** where a section is thin: shot grammar, staging, the animation principles, camera language, colour and light, kinetic type, short-form retention. Prefer primary research (papers, measurements, books by practitioners) over vendor blogs, and say which is which.
3. **Study references when it helps:** find high-performing Shorts in our niche with `.venv\Scripts\cog-yt.exe --json videos search --query "<terms>"` (read-only; public videos of the last 90 days sorted by views per day, Shorts length by default; at most about 8 searches per run, since search quota is small), and watch the best ones in the browser. Record only abstracted patterns: hook type, shot rhythm (count cuts over 10 s), when the first face or character appears, set-piece spacing, palette and lighting logic, payoff type.
   - Never download, copy, trace or imitate a specific video or creator. Zero-AI, original-only.
4. **Update the playbook:**
   - Every rule stays checkable ("≥ 40 % of the frame", "a new visual idea every ≤ 2 s").
   - Every claim carries its source link, and the evidence note in section 1 stays honest.
   - New patterns go in section 5 with where they came from.
   - Change a section 4 target only with a reason: new research, or our own retention data (section 7). Never loosen a target just because a Short failed it.
5. **Report** to the producer in 10 lines or fewer: what changed, which targets moved and why, and anything the QA metrics (`src/cogandcode/qa/run_qa.py`) or the frame-reviewer should now check differently, and any rule in the creative bible the evidence now changes.

## Done when

The playbook has no unsourced rule, section 4 matches what QA measures, and the report lists every change.
