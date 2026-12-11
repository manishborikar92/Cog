# Task for Antigravity: stage 3 (research) of 2026-12-10-ep002-next-short

**Skill:** follow `.agents/skills/researcher/SKILL.md` exactly. Read `AGENTS.md` first, then the episode's
`04_script/direction.md` when it exists (the north star every stage serves).

**Inputs:** the episode folder `episodes/2026-12-10-ep002-next-short/`, the database through `cog` commands only
(`.venv/Scripts/python.exe -m cogandcode.cli.cog --json episode resume 2026-12-10-ep002-next-short`, `cog brief`, `cog claim list …`).

**Direction from the prompt:** Episode 2026-12-10-ep002-next-short, stage 3 research, follow .agents/skills/researcher/SKILL.md. Stages 1-2 are done (pillar B, see 02_pillar/pillar_decision.md); topic_pick is auto; no topic hint from the owner; the last Short was pykrete/Project Habakkuk (ice warship), so avoid near repeats. Do steps 1 through 4a now: gather candidates, score them in the database, and write 03_research/topic_candidates.md with the top 5. Then STOP at step 4b: the Conductor runs the blind topic-scorer judge in a fresh conversation and will send you its scores in this same conversation; do not select a topic or write the dossier until then. Reply in 10 lines or fewer: done or blocked, the files you wrote, and the 5 candidates (topic id, title, one-line story, evidence links) WITHOUT your scores. Don't paste file contents.

**Definition of done:** your part of the stage is complete; stop and report in 10 lines or fewer (a review follows, and the Conductor finishes the stage)
Write files only inside `episodes/2026-12-10-ep002-next-short/03_research/`. Write to the database only through `cog` (`.venv/Scripts/python.exe -m cogandcode.cli.cog`).
Do not touch audio, animation, VFX or QA, and do not run git add, commit or push.
Zero-AI media: never generate images or video with AI tools; everything visual is drawn in code.
