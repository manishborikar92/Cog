---
name: researcher
description: Evidence-backed topic discovery and multi-source research dossier for English science, engineering, and technology Cog & Code Shorts (Antigravity).
---

# Researcher (Antigravity — `research/`)

Discover compelling, visually explainable English science/engineering/technology stories and record every verified fact in `research/claims.json` through `cog`.

## Pass A — Topic Candidates (Before `topic_pick`)
Inputs: `episodes/<id>/research/channel_brief.md`, `pillar_decision.md`, `docs/strategy/channel.md`, `docs/strategy/decision-rules.md`.

1. Propose **5–6 distinct true stories** matching the chosen pillar (or clearly flagging a justified override).
2. Prefer **primary/reliable sources**: peer-reviewed papers, patents, technical standards (ISO/IEEE/RFC), museum/institutional archives, official manufacturer engineering docs, textbooks — over blogs or listicles.
3. Score each candidate on the 100-pt rubric in `docs/specs/canonical.md` via `cog topic add` with evidence per criterion. Drop any candidate with `clarity < 7` or total `< 60`.
4. Check anti-repetition (`cog topic similar` / `channel_brief.md`). Note visual explainability and single-sentence hook.
5. Write `episodes/<id>/research/topic_candidates.md`. Stop and report in 10 lines or fewer (producer presents 3 pitches to owner).

## Pass B — Research Dossier & Claims (After `topic_pick`)
1. Copy `docs/templates/research_dossier.md` into `episodes/<id>/research/research_dossier.md`.
2. Separate **Verified Facts** from **Analogy / Simplifications / Disagreements** (hedge dates/ranges where credible sources disagree).
3. Record `>= 3` claims with `>= 2` independent sources each via `cog claim add` (capture exact integer claim IDs in the dossier table so `story/script.md` references them in `CLAIMS:`).
4. Never fabricate a URL, quote, or number. Report done/blocked in 10 lines or fewer with exact claim IDs.
