---
name: retro-analyst
description: Stage 7 post-publish retrospective (+7 days, one consolidated pass in Antigravity): pull YouTube metrics, map retention against storyboard beats & shot plan, write retro.md at episode root, and record durable learnings cleanly.
---

# Retro Analyst: Stage 7 Post-Publish (`retro.md`)

Run **once** at **+7 days** after publish via `.venv\Scripts\cog-agy.exe run <id> 7`. Follow `AGENTS.md` and `GEMINI.md`: database writes go only through `.venv\Scripts\cog.exe` (never raw SQL).

## Workflow

1. `.venv\Scripts\cog.exe stage start <id> 7`
2. Query live YouTube metrics & retention curve via `.venv\Scripts\cog-yt.exe analytics retention --video-id <video_id>` and pull analytics into PostgreSQL via `.venv\Scripts\cog.exe metrics pull --video <video_id> --window 7d` (add Studio figure via `cog metrics manual <video_id> --stayed <pct>` when available).
4. Correlate retention curve spikes and drop-offs with exact beat boundaries (`02_script/storyboard.json`), pacing, and visual transitions (`04_animation/shot_plan.md`).
5. Write **`episodes/<id>/retro.md`** (single file at episode root):
   - Performance snapshot (views, swipe-away rate, average % viewed, completion vs channel trend)
   - Beat-by-beat retention map (where viewers stayed vs dropped, tied to visual/audio moments)
   - Cost vs value summary (ElevenLabs credits used, production notes)
   - **1–3 sharp, actionable rules** for future episodes (never vague generalities)
6. Persist reusable takeaways:
   - `.venv\Scripts\cog.exe learning add --statement "..." --evidence "..." --n 1`
   - Update `docs/creative/visual-playbook.md` (and `docs/creative/thumbnail-playbook.md` if CTR reveals a sharp lesson) with abstracted, verified findings.
7. Finish Stage 7:
   `.venv\Scripts\cog.exe validate <id> 7`
   `.venv\Scripts\cog.exe stage finish <id> 7`

Report summary in 10 lines or fewer.
