# Antigravity CLI (`agy`): the optional text-stage runner

Antigravity may run **only** these stages:

- 1 analysis;
- 2 pillar;
- 3 research;
- 4 script;
- 8 publish;
- 9 retro.

Audio (5), animation and VFX (6) and QA (7) always belong to Claude Code. Three layers enforce this:

- `scripts/agy_run.py` refuses those stages with exit code 3;
- `cog stage start --runner antigravity` refuses them;
- the project permission list denies the tools they need.

## Wrapper

```powershell
.venv\Scripts\python.exe scripts\agy_run.py run <episode> <stage> [--model SLUG] [--direction "…"] [--timeout 30m] [--dry-run]
.venv\Scripts\python.exe scripts\agy_run.py smoke [--model SLUG]
.venv\Scripts\python.exe scripts\agy_run.py install-permissions [--dry-run]
```

What `run` does:

1. Writes `episodes/<id>/<stage>/task.md`: the skill to follow, the inputs, your direction, and the definition of done.
2. Opens the stage with `cog stage start --runner antigravity`.
3. Runs `agy -p "Follow .agents/skills/<skill>/SKILL.md … Task: <task.md>" --model <slug> --print-timeout 30m`. It adds `--output-format json` only when the installed agy supports it, and it **never** passes `--dangerously-skip-permissions`.
4. Runs `cog stage finish`. Contract validation catches a permission that was soft-denied: agy exits 0 but the files or rows are missing.
5. If validation fails, it resumes the same conversation once with the error list. If it fails again, it exits 2, and the Conductor takes the stage over or reports.

**Model:** `--model`, or the `AGY_MODEL` environment variable, or `default_model` in `.agents/antigravity/config.json`.

## Permissions

The list is `.agents/antigravity/permissions.json`. `install-permissions` merges it into Antigravity's per-project grants (`%USERPROFILE%\.gemini\config\projects\<uuid>.json`) and keeps a `.json.bak` backup.

| Allowed | Denied |
| --- | --- |
| `scripts\cog.py`, `scripts\yt_cli.py`, `git status`, `git diff`, reading the project folder | `ffmpeg`, `npx hyperframes`, `npm run render`, `audio_kit`, `elevenlabs_cli.py`, `scripts\qa`, `git add`, `git commit`, `git push` |

The skills are in `.agents/skills/`, which Antigravity reads natively. Project rules (`GEMINI.md` → `AGENTS.md`) block the global `media-use` and `style-sampling` skills.

## Status on this machine

| Item | Status |
| --- | --- |
| Installed version | 1.0.7. It has no `--output-format`, and `agy models` prints nothing. |
| Permissions installed | Yes (7 allow, 11 deny). Backup kept. |
| `skills.json` BOM | Fixed. Backup: `skills.json.bom-backup`. |
| Live smoke test | **Pending you:** run `agy update`, sign in, pick a model, then `agy_run.py smoke`. See [SETUP.md](../SETUP.md#antigravity-cli). |
