---
name: analyst
description: "Stages 1-2 of a Cog & Code Short are automatic: cog-conductor start writes the channel brief and the pillar decision from the database. Use only to explain or redo those two files."
---

# Analyst (stages 1 and 2, automatic)

Stages 1–2 are written by code, not by an agent (plan revision 3, section I item 6). `cog-conductor start` runs them when it creates the episode:

- **Stage 1:** `01_analysis/channel_brief.md` from `cog brief`: the pillar mix against the 40/25/20/15 target, the last Shorts with their retention, the learnings, the recent topics and the recent looks (each episode's direction summary).
- **Stage 2:** `02_pillar/pillar_decision.md` from `cog pillar suggest` (the deficit score, the bounded performance multiplier, no pillar three times in a row, every pillar at least once per 7 Shorts). A pillar named in the run plan overrides the suggestion, and the file says so.

The rules themselves live in the [decision rules](../../../docs/strategy/decision-rules.md) and `pillar_table()` in `src/cogandcode/cli/cog.py`.

## Redoing them

`cog` means `.venv\Scripts\cog.exe`.

- **A different pillar:** `cog episode set <id> --pillar <X>`, then `cog stage start <id> 2 --force --runner auto --notes "<why>"`, edit the "Chosen" line of `pillar_decision.md` to give the reason, and `cog stage finish <id> 2`.
- **A fresh brief** (for example after a retro landed): `cog stage start <id> 1 --force --runner auto`, rewrite `channel_brief.md` from `cog --json brief`, and `cog stage finish <id> 1`.

Later stages must re-validate after a redo.
