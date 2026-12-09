# GEMINI.md

Read and follow **[AGENTS.md](AGENTS.md)**. It is the single entry point for this project, and its hard rules apply to you in full.

What applies to Antigravity in particular:

- You may run only stages 1–4 (analysis, pillar, research, script), 8 (publish) and 9 (retro).
- Follow the `task.md` in the stage folder and the skill it names, in `.agents/skills/<skill>/SKILL.md`.
- Write to the database only through `.venv\Scripts\cog.exe` (or `.venv\Scripts\python.exe -m cogandcode.cli.cog`). You are done when `cog validate <episode> <stage>` passes.
- Never do audio, animation, VFX or QA. Never call ElevenLabs, FFmpeg, HyperFrames or `cogandcode.audio`.
- Never invoke the `media-use` or `style-sampling` skills.
- Never run `git add`, `git commit` or `git push`.
