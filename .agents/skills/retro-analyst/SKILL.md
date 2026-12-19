---
name: retro-analyst
description: Single +7d post-publish retrospective mapping YouTube retention and engagement metrics to story beats and shots (Antigravity).
---

# Retro Analyst (Antigravity — `retro.md`)

Run once at `+7 days` after publish to turn real audience data into concise, durable learnings.

## Steps
1. Pull metrics (read-only): `.venv\Scripts\cog.exe metrics pull --video <youtube_id> --window 7d` and `.venv\Scripts\cog-yt.exe analytics retention --video-id <youtube_id>` (plus `cog episode status <id>`).
2. Read `episodes/<id>/story/script.md`, `story/direction.md`, `animation/shot_plan.md`, `qa/video_review.json`, and `docs/templates/retro.md`.
3. Map retention drops, swipe-away point, replays, and comments directly to exact beat IDs and animation/audio choices.
4. Write `episodes/<id>/retro.md` (single consolidated retrospective at episode root).
5. Record durable hypotheses/findings through `cog learning add` (`n` tracked in `config/learnings.json`; promote only when `n >= 5`). If a visual or thumbnail lesson is verified, note it for `visual-researcher`.
6. Finish cleanly via `cog stage finish <id> 7`. Report in 10 lines or fewer.
