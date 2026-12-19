# `cog`: episode, manifest, and catalog CLI reference

`cog` (`src/cogandcode/cli/cog.py`) is the **only** write path to `episodes/catalog.json`, per-episode JSON manifests (`episode.json`, `research/claims.json`, `research/topics.json`, `assets.json`, `audio/voice/generations.json`, `qa/history.json`, `metrics.json`), and `config/{narrator.json,learnings.json}`. Claude Code and Antigravity both call it; it uses Python stdlib atomic locked writes (`src/cogandcode/core/store.py`) and owns the stage contracts (`cog validate`).

Run it from the repo root (PowerShell):

```powershell
.venv\Scripts\cog.exe [--json] <group> <command> [options]
```

- `--json` goes **before** the group, and gives machine-readable output.
- It reads secrets (`ELEVENLABS_API_KEY`, `YT_TOKEN_JSON`, `YT_CLIENT_SECRETS_JSON`, plus optional overrides) directly from the gitignored `.env.local`, copied from [`.env.local.example`](../../.env.local.example). Real environment variables win.
- Exit codes:
  - `0`: OK.
  - `1`: usage, lock timeout, validation, or refusal error.
  - `2`: a contract validation failed.

## Index & Preflight

| Command | What it does |
| --- | --- |
| `index rebuild` | Rebuilds `episodes/catalog.json` from all `episodes/*/episode.json` manifests while preserving `archived: true` entries (`ep001`–`ep003`). |
| `index check` | Validates `episodes/catalog.json`, every `episodes/*/episode.json` (detecting catalog drift), `config/narrator.json`, and `config/learnings.json`. |
| `preflight` | Checks `catalog.json`, `config/narrator.json`, `config/learnings.json`, FFmpeg (`libx264`), Node, `agy` and its models, `YT_TOKEN_JSON`, and `.claude/skills` junction. |

## Episodes and stages

| Command | What it does |
| --- | --- |
| `episode new [--kind short\|trial\|dry_run] [--prompt P] [--options JSON] [--duration N] [--pillar A-D]` | Creates `episodes/<YYYY-MM-DD-epNNN>/` (or `tNNN`/`dryNNN`), writes `episode.json` + README contract table, and syncs `episodes/catalog.json`. Numbering increments past existing entries of the same `kind` (so the next Short after archived `ep003-next-short` is `ep004`). No title/topic slug is embedded in the folder name. |
| `episode status <id>` / `episode list [--all]` | State, stage, gates, next action, plus `topic`/`title` summary. Accepts full IDs (`2026-12-20-ep004`) or unique shorthand codes (`ep004`, `ep003`, `dry001`). Archived episodes are read-only (`--all` shows published/archived). |
| `episode resume <id>` | Everything an agent needs to continue: folder, current stage, last runs, gates, options, present files. |
| `episode set <id> [--pillar] [--duration] [--options JSON] [--status]` | Updates `episode.json` and syncs `catalog.json`. Options are merged, not replaced. |
| `episode delete <id> [--yes]` | Removes an obsolete dry run, trial, or abandoned episode from `episodes/catalog.json` and deletes its `episode.json` (never deletes archived episodes or registered uploads). Creative files stay on disk. |
| `stage start <id> <1-7> [--runner claude\|antigravity] [--conversation C] [--notes] [--force]` | Opens a stage run inside `episode.json`. Refuses Antigravity on Claude-only steps (2–6) and enforces sequential gate checks. |
| `stage finish <id> <1-7> [--failed] [--notes] [--tokens JSON] [--cost N] [--conversation C]` | Validates the contract (`cog validate`). On pass, advances `current_stage` / `awaiting_gate`; on fail, exits 2 with errors. |
| `validate <id> <1-7>` | Checks the contract without modifying manifests. |

**Contracts** (canonical copy lives in `src/cogandcode/core/episodes.py` and each episode `README.md`):

| Index | Folder / Role | Must exist |
| --- | --- | --- |
| 1 | `research/` | `channel_brief.md`, `pillar_decision.md`, `topic_candidates.md`, `research_dossier.md`; pillar + topic in `episode.json`; >= 3 sourced claims (>= 2 distinct source URLs) in `research/claims.json`; `topic_pick` passed |
| 2 | `story/` | performance check passes on `script.md` ([voice-direction.md](voice-direction.md)); `story.md`, `script.md`, `direction.md`, `storyboard.json`, `viewer_read.json` (1 cold read); `script_lock` passed with matching SHA-256 hash |
| 3 | `audio/` | `script_lock` hash matches `script.md`; `audio/mix/mix.wav`, passing `mix_report.json`; >= 1 audio asset in `assets.json`; plus `voice/words.json`, `voice/voice_timeline.json`, `voice/captions.srt`, `voice/pacing_report.json` matching `voice/voice.wav`, a passing `voice/delivery_report.json`, and entry in `audio/voice/generations.json` unless wordless |
| 4 | `animation/` & `thumbnail/` | `audio_listen` passed (unless wordless); `animation/shot_plan.md`, `animation/scenes/index.html`, `scenes/data/timeline.js`, `render/final.mp4`, `visual` fingerprint in `episode.json`; plus parallel `thumbnail/brief.md`, `designs/main/index.html`, `thumbnail.jpg`, passing non-deferred `thumbnail_report.json`, and thumbnail asset in `assets.json` |
| 5 | `qa/` & packet | `qa/qa_report.md`, `checks.json`, `auto_findings.json`, `video_review.json` (1 reviewer: `antigravity` OR `claude`), passing entry in `qa/history.json`; plus `publish/metadata.json`, `upload_plan.json`, `approval_packet.md` ready for `final_approval` |
| 6 | `publish/` | `final_approval` gate passed; `video` recorded in `episode.json` (unless `publish=none`) and scheduled private upload |
| 7 | `retro.md` (+7 d) | `retro.md` at episode root |

## Machine checks & audio/scene helpers

Each tool runs cleanly in one pass (exit 0 on pass, 1 on fail):

| Command | What it checks / creates |
| --- | --- |
| `cog-script <script.md> [--write-storyboard storyboard.json]` | Validates beat timings (`<= 180 s`, hook `<= 2.0 s`), VISUAL lines, SSML bans, and auto-generates `storyboard.json` |
| `cog-align <id>` | Uses ElevenLabs native `with-timestamps` timing + local `faster-whisper` `base.en` transcript check; writes `audio/voice/words.json` + `captions.srt` |
| `cog-audio scaffold\|render <id>` | Scaffolds/renders SFX, J-cut ambience, custom BGM score or licensed library tracks, masters `-14 LUFS`, checks word masking (`mix_report.json`) |
| `cog-scene scaffold\|timeline <id> [--three]` | Creates `animation/scenes/` synced to `words.json` + `mix.wav` with `render/brand/` (incl. `characters.js`) & `render/vendor/`, plus starter `shot_plan.md` |
| `cog-qa --episode <id> \| --file <video>` | Full QA suite: export spec, dead frames, silence gaps, caption sync, `hf check`, provenance (`assets.json`), `max_hold`, `motion_density`, `sfx_visual_sync`, `thumbnail_spec`, `word_masking` |

## Gates

`gate pass|reject|status <id> [topic_pick|script_lock|audio_listen|final_approval] [--by user|auto] [--note]`

- `--by auto` is refused on a gate in pause mode, so only you can pass those.
- `script_lock` stores the SHA-256 of `script.md`. Audio generation and validation check it.

## Research, topics and decisions

| Command | What it does |
| --- | --- |
| `brief` | Channel context built from `episodes/catalog.json` and `config/learnings.json`: pillar mix, last 10 Shorts, performance, learnings, recent topics and visuals. |
| `pillar suggest [--episode <id>]` | Picks the pillar deficit against 40/25/20/15 over the last 20 real Shorts, performance multiplier (0.7–1.3 when n >= 5), and run rules. |
| `topic add --title T --summary S [--pillar] [--keywords] [--concepts] [--scores JSON] [--episode]` | Adds a candidate to `research/topics.json` (or `config/topic_backlog.json`). Scores use the 10 rubric criteria (`docs/specs/canonical.md`), each `{"score": 0–10, "evidence": "…"}`. |
| `topic list <episode>` | That episode's candidates with ids, status and totals. |
| `topic score <topic_id> --scores JSON [--episode]` | Stores scores and weighted total (0–100). |
| `topic similar "<text>" [--episode] [--limit]` | Compares against the last 60 real Shorts in `episodes/catalog.json` (pure-Python trigrams + stemmed token Jaccard + keyword overlap; dry runs & abandoned excluded). Flags `too_close` or `read_manually`. Calibrated by `tests/integration/test_topic_similarity.py`. |
| `topic select <topic_id> <episode> [--override --note]` | Attaches the topic to `episode.json`, syncs `catalog.json`, refuses `too_close` without `--override`, and auto-passes `topic_pick` in auto mode. |
| `claim add <episode> --text T --source URL [--source URL…] [--publisher] [--source-title] [--confidence high\|medium\|low] [--beat]` | Appends a sourced claim to `research/claims.json`. |
| `claim list <episode>` | Lists recorded claims. |
| `claim drop <episode> <claim_id> --reason R` | Removes a wrongly recorded claim from `research/claims.json`, logging the reason in `episode.json`. |
| `visual check <episode> --frames <png…>` | Compares key frames against the last 5 Shorts' hashes in `catalog.json` (dHash >= 10 bits, palette overlap < 85%). |
| `visual set <episode> --summary "…" [--frames <png…>] [--characters …]` | Stores the visual fingerprint in `episode.json` and syncs summary/hashes to `catalog.json`. |
| `learning list\|add\|update` | Manages `config/learnings.json`. Status `rule` needs n >= 5. |

## Production records

| Command | What it does |
| --- | --- |
| `asset add <path> --kind K --origin code\|cc0_stem\|elevenlabs\|font_ofl\|cc0_library\|royalty_free_library --licence L [--episode]` | Registers SHA-256 provenance in `episodes/<id>/assets.json` (or `config/assets.json`). |
| `voice list` / `voice add --role narrator --name N --voice-id V [--model] [--settings JSON] [--dictionary]` | Single English narrator config in `config/narrator.json`. Character voice roles are prohibited. |
| `voice record-generation --episode E [--voice-db-id N] --characters C --credits C --lock-hash H [--reason initial]` | Appends the paid single-narrator generation record to `audio/voice/generations.json`. |
| `qa record <episode> --verdict pass\|fail\|escalated [--checks checks.json] [--findings auto_findings.json]` | Appends a QA run and findings to `qa/history.json`. |
| `qa resolve <episode> --round N --status fixed\|wontfix [--severity S]` | Administrative resolver when an owner explicitly authorizes resolving an earlier finding. |
| `video add <episode> --youtube-id ID --title T [--publish-at UTC] [--privacy] [--receipt JSON]` | Records upload in `episode.json`, syncs `catalog.json`, and schedules the `+7d` retro due date. |
| `metrics pull [--video ID] [--window 48h\|7d\|28d] [--force]` | Pulls YouTube Analytics via `cog-yt` into `episodes/<id>/metrics.json` and syncs `metrics_7d` to `catalog.json` (never modifies archived folders). |
| `metrics manual <video> --stayed PCT [--note]` | Stores the Studio-only "stayed to watch" metric. |

## Tests

`.venv\Scripts\pytest.exe -m "not slow"` runs all unit and JSON-store integration tests cleanly with zero external database dependency.
