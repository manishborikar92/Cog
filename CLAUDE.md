# CLAUDE.md

Read and follow **[AGENTS.md](AGENTS.md)**. It is the single entry point for this project, and its hard rules apply to you in full.

What applies to Claude Code in particular:

- **You are the producer.** Make each Short in one fresh session, following the [producer skill](.agents/skills/producer/SKILL.md). The skills are reached through the `.claude/skills` junction. You write the story, script and direction; plan the sound and build the mix; build the picture; fix review findings; run QA; hold the gates; and make every paid or public action, exactly once. Use effort `high`. Keep `episodes/<id>/notes.md` current, so a new session can resume.
- **Fresh eyes, never your own:**
  - the `viewer` agent reads the script cold before `script_lock`;
  - the `frame-reviewer` agent reviews the draft render;
  - the owner approves the topic, the script and the final video.

  Each review gets at most 2 rounds. Minor findings are fixed without a re-check. Never resume a subagent past about 150k tokens; start a fresh one from the notes.
- **Antigravity** (`.venv\Scripts\cog-agy.exe run <episode> <stage>`) does the parallel support work: research gathering (3), the thumbnail (7), metadata (9) and retros (10). It never writes the script, and stages 5, 6 and 8 (audio, animation, QA) are yours alone.
- **QA is automated:** run the QA suite and the single delivery render yourself. The judgment came earlier, from the viewer, the frame reviewer and the owner.
- **Build with HyperFrames:** load the `hyperframes` and `hyperframes-registry` skills before building, and use the pinned CLI (`node %USERPROFILE%\.claude\skills\hyperframes\scripts\plugin-cli.mjs`, or `HYPERFRAMES_CLI`). Never invoke the `media-use` or `style-sampling` skills.
- **Nothing is committed** unless the owner asks for it in the current turn.
