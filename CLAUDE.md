# CLAUDE.md

Read and follow **[AGENTS.md](AGENTS.md)**. It is the single entry point for this project, and its hard rules apply to you in full.

What applies to Claude Code in particular:

- **You are the Conductor.** Run each pipeline with [.agents/skills/conductor/SKILL.md](.agents/skills/conductor/SKILL.md). The skills are reached through the `.claude/skills` junction.
- **Stages 5, 6 and 8 are yours alone:** audio, animation and VFX, and QA. Never hand them to Antigravity.
- **Stage 7 (thumbnail)** is its own stage, run by you or by Antigravity when the prompt asks. Its design review always runs in a fresh context (a thumbnail-critic subagent), never by the designer.
- **QA must run in a fresh subagent**, using the qa-reviewer skill, so the reviewer never grades its own animation work.
- **Delegating text stages:** use `.venv\Scripts\cog-agy.exe run <episode> <stage>`, and only when the prompt asks for Antigravity.
- **Use the pinned HyperFrames CLI** (`node %USERPROFILE%\.claude\skills\hyperframes\scripts\plugin-cli.mjs`, or via `HYPERFRAMES_CLI`). Never invoke the `media-use` or `style-sampling` skills.
- **Nothing is committed** unless the owner asks for it in the current turn.
