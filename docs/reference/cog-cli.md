# `cog`: episode and database CLI reference

`cog` (`src/cogandcode/cli/cog.py`) is the **only** write path to PostgreSQL. Claude Code and Antigravity both call it, and agents never run raw SQL. It also owns the stage contracts (`cog validate`).

Run it from the repo root (PowerShell):

```powershell
.venv\Scripts\cog.exe [--json] <group> <command> [options]
```

- `--json` goes **before** the group, and gives machine-readable output.
- It reads `DATABASE_URL` (and optional `COG_PG_CONTAINER`, `COG_BACKUP_DIR`, `YT_TOKEN_JSON`, `ELEVENLABS_API_KEY`) directly from the gitignored `.env.local`, copied from [`.env.local.example`](../../.env.local.example). Real environment variables win.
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
| `stage start <id> <1-7> [--runner claude\|antigravity] [--conversation C] [--notes] [--force]` | Opens a stage run. Refuses Antigravity on Claude-only stages (2–6) and enforces sequential gate checks. |
| `stage finish <id> <1-7> [--failed] [--notes] [--tokens JSON] [--cost N] [--conversation C]` | Validates the stage contract (`cog validate`). On pass, advances `current_stage` / `awaiting_gate` cleanly in one pass; on fail, exits 2 with errors. |
| `validate <id> <1-7>` | Checks the stage contract without changing DB state. |

**Stage contracts** (canonical copy lives in `src/cogandcode/core/episodes.py` and each episode `README.md`):

| Stage | Must exist |
| --- | --- |
| 1 research | `research/`: `channel_brief.md`, `pillar_decision.md`, `topic_candidates.md`, `research_dossier.md`; pillar set; topic selected; >= 3 sourced claims (>= 2 sources each); `topic_pick` passed |
| 2 story | `story/`: `story.md`, `script.md`, `direction.md`, `storyboard.json`, `viewer_read.json` (1 cold read); `script_lock` passed with matching SHA-256 hash |
| 3 audio | `script_lock` hash still matches `script.md`; `audio/mix/mix.wav`, passing `mix_report.json`; >= 1 audio asset in DB; plus `voice/words.json`, `voice/voice_timeline.json`, `voice/captions.srt`, `voice_generations` row unless wordless |
| 4 animation & thumbnail | `audio_listen` passed (unless wordless); `animation/shot_plan.md`, `animation/scenes/index.html`, `scenes/data/timeline.js`, `render/final.mp4`, `episode_visuals` row; plus parallel `thumbnail/brief.md`, `designs/main/index.html`, `thumbnail.jpg`, passing `thumbnail_report.json` & thumbnail asset |
| 5 qa & packet | `qa/qa_report.md`, `checks.json`, `auto_findings.json`, `video_review.json` (1 reviewer: `antigravity` OR `claude`), passing `qa_runs` row; plus `publish/metadata.json`, `upload_plan.json`, `approval_packet.md` ready for `final_approval` |
| 6 publish | `final_approval` gate passed; verified `videos` row (unless `publish=none`) and scheduled private upload |
| 7 retro (+7 d) | `retro.md` at episode root |

## Machine checks & audio/scene helpers

Each tool runs cleanly in one pass (exit 0 on pass, 1 on fail):

| Command | What it checks / creates |
| --- | --- |
| `cog-script <script.md> [--write-storyboard storyboard.json]` | Validates beat timings (`<= 180 s`, hook `<= 2.0 s`), VISUAL lines, SSML bans, and auto-generates `storyboard.json` |
| `cog-align <id>` | Uses ElevenLabs native `with-timestamps` timing + local `faster-whisper` `base.en` transcript check; writes `audio/voice/words.json` + `captions.srt` |
| `cog-audio scaffold\|render <id>` | Scaffolds/renders SFX, J-cut ambience, custom BGM score or licensed library tracks, masters `-14 LUFS`, checks word masking (`mix_report.json`) |
| `cog-scene scaffold\|timeline <id> [--three]` | Creates `animation/scenes/` synced to `words.json` + `mix.wav` with `render/brand/` (incl. `characters.js`) & `render/vendor/`, plus starter `shot_plan.md` |
| `cog-qa --episode <id> \| --file <video>` | Full QA suite: export spec, dead frames, silence gaps, caption sync, `hf check`, provenance, `max_hold`, `motion_density`, `sfx_visual_sync`, `thumbnail_spec`, `word_masking` |

## Gates

`gate pass|reject|status <id> [topic_pick|script_lock|audio_listen|final_approval] [--by user|auto] [--note]`

- `--by auto` is refused on a gate in pause mode, so only you can pass those.
- `script_lock` stores the SHA-256 of `script.md`. Audio generation and validation check it.

## Research, topics and decisions

| Command | What it does |
| --- | --- |
| `brief` | The research context from `v_channel_brief`: pillar mix, last 10 Shorts, performance, learnings, recent topics and visuals. |
| `pillar suggest [--episode <id>]` | Picks the pillar deficit against 40/25/20/15 over the last 20 committed Shorts, a performance multiplier (0.7–1.3, only when n ≥ 5), and run rules. `--episode` excludes the episode being planned. |
| `topic add --title T --summary S [--pillar] [--scores JSON] [--episode]` | Adds a candidate. Scores use the 10 rubric criteria (`docs/specs/canonical.md`), each `{"score": 0–10, "evidence": "…"}`; a score without evidence is refused. |
| `topic list <episode>` | That episode's candidates with ids, status and totals. |
| `topic score <topic_id> --scores JSON` | Stores the scores and the weighted total (0–100). |
| `topic similar "<text>" [--episode] [--limit]` | Compares the text with the last 60 real Shorts' topics (dry runs, trials and abandoned episodes excluded) using trigram and OR full-text similarity. It marks matches `too_close` (trigram ≥ 0.40 or FTS ≥ 0.04) or `read_manually` (≥ 0.20 or ≥ 0.015). The thresholds are calibrated by `tests/integration/test_topic_similarity.py`. |
| `topic select <topic_id> <episode> [--override --note]` | Attaches the topic. It refuses a `too_close` match without `--override`, and auto-passes `topic_pick` when that gate is in auto mode. |
| `claim add <episode> --text T --source URL [--source URL…] [--publisher] [--source-title] [--confidence high\|medium\|low] [--beat]` | A fact and its sources, which QA's fact check uses. |
| `claim list <episode>` | The claims table. |
| `claim drop <episode> <claim_id> --reason R` | Removes a wrongly recorded claim, logging the reason in the episode history. Re-add it correctly with `claim add`. |
| `visual check <episode> --frames <png…>` | Optional (the house style is shared on purpose). The measured anti-repetition check: no key frame within 10 bits (dHash) of a key frame of the last 5 Shorts, and no reuse of one Short's palette in most key frames (64-bin colour histogram, overlap ≥ 85 %). It also prints their direction summaries. |
| `visual set <episode> --summary "…" [--frames <png…>] [--characters …]` | Stores the visual fingerprint: a one-paragraph direction summary and the key frames' hashes. |
| `learning list\|add\|update` | Playbook heuristics. Status `rule` needs n ≥ 5. |

## Production records

| Command | What it does |
| --- | --- |
| `asset add <path> --kind K --origin code\|cc0_stem\|elevenlabs\|font_ofl\|cc0_library\|royalty_free_library --licence L [--episode]` | Registers the file's provenance (SHA-256). |
| `voice list` / `voice add --role narrator --name N --voice-id V [--model] [--settings JSON] [--dictionary]` | Single English narrator registry (`voices_one_active_narrator`). Character voice roles are prohibited. |
| `voice record-generation --episode E --voice-db-id N --characters C --credits C --lock-hash H [--reason initial]` | Records a paid single-narrator generation (`--reason` defaults to `initial`). |
| `qa record <episode> --verdict pass\|fail\|escalated [--checks checks.json] [--findings auto_findings.json]` | Stores a QA run and its findings. |
| `qa resolve <episode> --round N --status fixed\|wontfix [--severity S]` | Administrative resolver when an owner explicitly authorizes fixing an earlier finding. |
| `video add <episode> --youtube-id ID --title T [--publish-at UTC] [--privacy] [--receipt JSON]` | Registers an upload and schedules the `+7d` retro due date. |
| `metrics pull [--video ID] [--window 48h\|7d\|28d] [--force]` | Pulls YouTube Analytics through `cog-yt` for every due window. |
| `metrics manual <video> --stayed PCT [--note]` | Stores the Studio-only "stayed to watch" figure. |

## Tests

`.venv\Scripts\pytest.exe -m db` runs the rule tests (pillar rules, topic similarity, script lock, voice table). Each one works in a rolled-back transaction, so the database is left untouched.
