# Antigravity CLI (`agy`): the optional text-stage runner

Antigravity may run **only** these stages, and only when the prompt asks (the stage table is in [AGENTS.md](../../AGENTS.md#how-a-short-is-made)):

- 3 research;
- 4 script and direction;
- 7 thumbnail (worker; its critic is a separate, fresh conversation);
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
5. If validation fails, it resumes the same conversation once with the error list. If it fails again, it exits 2, and the Conductor takes the stage over or reports.
6. With `--no-finish` it stops after the worker's call and prints the conversation id. The Conductor then runs the review loop (a fresh judge each round with `turn` and no `--conversation`, the fixes back to the worker with `turn --conversation <id>`) and finishes the stage itself. The loop's rules live in the conductor skill, not in `cog-agy`. `turn` accepts the stage skills plus the text-only judges and the playbook refresh: `thumbnail-critic`, `topic-scorer`, `scroll-panel` and `visual-researcher`. The art director, QA and visual development need rendered frames and HyperFrames, so they stay in Claude.

**Model:** `--model`, or the `AGY_MODEL` environment variable, or `default_model` in `.agents/antigravity/config.json`.

## Permissions

The template is `.agents/antigravity/permissions.template.json`. `install-permissions` expands `{{REPO_ROOT}}` and merges it into Antigravity's per-project grants (`%USERPROFILE%\.gemini\config\projects\<uuid>.json`), keeping a `.json.bak` backup.

| Allowed | Denied |
| --- | --- |
| `cog`, `cog-yt`, `cog-publish`, `cog-script`, `git status`, `git diff`, reading the project folder | `ffmpeg`, `npx hyperframes`, `npm run render`, `cogandcode.audio`, `cog-voice`, `cog-qa`/`cog-spec`/`cog-finalize`, `cog-scenes`, `git add`, `git commit`, `git push` |

The skills are in `.agents/skills/`, which Antigravity reads natively. Project rules (`GEMINI.md` → `AGENTS.md`) block the global `media-use` and `style-sampling` skills.

## Status on this machine

| Item | Status |
| --- | --- |
| Installed version | 1.0.7. It has no `--output-format`, and `agy models` prints nothing. |
| Permissions installed | Yes (7 allow, 11 deny). Backup kept. |
| `skills.json` BOM | Fixed. Backup: `skills.json.bom-backup`. |
| Live smoke test | **Pending you:** run `agy update`, sign in, pick a model, then `cog-agy smoke`. See [SETUP.md](../SETUP.md#antigravity-cli). |
