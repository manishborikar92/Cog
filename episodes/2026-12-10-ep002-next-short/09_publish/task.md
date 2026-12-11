# Task for Antigravity: stage 9 (publish) of 2026-12-10-ep002-next-short

**Skill:** follow `.agents/skills/publisher/SKILL.md` exactly. Read `AGENTS.md` first, then the episode's
`04_script/direction.md` when it exists (the north star every stage serves).

**Inputs:** the episode folder `episodes/2026-12-10-ep002-next-short/`, the database through `cog` commands only
(`.venv/Scripts/python.exe -m cogandcode.cli.cog --json episode resume 2026-12-10-ep002-next-short`, `cog brief`, `cog claim list …`).

**Direction from the prompt:** Episode 2026-12-10-ep002-next-short, stage 9, following .agents/skills/publisher/SKILL.md, steps 1-3 ONLY plus writing 09_publish/approval_packet.md for step 4. QA round 2 passed and stage 8 is validated; the delivery file is render/final.mp4 (57.02 s); the thumbnail is 07_thumbnail/thumbnail.jpg with a passing report and review. The owner will choose the publish slot at final approval: the original request (2026-12-10 21:30 IST) has passed, so leave publish_at_ist out of metadata.json and let  propose the next free slot; state that proposal in the packet as a proposal. Sources in the description come from  (the live claims are #33, #34, #35, #36, #38, #48, #49). Run  and  and fix everything they list; the dry run must show private, a UTC publishAt, a valid thumbnail and no API write. Do NOT pass any gate, do NOT run , do NOT run cog stage finish, and make no YouTube write of any kind: the Conductor holds the gate and the upload. Reply in 8 lines or fewer: the title, the proposed slot in IST and UTC, the dry-run result, the files you wrote, and any open question.

**Definition of done:** your part of the stage is complete; stop and report in 10 lines or fewer (a review follows, and the Conductor finishes the stage)
Write files only inside `episodes/2026-12-10-ep002-next-short/09_publish/`. Write to the database only through `cog` (`.venv/Scripts/python.exe -m cogandcode.cli.cog`).
Do not touch audio, animation, VFX or QA, and do not run git add, commit or push.
Zero-AI media: never generate images or video with AI tools; everything visual is drawn in code.
