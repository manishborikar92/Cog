# Task for Antigravity: stage 2 (pillar) of 2026-12-08-dry001-contract-smoke-test

**Skill:** follow `.agents/skills/analyst/SKILL.md` exactly. Read `AGENTS.md` first.

**Inputs:** the episode folder `episodes/2026-12-08-dry001-contract-smoke-test/`, the database through `cog` commands only
(`.venv/Scripts/python.exe scripts/cog.py --json episode resume 2026-12-08-dry001-contract-smoke-test`, `cog brief`, `cog claim list …`).

**Direction from the prompt:** none

**Definition of done:** `.venv/Scripts/python.exe scripts/cog.py validate 2026-12-08-dry001-contract-smoke-test 2` passes.
Write files only inside `episodes/2026-12-08-dry001-contract-smoke-test/02_pillar/`. Write to the database only through `scripts/cog.py`.
Do not touch audio, animation, VFX or QA, and do not run git add, commit or push.
