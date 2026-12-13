# `cog`: episode and database CLI reference

`cog` (`src/cogandcode/cli/cog.py`) is the **only** write path to PostgreSQL. Claude Code and Antigravity both call it, and agents never run raw SQL. It also owns the stage contracts (`cog validate`).

Run it from the repo root (PowerShell):

```powershell
.venv\Scripts\cog.exe [--json] <group> <command> [options]
```

- `--json` goes **before** the group, and gives machine-readable output.
- It reads `DATABASE_URL` (and the optional `COG_PG_CONTAINER`, `COG_BACKUP_DIR` and `YT_TOKEN_PATH`) from the gitignored `.env`, made from [`.env.example`](../../.env.example). Real environment variables win.
- Exit codes:
  - `0`: OK.
  - `1`: usage, connection or refusal error.
  - `2`: a contract validation failed.

## Database

| Command | What it does |
| --- | --- |
| `db migrate [--no-backup]` | Applies new files in `db/migrations/` in order, tracked in `schema_migrations`. It takes a backup first when an earlier version exists. A second run is a no-op. |
| `db backup [--label X]` | Runs `pg_dump -Fc` inside the `local-postgres` container and writes `%USERPROFILE%\Backups\cogandcode\cogandcode_<time>_<label>.dump`. |
| `db restore-test` | Restores the newest backup into the scratch database `cogandcode_restore_test`, compares exact row counts for every table, then drops the scratch database. |
| `db status` | Schema version, row counts, open episodes, last backup. |
| `db prune` | Removes sources that no claim cites any more, for example after `episode delete`. |
| `db export` | Writes a plain-SQL audit dump to `.build/db_exports/` (gitignored). |
| `preflight` | Checks Docker, PostgreSQL, FFmpeg (libx264), Node, agy and its models, YouTube token age (< 6 days) and the schema version. |

## Episodes and stages

| Command | What it does |
| --- | --- |
| `episode new --slug S [--kind short\|trial\|dry_run] [--prompt P] [--options JSON] [--duration N] [--pillar A-D]` | Creates the database row and `episodes/<YYYY-MM-DD-epNNN-slug>/`, with the stage folders, `render/` and a README contract table. The gate modes come from options: `pick_topic` makes `topic_pick` pause; `no_review` makes `script_lock` and `final_approval` auto. |
| `episode status <id>` / `episode list` | State, stages, gates, next action. |
| `episode resume <id>` | Everything an agent needs to continue: folder, current stage, last runs, gates, options. |
| `episode set <id> [--pillar] [--duration] [--options JSON] [--status]` | Updates fields. Options are merged, not replaced. |
| `episode delete <id> [--yes]` | Removes an obsolete episode's rows: only a dry run, trial or abandoned episode, never one with a registered upload. Gates, runs, claims, assets, QA and the visual fingerprint cascade, and its topics and any sources no other claim cites go too; the voice ledger is kept. Without `--yes` it only says what would go. The folder is left for you to remove. Take `db backup` first. |
| `stage start <id> <1-10> [--runner claude\|antigravity] [--conversation C] [--notes] [--force]` | Opens a stage run. It refuses Antigravity for stages 5, 6 and 8, refuses to skip ahead, and refuses if the gate before the stage has not passed. `--force` redoes an earlier stage. |
| `stage finish <id> <1-10> [--failed] [--notes] [--tokens JSON] [--cost N] [--conversation C]` | Runs the stage contract. If it is valid, the episode moves to the next stage, and becomes `awaiting_gate` when the next gate pauses. If it is invalid, it exits 2 with the errors. |
| `validate <id> <1-10>` | Checks the stage contract without changing anything. |

**Stage contracts** (the same table is written into each episode README):

| Stage | Must exist |
| --- | --- |
| 1 analysis (automatic) | `01_analysis/channel_brief.md` |
| 2 pillar (automatic) | `02_pillar/pillar_decision.md`, and the episode's pillar is set |
| 3 research | `topic_candidates.md`, `research_dossier.md`, a selected topic, ≥ 3 claims each with a source, ≥ 2 distinct sources |
| 4 script | `story.md`, `script.md`, `direction.md` (episodes planned with run plan v2), `storyboard.json` (each beat has id, speaker, text, duration_s, visual), `duration_target_s`, and a script-lock hash that matches `script.md` once the lock passes. **From v5** also `04_script/scene_plan.json` (`plan_check` PASS, the framing check PASS), `04b_animatic/acting_log_animatic.jsonl` (the acting check and lip-sync score PASS), `animatic.mp4`, `motion.json` (the motion gate PASS) and `frame_review.json` |
| 5 audio | `script_lock` passed and its hash still matches `script.md`; `05_audio/mix/mix.wav`; at least one audio asset registered. Unless the episode is wordless: `voice/voice_timeline.json`, `voice/captions.srt` and a `voice_generations` row |
| 6 animation | `shot_plan.md` (or `style_brief.md` for older episodes), `scenes/index.html`, `render/draft.mp4`, and an `episode_visuals` row. **From v5** also `04b_animatic/acting_log_draft.jsonl` (`direct.mjs render --name draft`) passing the acting check and lip-sync score, and the plan passing the framing check |
| 7 thumbnail | `07_thumbnail/brief.md`, `concepts.md`, ≥ 3 designs each with `designs/<name>/index.html`, `thumbnail.jpg` with a passing `thumbnail_report.json`, and the thumbnail asset registered |
| 8 QA | `qa_report.md`, `checks.json`, a passing latest `qa_runs` row with no open blocker or major finding in any round, `render/final.mp4`, and the passing thumbnail report with no deferred check |
| 9 publish | `metadata.json` (title 1–55 characters with no `#` that doesn't repeat the thumbnail text, `made_for_kids: false`, `synthetic_media` set, `thumbnail`), the passing thumbnail report, `final_approval` passed, and a `videos` row unless publish is `none` |
| 10 retro | `retro.md` |

## v5 machine checks (phase 1d)

Standalone commands; `cog validate` (stages 4 and 6) and the `script_lock` gate run the same code. Each exits 0 on PASS, 1 on FAIL.

| Command | What it checks |
| --- | --- |
| `python -m cogandcode.qa.plan_check <scene_plan.json>` | Scenes, camera keys, landings, time changes, walking speed and **character jumps**; **prop jumps** (> 2.6 m/s between placed points); **pops** (a set piece enter or exit without a `how`, a carried prop shown while its holder is off screen, a resting prop that shows up mid-film without a `cause` or `note`); the **line of action** (every key, drift and move between keys on the scene's side, no cut that flips it without a dissolve, wipe or push-through); the named subject's **size at its landing** (face height against the key's `size`: CU, MCU, MS, MWS, WS, EWS). |
| `cog-framing <scene_plan.json>` | The Python twin of `direct.mjs probe`: at every landing and at the end of every hold, no face centred in the caption band (y 0.64-0.78) and the named subject, or any face of 5 % of frame height or more, centred in y 0.22-0.60. Faces under 2 % of frame height are not judged. |
| `cog-acting <acting_log.jsonl> [--words words_aligned.json] [--plan scene_plan.json] [--out report.json]` | The acting log: a planted foot slides at most 2 cm; no rig faults (`foot_unreached` tolerated up to 10 frames a role, as a warning); every gesture has a non-neutral expression and every strong expression change has a gesture within 0.5 s before to 2.0 s after; m, b and p keep the lips closed at least 2 frames. With `--words`, the **lip-sync score**: measured at the moment each mouth shape lands, a mouth leads its word by at most 45 ms and lags it by at most 125 ms; with `--plan`, every word of the spoken lines must have a mouth shape in the log. |
| `cog-motion <video> [--out motion.json]` | The motion gate (camera speed, framing rate, hard cuts, dead-still holds). |
| `cog-qa --episode <id> \| --file <video> [--motion-gate]` | The QA suite. For a v5 episode the motion gate is added as a **blocker**: a FAIL fails the QA verdict. |

## Gates

`gate pass|reject|status <id> [topic_pick|script_lock|final_approval] [--by user|auto] [--note]`

- `--by auto` is refused on a gate in pause mode, so only you can pass those.
- `script_lock` stores the SHA-256 of `script.md`. Stage 4 validation and voice generation check it.

## Research, topics and decisions

| Command | What it does |
| --- | --- |
| `brief` | The stage 1 context from `v_channel_brief`: pillar mix, last 10 Shorts, performance, learnings, recent topics and visuals. |
| `pillar suggest [--episode <id>]` | The stage 2 pick: deficit against 40/25/20/15 over the last 20 committed Shorts (in production counts), a performance multiplier (0.7–1.3, only when n ≥ 5), and the run rules. `--episode` excludes the episode being planned. |
| `topic add --title T --summary S [--pillar] [--scores JSON] [--episode]` | Adds a candidate. The scores are the 9 rubric criteria, each `{"score": 0–10, "evidence": "…"}`; a score without evidence is refused. |
| `topic list <episode>` | That episode's candidates with ids, status and totals. |
| `topic score <topic_id> --scores JSON` | Stores the scores and the weighted total (0–100). |
| `topic similar "<text>" [--episode] [--limit]` | Compares the text with the last 60 real Shorts' topics (dry runs, trials and abandoned episodes excluded) using trigram and OR full-text similarity. It marks matches `too_close` (trigram ≥ 0.40 or FTS ≥ 0.04) or `read_manually` (≥ 0.20 or ≥ 0.015). The thresholds are calibrated by `tests/integration/test_topic_similarity.py`. |
| `topic select <topic_id> <episode> [--override --note]` | Attaches the topic. It refuses a `too_close` match without `--override`, and auto-passes `topic_pick` when that gate is in auto mode. |
| `claim add <episode> --text T --source URL [--source URL…] [--publisher] [--source-title] [--confidence high\|medium\|low] [--beat]` | A fact and its sources, which QA's fact check uses. |
| `claim list <episode>` | The claims table. |
| `claim drop <episode> <claim_id> --reason R` | Removes a wrongly recorded claim, logging the reason in the episode history. Re-add it correctly with `claim add`. |
| `visual check <episode> --frames <png…>` | Optional since v4 (the house style is shared on purpose). The measured anti-repetition check: no key frame within 10 bits (dHash) of a key frame of the last 5 Shorts, and no reuse of one Short's palette in most key frames (64-bin colour histogram, overlap ≥ 85 %). It also prints their direction summaries. |
| `visual set <episode> --summary "…" [--frames <png…>] [--characters …]` | Stores the visual fingerprint: a one-paragraph direction summary and the key frames' hashes. |
| `learning list\|add\|update` | Playbook heuristics. Status `rule` needs n ≥ 5. |

## Production records

| Command | What it does |
| --- | --- |
| `asset add <path> --kind K --origin code\|cc0_stem\|elevenlabs\|font_ofl --licence L [--episode]` | Registers the file's provenance (SHA-256). |
| `voice list` / `voice add --role narrator\|character --name N --voice-id V [--model] [--settings JSON] [--dictionary]` | The voice cast. Only one narrator can be active. |
| `voice record-generation --episode E --voice-db-id N --characters C --credits C --lock-hash H [--reason]` | Records a paid generation. |
| `qa record <episode> --verdict pass\|fail\|escalated [--checks checks.json] [--findings findings.json]` | Stores a QA run and its findings. |
| `qa resolve <episode> --round N --status fixed\|wontfix [--severity S]` | Closes an earlier round's open findings once a later round re-checked them. Only rounds before the latest can be closed, so a round never clears its own findings. Stage 8 counts open blocker/major findings across every round. |
| `video add <episode> --youtube-id ID --title T [--publish-at UTC] [--privacy] [--receipt JSON]` | Registers an upload, sets the retro dates for 48 h and 7 d, and moves the episode to stage 10. |
| `metrics pull [--video ID] [--window 48h\|7d\|28d] [--force]` | Pulls YouTube Analytics through `cog-yt` for every due window. |
| `metrics manual <video> --stayed PCT [--note]` | Stores the Studio-only "stayed to watch" figure. |

## Tests

`.venv\Scripts\pytest.exe -m db` runs the rule tests (pillar rules, topic similarity, script lock, voice table). Each one works in a rolled-back transaction, so the database is left untouched.
