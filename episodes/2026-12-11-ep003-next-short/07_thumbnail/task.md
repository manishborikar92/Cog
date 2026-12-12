# Task for Antigravity: stage 7 (thumbnail) of 2026-12-11-ep003-next-short

**Skill:** follow `.agents/skills/thumbnail-designer/SKILL.md` exactly. Read `AGENTS.md` first, then the episode's
`04_script/direction.md` when it exists (the north star every stage serves).

**Inputs:** the episode folder `episodes/2026-12-11-ep003-next-short/`, the database through `cog` commands only
(`.venv/Scripts/python.exe -m cogandcode.cli.cog --json episode resume 2026-12-11-ep003-next-short`, `cog brief`, `cog claim list …`).

**Direction from the prompt:** Accent: house amber #ffb23f (you and the shortcut bridge); signal red #ff5b4f only for the jam. House style: the night workshop (deep ink stage, warm key upper left, cool rim right, lit product-shot look). Subject: a tabletop model town seen as a diamond road map: two narrow streets (START to A, B to HOME), two wide highways (A to HOME, START to B), and a gold zero-minute shortcut bridge joining A to B. Set pieces: the bridge slamming down; the cascade of cars onto the zig-zag; the signature shot: both wide highways lit and completely EMPTY while every car sits in a red jam on the zig-zag through the bridge; the trip readout 65 to 80 MIN. Working title: 'This free road made everyone 15 minutes late'. Honest: the video shows a 0-minute shortcut making every trip go from 65 to 80 minutes. No narrator, mascot or logo. Read 04_script/direction.md and 06_animation/shot_plan.md first.

**Definition of done:** `.venv/Scripts/python.exe -m cogandcode.cli.cog validate 2026-12-11-ep003-next-short 7` passes.
Write files only inside `episodes/2026-12-11-ep003-next-short/07_thumbnail/`. Write to the database only through `cog` (`.venv/Scripts/python.exe -m cogandcode.cli.cog`).
Do not touch audio, animation, VFX or QA, and do not run git add, commit or push.
Zero-AI media: never generate images or video with AI tools; everything visual is drawn in code.
