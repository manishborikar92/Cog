# Task for Antigravity: stage 7 (thumbnail) of 2026-12-10-ep002-next-short

**Skill:** follow `.agents/skills/thumbnail-designer/SKILL.md` exactly. Read `AGENTS.md` first, then the episode's
`04_script/direction.md` when it exists (the north star every stage serves).

**Inputs:** the episode folder `episodes/2026-12-10-ep002-next-short/`, the database through `cog` commands only
(`.venv/Scripts/python.exe -m cogandcode.cli.cog --json episode resume 2026-12-10-ep002-next-short`, `cog brief`, `cog claim list …`).

**Direction from the prompt:** Episode 2026-12-10-ep002-next-short, stage 7 (thumbnail), following .agents/skills/thumbnail-designer/SKILL.md. script_lock passed; the voice and mix are final. Read 04_script/direction.md, especially the animator's new '## Look' section ('phosphor bench': emissive 2D logic-analyser world, carbon/steel ground, amber = the viewer, magenta = Pinky, coral only for the bug, no cyan, JetBrains Mono and Space Grotesk), so the thumbnail belongs to the video. Every number or hex value on the thumbnail must be in the numbers table in 03_research/research_dossier.md section 2, in exactly that form (e.g. 0x00FF, 0x03FC, 03 -> 04, 4 UP 4 LEFT). The draft render does not exist yet, so cog-thumb check will defer not_a_frame; that is expected. Do steps up to and including your own cog-thumb check of 3+ concepts, then stop: the Conductor runs the independent thumbnail-critic review in a fresh conversation. Reply in 10 lines or fewer: done or blocked, the files you wrote, the concepts in one line each, and any open question. Don't paste file contents.

**Definition of done:** your part of the stage is complete; stop and report in 10 lines or fewer (a review follows, and the Conductor finishes the stage)
Write files only inside `episodes/2026-12-10-ep002-next-short/07_thumbnail/`. Write to the database only through `cog` (`.venv/Scripts/python.exe -m cogandcode.cli.cog`).
Do not touch audio, animation, VFX or QA, and do not run git add, commit or push.
Zero-AI media: never generate images or video with AI tools; everything visual is drawn in code.
