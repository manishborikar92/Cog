# Decision rules: pillar, topic, anti-repetition, learning

**Status:** current. `cogandcode.cli.cog` implements these rules, and `tests/` checks them. All numeric specs live in [canonical.md](../specs/canonical.md).
**Related:** [channel strategy](channel.md) · [creative bible](../creative/creative-bible.md)

Every creative decision is made against three things:

- the strategy;
- the channel's history (`episodes/catalog.json` and `config/learnings.json`);
- an evidence-tagged playbook (the `learnings` table).

While the channel has no data, decisions run on strategy and research alone. Performance weighting switches on automatically once data exists.

## Channel memory

| Table or view | Holds | Written by |
| --- | --- | --- |
| `episodes/catalog.json`, `episode.json` | For every Short: pillar, topic, angle, duration, visual direction summary, key-frame hashes, characters | `cog episode`, `cog topic`, `cog visual` |
| `metrics.json` & `catalog.json` `metrics_7d` | Views, engaged views, APV, average duration, likes, subscribers gained (7 d consolidated retro & optional 28 d follow-up) | `cog metrics pull` (wraps `cog-yt analytics videos --video-id`) |
| `manual_metrics` | "Stayed to watch vs swiped away", which is Studio only | `cog metrics manual` |
| `learnings` | A heuristic plus its evidence, n and status (`hypothesis`, `rule` or `retired`) | Retro Analyst (`cog learning`) |
| `v_channel_brief` | All of the above, summarised for ideation | read with `cog brief` |

## Research: pillar & topic selection (`cog pillar suggest`, `cog topic score`)

1. **History & Deficit:** automated pillar logic inside `cog-conductor start` (`research/pillar_decision.md`), balancing 40/25/20/15 across the last 20 committed Shorts with performance weighting once `n >= 5`.
2. **Candidate Scoring:** Antigravity's researcher gathers **5–6 candidates**, scores them 0–10 per evidence-backed criterion, and `cog topic score` computes the weighted total out of 100. Every score cites concrete evidence.

| Criterion | Weight | Test | Evidence it cites |
| --- | ---: | --- | --- |
| `story` | 20 | A protagonist (a person, a team, an object with a goal), a conflict and stakes | the one-line story |
| `clarity` | 20 | **The dinner-table test:** a smart adult with no background in the subject can retell it in one sentence, and a friend would lean in. **A score under 7 drops the candidate**, whatever its total | the one-sentence pitch, with no jargon |
| `curiosity` | 15 | Passes the "Wait, what? How?" test in one sentence | the sentence |
| `spectacle` | 10 | One iconic image we can animate that would stop a scroll | the image, described |
| `demand` | 10 | Evidence people want it: competitor Shorts on the subject and their views, search interest, comment requests, a timely hook | URLs and numbers |
| `visual` | 10 | The idea can be shown mute-readably in code animation, with no footage | how it would be shown |
| `evidence` | 5 | At least 2 independent reliable sources, and the claims are checkable | the sources |
| `originality` | 5 | Distance from the channel's past topics and from saturated competitor takes | the `cog topic similar` result |
| `feasibility` | 3 | Can be animated at high quality within the production rhythm | the hardest shot |
| `policy` | 2 | No medical or financial advice, no real-person likeness, no sensitive events | the check |

Self-judged freshness is no longer a criterion; timeliness counts only inside `demand`, with evidence.

- The producer turns the 3 strongest candidates into one-sentence pitches for the owner (`topic_pick`), or picks one itself when the run plan sets `topic_pick` to auto.
- The top 5 go into `topic_candidates.md`.
- A candidate scoring **under 60** is not used, even when it is the best one. Search again instead.

## Anti-repetition

**Topics** (`cog topic similar "<title. mechanism summary>"`):

- It compares against the last 60 real Shorts' topics. Dry runs, trials and abandoned episodes don't count.
- It uses trigram similarity on the title and summary, plus OR full-text rank.
- Thresholds, as calibrated by `tests/integration/test_topic_similarity.py`:
  - **`too_close`**: trigram ≥ 0.40 or FTS ≥ 0.04. `cog topic select` refuses the topic unless you pass `--override` with a written note.
  - **`read_manually`**: trigram ≥ 0.20 or FTS ≥ 0.015. The Researcher reads the match and decides whether the **core mechanism** is the same. The reasoning goes in `topic_candidates.md`.
- The real rule is "no repeat of a core mechanism among the last 60 Shorts". The scores only find candidates for a human-style read.

**Visuals:** the house style is shared on purpose, so the look does not have to change between Shorts. What must differ is the subject, the set pieces and the signature shot; `story.md` and `direction.md` name them, and `cog visual set` records a one-paragraph summary per Short. Thumbnails keep their measured rule against earlier thumbnails (`cog-thumb check`, `not_repeated`).

**Exploration:** about **1 in 5** Shorts deliberately tries something new: a hook type, story pattern, visual language or technique. Mark it in `story.md` as `exploration: <what>`, because learnings need contrast.

## Learning loop

1. Publishing (`cog video add`) schedules the single consolidated `+7d` retro due date.
2. When due, Antigravity runs **once** (`cog-agy run <id> 7`), pulls analytics (`cog metrics pull --video <youtube_id> --window 7d`), writes `retro.md` at episode root, and logs `learnings`.
3. A learning starts as a `hypothesis`. It becomes a `rule` only when n ≥ 5 (`cog` refuses otherwise). It is `retired` when later data contradicts it.
4. Every ideation stage reads the current learnings through `cog brief`. Rules are applied by default. Hypotheses are tested on purpose, as exploration.
