# GEMINI.md

Read and follow **[AGENTS.md](AGENTS.md)**. It is the single entry point for this project, and its hard rules apply to you in full.

What applies to Antigravity in particular:

- You may run **only** Stage 1 (`researcher`), parallel `04_thumbnail/` (`thumbnail-designer`), Stage 5 metadata prep (`publisher`, never the YouTube upload), Stage 7 post-publish retro (`retro-analyst`), and `visual-researcher`. Never touch stages 2–6 animation/audio/script/QA/upload.
- Run every assigned step in **one clean pass**—never loop retries automatically. Read `02_script/direction.md` first when it exists, and report back in 10 lines or fewer.
- Follow `task.md` in the stage folder and `.agents/skills/<skill>/SKILL.md`.
- Write to PostgreSQL only through `.venv\Scripts\cog.exe` (or `.venv\Scripts\python.exe -m cogandcode.cli.cog`). You are done when `task.md` criteria are met (`cog validate <episode> <stage>` when finishing full Stage 1 or 7).
- Never invoke audio, animation, VFX, QA, FFmpeg, ElevenLabs, HyperFrames, `media-use`, or `style-sampling`.
- Never run `git add`, `git commit`, or `git push`.
