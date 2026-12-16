# Task for Antigravity: stage 7 (thumbnail) of 2026-12-13-ep003-next-short

**Skill:** follow `.agents/skills/thumbnail-designer/SKILL.md` exactly. Read `AGENTS.md` first, then the episode's
`04_script/direction.md` when it exists (the north star every stage serves).

**Inputs:** the episode folder `episodes/2026-12-13-ep003-next-short/`, the database through `cog` commands only
(`.venv/Scripts/python.exe -m cogandcode.cli.cog --json episode resume 2026-12-13-ep003-next-short`, `cog brief`, `cog claim list …`).

**Direction from the prompt:** Accent colour telltale yellow #f2c230. Set pieces: the black three-wheeled propeller land yacht (Blackbird stand-in) on a cracked clay lakebed at golden hour, a blue balloon drifting with the wind, the yellow telltale ribbon. Working title: The Cart That Beat the Wind. Stills only from our own director renders (04b_animatic); no AI imagery, no narrator, no logo.

**Definition of done:** `.venv/Scripts/python.exe -m cogandcode.cli.cog validate 2026-12-13-ep003-next-short 7` passes.
Write files only inside `episodes/2026-12-13-ep003-next-short/07_thumbnail/`. Write to the database only through `cog` (`.venv/Scripts/python.exe -m cogandcode.cli.cog`).
Do not touch audio, animation, VFX or QA, and do not run git add, commit or push.
Zero-AI media: never generate images or video with AI tools; everything visual is drawn in code.
