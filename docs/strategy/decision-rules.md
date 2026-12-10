# Decision rules: pillar, topic, anti-repetition, learning

**Status:** current (plan rev 44). `cogandcode.cli.cog` implements these rules, and `tests/` checks them.
**Related:** [channel strategy](channel.md) · [storytelling](../creative/storytelling.md)

Every creative decision is made against three things:

- the strategy;
- the channel's history (PostgreSQL);
- an evidence-tagged playbook (the `learnings` table).

While the channel has no data, decisions run on strategy and research alone. Performance weighting switches on automatically once data exists.

## Channel memory

| Table or view | Holds | Written by |
| --- | --- | --- |
| `episodes`, `topics`, `episode_visuals` | For every Short: pillar, topic, angle, duration, a direction summary, the key frames' hashes, characters | `cog episode`, `cog topic`, `cog visual` |
| `metric_snapshots` | Views, engaged views, APV, average duration, likes, subscribers gained, at 48 h, 7 d and 28 d | `cog metrics pull` (wraps `cog-yt analytics videos --video-id`) |
| `manual_metrics` | "Stayed to watch vs swiped away", which is Studio only | `cog metrics manual` |
| `learnings` | A heuristic plus its evidence, n and status (`hypothesis`, `rule` or `retired`) | Retro Analyst (`cog learning`) |
| `v_channel_brief` | All of the above, summarised for ideation | read with `cog brief` |

## Stage 2: pillar selection (`cog pillar suggest --episode <id>`)

1. **History:** every committed Short (published, scheduled, or in production with a pillar set), newest first. The episode being planned is excluded. Counting in-production Shorts keeps the 1–2 Short buffer from repeating a pillar.
2. **Deficit:** a pillar's target share (A 0.40, B 0.25, C 0.20, D 0.15) minus its share of the last 20 Shorts.
3. **Performance multiplier:** used only when the pillar has 5 or more Shorts with metrics. It is the pillar's median engaged views divided by the channel median, clamped to **0.7–1.3**.
4. **Score** = (deficit + 0.01) × multiplier.
5. **Run rules:**
   - A pillar used in each of the last 2 Shorts is **blocked**, so no pillar runs 3 times in a row.
   - Once there are 6 or more Shorts, a pillar missing from the last 6 is **forced**, so every pillar appears at least once in any 7.
6. **Override:** the prompt ("pillar B") always wins. Record it in `pillar_decision.md`.

Tested by `tests/integration/test_pillar_rules.py`.

## Stage 3: topic scoring (`cog topic score`)

The Researcher gathers **8–12 candidates**, looking for stories rather than bare mechanisms, and scores the top 5 from 0 to 10 on each criterion. **Every score cites its evidence** (`{"score": n, "evidence": "…"}`; `cog` refuses a bare number). `cog` computes the weighted total out of 100:

| Criterion | Weight | Test | Evidence it cites |
| --- | ---: | --- | --- |
| `story` | 20 | A protagonist (a person, a team, an object with a goal), a conflict and stakes | the one-line story |
| `curiosity` | 15 | Passes the "Wait, what? How?" Friends Test in one sentence | the sentence |
| `spectacle` | 15 | One iconic image we can animate that would stop a scroll | the image, described |
| `demand` | 10 | Evidence people want it: competitor Shorts on the subject and their views, search interest, comment requests, a timely hook | URLs and numbers |
| `visual` | 10 | The mechanism can be shown mute-readably in code animation, with no footage | how it would be shown |
| `evidence` | 10 | At least 2 independent reliable sources, and the claims are checkable | the sources |
| `originality` | 10 | Distance from the channel's past topics and from saturated competitor takes | the `cog topic similar` result |
| `feasibility` | 5 | Can be animated at high quality within the production rhythm | the hardest shot |
| `policy` | 5 | No medical or financial advice, no real-person likeness, no sensitive events | the check |

Self-judged freshness is no longer a criterion; timeliness counts only inside `demand`, with evidence.

- **Independent scoring:** a fresh judge scores the top 5 blind, without the Researcher's scores. The stored score per criterion is the average of the two, and disagreements of 3 or more are written down.
- The top 5 go into `topic_candidates.md`.
- The Researcher picks the winner, unless the prompt said "show me the topics" (which makes `topic_pick` pause).
- A candidate scoring **under 60** is not used, even when it is the best one. Search again instead.

## Anti-repetition

**Topics** (`cog topic similar "<title. mechanism summary>"`):

- It compares against the last 60 real Shorts' topics. Dry runs, trials and abandoned episodes don't count.
- It uses trigram similarity on the title and summary, plus OR full-text rank.
- Thresholds, as calibrated by `tests/integration/test_topic_similarity.py`:
  - **`too_close`**: trigram ≥ 0.40 or FTS ≥ 0.04. `cog topic select` refuses the topic unless you pass `--override` with a written note.
  - **`read_manually`**: trigram ≥ 0.20 or FTS ≥ 0.015. The Researcher reads the match and decides whether the **core mechanism** is the same. The reasoning goes in `topic_candidates.md`.
- The real rule is "no repeat of a core mechanism among the last 60 Shorts". The scores only find candidates for a human-style read.

**Visuals** (`cog visual check`, measured, not taxonomic):

- No key frame may sit within **10 bits** (dHash) of a key frame of the last 5 Shorts, and most key frames may not reuse one recent Short's palette (colour-histogram overlap ≥ 85 %). The thumbnail has the same rule against earlier thumbnails (`cog-thumb check`).
- The check prints the last 5 direction summaries; the art-director judge reads them and fails a direction that repeats one in spirit (same palette logic, same signature move).

**Exploration:** about **1 in 5** Shorts deliberately tries something new: a hook type, story pattern, visual language or technique. Mark it in `story.md` as `exploration: <what>`, because learnings need contrast.

## Learning loop

1. The Publisher registers the upload (`cog video add`), which sets the retros due at +48 h and +7 d.
2. On the next prompt, the Conductor sees the due retro (`cog episode list` and `db status`) and runs the Retro Analyst. It pulls metrics with `cog metrics pull`, writes `retro.md`, and adds or updates `learnings`.
3. A learning starts as a `hypothesis`. It becomes a `rule` only when n ≥ 5 (`cog` refuses otherwise). It is `retired` when later data contradicts it.
4. Every ideation stage reads the current learnings through `cog brief`. Rules are applied by default. Hypotheses are tested on purpose, as exploration.
