# Antigravity CLI (`agy`): the optional text-stage runner

Antigravity may run **only** these stages, and only when the prompt asks (the stage table is in [AGENTS.md](../../AGENTS.md#how-a-short-is-made)):

- 3 research;
- 4 script and direction;
- 7 thumbnail;
- 9 publish;
- 10 retro.

Stages 1–2 are automatic. Audio (5), animation and VFX (6) and QA (8) always belong to Claude Code. Three layers enforce this:

- `cog-agy` (`src/cogandcode/cli/agy_run.py`) refuses those stages with exit code 3;
- `cog stage start --runner antigravity` refuses them;
- the project permission list denies the tools they need.

## Wrapper

```powershell
.venv\Scripts\cog-agy.exe run <episode> <stage> [--model SLUG] [--direction "…"] [--timeout 30m] [--no-finish] [--dry-run]
.venv\Scripts\cog-agy.exe turn --skill <skill> --message "…" [--episode ID] [--conversation ID] [--model SLUG]
.venv\Scripts\cog-agy.exe smoke [--model SLUG]
.venv\Scripts\cog-agy.exe install-permissions [--dry-run]
```

What `run` does:

1. Writes `episodes/<id>/<stage>/task.md`: the skill to follow, the inputs, your direction, and the definition of done.
2. Opens the stage with `cog stage start --runner antigravity`.
3. Runs `agy -p "Follow .agents/skills/<skill>/SKILL.md … Task: <task.md>" --model <slug> --print-timeout 30m`. It adds `--output-format json` only when the installed agy supports it, and it **never** passes `--dangerously-skip-permissions`.
4. Runs `cog stage finish`. Contract validation catches a permission that was soft-denied: agy exits 0 but the files or rows are missing.
5. If validation fails, it resumes the same conversation once with the error list. If it fails again, it exits 2, and the producer takes the stage over or reports.
6. With `--no-finish` it stops after the worker's call and prints the conversation id. The producer can then send follow-ups to the same worker with `turn --conversation <id>` and finish the stage itself. `turn` accepts the stage skills plus the playbook refresh (`visual-researcher`). Reviews are not run in Antigravity: the script and picture reviews are Claude's `viewer` and `frame-reviewer` agents, and the owner judges the thumbnail.

**Model:** `--model`, or the `AGY_MODEL` environment variable, or `default_model` in `.agents/antigravity/config.json`.

## Permissions

The template is `.agents/antigravity/permissions.template.json`. `install-permissions` expands `{{REPO_ROOT}}` and merges it into Antigravity's per-project grants (`%USERPROFILE%\.gemini\config\projects\<uuid>.json`), keeping a `.json.bak` backup.

| Allowed | Denied |
| --- | --- |
| `cog`, `cog-yt`, `cog-publish`, `cog-script`, `git status`, `git diff`, reading the project folder | `ffmpeg`, `npx hyperframes`, `npm run render`, `cogandcode.audio`, `cog-voice`, `cog-qa`/`cog-spec`/`cog-finalize`, `cog-scenes`, `git add`, `git commit`, `git push` |

The skills are in `.agents/skills/`, which Antigravity reads natively. Project rules (`GEMINI.md` → `AGENTS.md`) block the global `media-use` and `style-sampling` skills.

## Output and reports

With `--output-format json`, agy 1.5.x prints one envelope: `conversation_id`, `status` (`SUCCESS` on a good turn), `response` (the worker's reply), `duration_seconds`, `num_turns` and `usage` (token counts). `cog-agy` reads the report from `response` (older builds used `text` or `result`), treats any status other than `SUCCESS` as a failed turn, and prints `usage` so the Conductor can track cost.

When a turn ends with an empty reply (agy may wait on its own background task and then return nothing), `cog-agy` asks the same conversation once for the 10-line report, so the producer never has to reconstruct it from the files.

## Status on this machine

| Item | Status |
| --- | --- |
| Installed version | 1.5.26 (checked 2026-12-10). It supports `--output-format json`, and `agy models` lists the models. |
| Default model | `default_model` in `.agents/antigravity/config.json`. |
| Permissions installed | Yes. Re-run `cog-agy install-permissions` after changing the template. |
| Live smoke test | `cog-agy smoke` passes when it prints `"ok": true`. |
