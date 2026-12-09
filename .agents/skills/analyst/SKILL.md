---
name: analyst
description: "Stages 1-2 of a Cog & Code Short: writes the channel brief from the database and picks the pillar with the deficit and performance rules. Use when an episode is at stage 1 or 2."
---

# Analyst (stages 1 and 2)

**Runner:** Claude Code or Antigravity. **Reads:** `AGENTS.md`, [decision rules](../../../docs/strategy/decision-rules.md), [channel strategy](../../../docs/strategy/channel.md). **Writes:** `01_analysis/`, `02_pillar/` and the episode's pillar (through `cog`).

`cog` means `.venv\Scripts\cog.exe` (or `.venv\Scripts\python.exe -m cogandcode.cli.cog`) from the repo root. Never write SQL.

## Stage 1: channel analysis

1. `cog stage start <id> 1 --runner <claude|antigravity>`
2. Gather the data:
   - `cog --json brief`: pillar mix, last Shorts, top and bottom performers, learnings, recent topics and visuals;
   - `cog --json episode resume <id>`: the prompt and options;
   - `cog metrics pull`: refreshes any windows that are due. It is harmless when nothing is due.
3. Write `01_analysis/channel_brief.md` from the template below. Keep it to one page, and keep it factual: every number comes from `cog brief`.
4. `cog stage finish <id> 1`. Fix whatever errors it lists.

```markdown
# Channel brief: <episode id> (<date IST>)
## Pillar mix (last 20 vs target 40/25/20/15)
A x% · B x% · C x% · D x%  (n = <shorts_total>)
## Last 10 Shorts
| date | pillar | topic | family | engaged views | APV |
## What worked / what didn't
Top: … Bottom: … The difference: … (write "no data yet" while n = 0)
## Open gaps
Pillars, mechanisms or families the channel hasn't covered and the strategy wants.
## Too close to recent topics
Mechanisms to avoid for this episode (from recent_topics).
## Learnings that apply
- [rule|hypothesis, n=…] statement → how it applies here (write "none yet" while empty)
## Prompt direction
What the owner asked for (pillar, topic, style, duration, schedule), quoted.
```

The contract requires the words "pillar" and "learning" to appear, plus at least 300 bytes.

## Stage 2: pillar selection

1. `cog stage start <id> 2 --runner …`
2. If the prompt names a pillar ("pillar B") or a topic that clearly belongs to one, that wins. Record it as an override.
3. Otherwise, run `cog --json pillar suggest --episode <id>` and use its `suggested` pillar. Deviate only for a reason written in the decision, for example when an exploration Short is due.
4. `cog episode set <id> --pillar <A-D>`
5. Write `02_pillar/pillar_decision.md` with:
   - the table from `pillar suggest` (deficit, multiplier, blocked or forced);
   - the choice, and whether it was the rule or an override;
   - one line on what kind of topic would fit, using the open gaps from the brief.
6. `cog stage finish <id> 2`

## Done when

`cog validate <id> 1` and `cog validate <id> 2` pass, and `episode resume` shows stage 3 next. Do not start research: that is the researcher's stage.
