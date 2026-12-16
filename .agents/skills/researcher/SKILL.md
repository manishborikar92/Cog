---
name: researcher
description: Stage 1 research executed once per step in Antigravity: (1) surface 5-6 strong true story candidates passing topic filters; (2) after owner topic_pick, build 01_research/research_dossier.md with verified multi-source claims recorded in PostgreSQL.
---

# Researcher: Stage 1 (`01_research/`)

Follow `AGENTS.md`, `GEMINI.md`, and `docs/strategy/decision-rules.md`. Execute each pass **once**—thorough, cited, and honest.

## Pass A — Topic Discovery (`cog-agy run <id> 1`)

Read `01_research/channel_brief.md` and `01_research/pillar_decision.md` first, plus query recent episodes/retros (`cog episode list`, `cog claim list`).
Produce **`episodes/<id>/01_research/topic_candidates.md`** with **5–6 distinct true stories** that clear the channel rubric:
- Every candidate passes the channel filters (genuinely surprising hidden mechanism or counter-intuitive everyday fact, verifiable primary sources, visually explainable in motion without relying on stock clips).
- Include **Visual Hook & Core Diagram** for each candidate (what makes this story unmistakably visual).
- Provide an estimated **story-driven pacing fit** (no artificial duration target—brief, medium, or deep as the mechanism earns).
- Do not fabricate URLs, dates, or statistics.

## Pass B — Fact Dossier (`cog-agy turn <id> researcher`, after `topic_pick`)

Read the owner's chosen topic via `cog episode status <id>` and read `01_research/topic_candidates.md`.
Write **`episodes/<id>/01_research/research_dossier.md`**:
1. **Verified Timeline / Mechanism Breakdown:** Step-by-step truth behind the story, explicitly marking where independent sources disagree (requiring a hedge in narration).
2. **Exact Numbers & Display Facts Table:** Every number, year, ratio, size, or distance that may appear on screen—with exact formatting and citations.
3. **Key Visual References (Descriptive Notes Only):** Authentic physical appearances, proportions, historical colors/materials, UI layouts—so Stage 4 animators draw grounded details accurately without AI image generation.
4. **PostgreSQL Claim Registration (Mandatory):**
   - Register **>= 3 core claims** through `.venv\Scripts\cog.exe claim add <id> ...` (never raw SQL).
   - Attach **>= 2 independent sources per claim** via multiple `--source` flags on `.venv\Scripts\cog.exe claim add <id> --text ... --source <url1> --source <url2>`.
   - Run `.venv\Scripts\cog.exe validate <id> 1` to confirm Stage 1 claim/source checks pass. If reliable independent sources cannot substantiate a claim, flag it explicitly as unverified so the producer halts rather than guessing.

Report completion in 10 lines or fewer.
