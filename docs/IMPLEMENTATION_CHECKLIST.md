# Implementation checklist: Cog & Code Shorts system

This checklist tracks the build against the approved plan ("Cog & Code Shorts System — Architecture & Implementation Plan", rev 44, 2026-12-08).

**Run decisions (2026-12-08)**

- **Trial:** Phase 0 (trial) is skipped at your request. Its working parts move into `audio_kit/` and `render/lib/`, and then `trials/` is deleted.
- **Paid and public steps:** the run stops before any of them. These are ElevenLabs Voice Design and generation, and any YouTube upload or schedule. You approve each one.
- **Antigravity:** you update and sign in to agy yourself. Until then, I build and test the wrapper's refusal and validation paths. The live smoke test stays pending.
- **Machine-level fixes:**
  - The BOM in `~/.gemini/config/skills.json` gets fixed, and a backup is kept.
  - The AI-media skills (media-use, style-sampling) are blocked by project rules. They are not uninstalled.

**Legend:**

- `[x]` done and verified.
- `[~]` built and verified as far as possible; one step is waiting on you (marked **gate**).
- `[ ]` not done.

---

## Phase 1: Foundation and database

**Tasks**

- [x] `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` (GEMINI forwards to AGENTS)
- [x] Folder skeleton: `episodes/`, `render/`, `audio_kit/`, `scripts/qa/`, `db/migrations/`, `db/exports/`, `docs/{strategy,creative,standards,reference,archive/research}`
- [x] `.agents/skills/` holds one skill per role (9 skills, valid frontmatter). `.claude/skills` is a directory junction to it.
- [x] `cogandcode` database, `cogandcode_app` role (non-superuser), extensions `pg_trgm`, `pgcrypto`, `citext`; PUBLIC privileges revoked
- [x] `.env` with `DATABASE_URL` (gitignored, checked with `git check-ignore`)
- [x] `db/migrations/001_init.sql`: schema v1 (all plan tables) and the views `v_channel_brief`, `v_recent_visuals`, `v_open_episodes`, `v_short_performance`; six style families seeded
- [x] `scripts/cog.py`:
  - `db migrate|backup|restore-test|status|export`, `preflight`
  - `episode new|status|list|set|resume` (stage advance happens in `stage finish` when the contract passes)
  - `validate` (contracts for stages 1–9)
  - `gate pass|reject|status`
  - `stage start|finish`
  - `asset add`, `voice`, `qa record`, `video add`, `learning`
  - `topic add|score|similar|select`, `claim`, `brief`, `pillar suggest`, `visual set|check`
  - `metrics pull|manual` (the yt_cli argument fix is in Phase 2)
- [x] `scripts/agy_run.py`: accepts stages 1–4, 8 and retro only. Validates every result with `cog stage finish`.
- [x] Antigravity permission allow-list (`.agents/antigravity/permissions.json`, installed with a backup). Text stages and publishing only. Never `--dangerously-skip-permissions`.
- [x] Fix the BOM in `~/.gemini/config/skills.json` (backup `skills.json.bom-backup`)
- [x] Docs restructure. Old docs are split into `strategy/channel.md`, `creative/brand-core.md`, `standards/export-spec.md`, `standards/asset-policy.md`, `reference/*` (PowerShell) and `SETUP.md`. The two research reports are archived with the banner. The six superseded files are deleted, and the reference in `elevenlabs_cli.py` is updated.
- [x] `scripts/requirements.txt` (psycopg, numpy, scipy, soundfile, manim, PyYAML) and `.gitignore` (episode renders, WAV masters, `db/exports/`; the trial rules are removed in Cleanup)

**Verification**

- [x] `cog db migrate` on the empty database applies v1. A second run is a no-op ("nothing (up to date)").
- [x] `cog db backup` writes a `pg_dump -Fc` file (62,569 bytes). `cog db restore-test` restores it into a scratch database, and every row count matches.
- [x] `cog episode new` makes a dummy episode: a database row plus a folder from the template. `cog validate` fails on the empty stage (exit 2) and passes once the contract files exist.
- [~] Claude Code lists the project skills through the junction. The junction resolves to `.agents/skills`, and all 9 `SKILL.md` frontmatters parse with names that match their folders. **gate:** a live listing needs a new Claude Code session (the headless `claude` CLI on this machine is not signed in).
- [ ] **gate:** agy lists the project skills (needs your agy update).
- [x] `agy_run.py` refuses stages 5–7 with a clear message (exit 3). `cog stage start --runner antigravity` refuses them too (exit 1).
- [ ] **gate:** `agy_run.py` runs a trivial text stage live (needs your agy update). The dry run builds the correct command.

## Phase 2: Knowledge and decisions

**Tasks**

- [x] Strategy, storytelling and standards docs: `strategy/decision-rules.md`, `creative/storytelling.md` (script format, script gates), plus the Phase 1 standards
- [x] `v_channel_brief` in use (`cog brief`). `cog metrics pull` wraps `yt_cli.py analytics videos --video-id …` (a new filter, accepted by the live Analytics API) and writes `metric_snapshots`.
- [x] Analyst skill (stages 1–2): deficit score, bounded performance multiplier, pillar rules. `pillar suggest` now counts in-production Shorts, so the buffer doesn't repeat a pillar.
- [x] Researcher skill (stage 3) with the 7-criterion scoring rubric. `cog topic score` computes the weighted total. `topic list` and `claim drop` were added for corrections without SQL.
- [x] Writer skill (stage 4): story.md, script.md, storyboard.json, script gates. `cog gate pass script_lock` stores the script hash. `scripts/cogscript.py` parses the beat format, and `elevenlabs_cli.py preflight --cog-script` sends only spoken lines.
- [x] pg_trgm and full-text anti-repetition. `cog topic similar` checks against the last 60 real Shorts (dry runs, trials and abandoned episodes excluded), with calibrated thresholds.
- [x] Stage 4 no longer requires the lock (the lock gates stage 5). Stage 5 checks that the lock hash still matches.

**Verification**

- [x] Claude dry-ran stages 1–4 on a real topic (`2026-12-08-dry002-phase2-text-stages`, "Why gas pump nozzles shut off by themselves"). It wrote all files, 3 scored topics, and 7 claims from 3 verified sources. The 0-credit preflight passed (536 characters). It stopped at `script_lock` (`awaiting_gate`). The contract caught a missed duration on the first try. No paid calls were made.
- [x] `cog topic similar` flags a planted near-duplicate (`too_close`), sends a loose paraphrase to `read_manually`, passes a distinct topic, and ignores dry-run topics (`tests/test_topic_similarity.py`).
- [x] Pillar rules (`tests/test_pillar_rules.py`) and the script-lock hash (`tests/test_script_lock.py`) pass. `tests/run_all.py` runs them all.
- [ ] **gate:** the same dry run by Antigravity (after your agy update).

## Phase 3: Audio system

**Tasks**

- [x] `audio_kit/` SFX library, promoted from the trial and extended to the plan's families: mechanical, UI, transitions, impacts and reveal hits, nature and ambience, digital (38 generators + identity)
- [x] BGM engine with mood presets (key, tempo, instruments, energy curve), at least 3 presets mapped to families (5 presets, one per family)
- [x] Sonic identity: the Cog motif (brass-and-cyan timbre, 3–5 notes) and the reveal-hit timbre
- [x] Mixer: an FFmpeg filtergraph with voice high-pass, sidechain ducking (about -10 dB), SFX bus limiter, -14 LUFS / ≤ -1 dBTP, 48 kHz stereo
- [x] `elevenlabs_cli.py` cast mode: reads speaker tags and generates every line with its voice in one locked run, writes the timeline and captions. Voice Design commands added (`voices design`, `voices save-design`, checked against the current API docs).
- [x] Voices table workflow (`cog voice add|list`; only one active narrator)
- [x] Episode audio build `audio_kit.build` (scaffold → cues.json → SFX, BGM, mix, asset rows; follows `voice_timeline.json` when present)

**Verification**

- [x] Listening pack rendered: 30 SFX, 3 BGM presets, the motif, a listening index (121 clips: 38 SFX × 3 seeds, 5 presets, motif, reveal hit; `audio_kit/out/listening/index.html`)
- [x] Mixer test on a stand-in voice stem. Measured ducking ≥ 8 dB under voice, loudness -14 ±0.5 LUFS, TP ≤ -1 dBTP. (`tests/test_audio_mixer.py`: 10.6 dB, -14.0 LUFS, -3.2 dBTP; the dry002 episode build: 10.5 dB, -14.0 LUFS, -3.4 dBTP)
- [x] Cast mode `--dry-run` parses a multi-speaker script and estimates credits (0 credits spent) (`tests/test_cast_offline.py`, which also checks voice assembly, pauses, wordless beats and beat windows)
- [x] One-active-narrator rule (`tests/test_voice_table.py`, rolled back)
- [ ] **gate (paid):** narrator Voice Design previews, then your pick, then `cog voice add`
- [ ] **gate (paid):** one 20 s narrated sample

## Phase 4: Animation foundation

**Tasks**

- [x] `render/` holds a pinned HyperFrames project: `package.json` pins hyperframes 0.10.23, gsap 3.15.0, three 0.187.0 and the fonts. `npm run vendor` copies them into `vendor/` and `brand/fonts/`.
- [x] Brand core: tokens, type ramp, finish pass (`render/brand/tokens.css`, `finish.css`). The 8 OFL font files are registered (`cog asset add --origin font_ofl`).
- [x] Kinetic caption engine (`render/brand/captions.js`): it is driven by `voice_timeline.json` or the beat timings, and colours are resolved to hex so GSAP can tween them.
- [x] Safe-zone guard overlay (`render/brand/safezone.html`; top 200, bottom 420, right 140, left 60 px), mounted by `scenes.py init --guides`
- [x] Character rig toolkit (`render/lib/rig.js`): bones from `data-pivot`, blink and auto-blink, look-at, breathe, mouth shapes and talk, squash and stretch, hop
- [x] `render/lib/` primitives:
  - camera rig and parallax (`camera.js`)
  - paper and grain filters (`paper.js`)
  - seeded particles (`particles.js`)
  - counters (`counter.js`)
  - gear-iris (`gear-iris.js`)
  - diagrams (`diagrams.js`)
  - springs and gears (`springs.js`)
  - `CC.register`, seeded randomness and noise (`rand.js`)
- [x] Families: Illustrated Diorama (from the trial), Blueprint Cutaway, Editorial Paper. Each is a package with a palette, materials, camera grammar, transitions, character look, BGM preset and rules (`render/families/<name>/family.json`). Documented in `docs/creative/style-families.md`.
- [x] `scripts/scenes.py`: `kit`, `init` (the episode animatic from the storyboard), `data`, `sync` and `styletest`. Each project is self-contained, with the kit copied in and `KIT.json` recording its source revision.
- [x] Animator skill procedure (`.agents/skills/animator/SKILL.md`), plus the kit and workflow in `docs/reference/hyperframes.md`

**Verification**

- [x] One 6–8 s 9:16 style test per family (7.0 s each), each with an on-screen character and captions.
  - `hyperframes check` shows 0 errors for all three. The only warnings are an intended shoulder pivot and HyperFrames' stricter TikTok/Shorts safe-area heuristics.
  - Frames were reviewed, and the defects fixed: an overlapping counter, a fill appearing before its outline, an off-edge strip, overlapping caption cues and missing rig parts.
  - The episode animatic (`scenes.py init` on the dry run) also shows 0 errors.
- [x] Seek-determinism test (`tests/test_seek_determinism.py`): identical frames when seeked in a different order, for both the Three.js fixture and the GSAP diorama style test.
  - The GSAP order dependence was found and fixed: `CC.register` now primes each timeline.
- [x] Spec pass on the style-test renders. `scripts/qa/check_spec.py --draft` passes for all three: 1080×1920, H.264 yuv420p, constant 60 fps, 7.0 s. Delivery mode correctly rejects a draft (profile, GOP, b-frames, bitrate, no audio).
- [ ] **gate:** you approve the channel look (Checkpoint D). The draft renders for all five families are in `render/families/<name>/style-test/out/draft.mp4`.

## Phase 5: QA and publishing

**Tasks**

- [x] `scripts/qa/` suite (`run_qa.py`; results go to `07_qa/checks.json` and `auto_findings.json`, and the reviewer records the round in `qa_runs` with `cog qa record`). It checks:
  - export spec (`check_spec.py`)
  - loudness
  - duration
  - dead frames (black and frozen)
  - audio gaps
  - caption sync
  - safe zones and legibility (from `hyperframes check`)
  - asset provenance (remote URLs, unregistered media)
  - loop seam
- [x] QA Reviewer skill (fresh context; hook, mute, narrative, fact, craft, audio and phone tests), plus `docs/standards/qa-standard.md`
- [x] Publisher skill, metadata rules (`docs/standards/metadata.md`), the `08_publish/metadata.json` schema and the approval gate.
  - `scripts/publish.py` (`plan`, `dry-run`, `upload`) builds the packet and the private, scheduled upload, and refuses to upload before `final_approval`.
  - Antigravity's allow-list now includes `publish.py` and denies `scenes.py`. Re-run `agy_run.py install-permissions` to apply it.
- [x] `scripts/qa/finalize.py`: FFmpeg delivery encode (H.264 High, yuv420p, BT.709, GOP 30, bf 2, VBR about 12 Mbps with a 16M maxrate, AAC-LC 384k, faststart, no edit list)

**Verification**

- [x] The QA suite passes a clean style-test render: the diorama draft plus a procedural mix, run through `finalize.py`. All 31 checks pass, at −14.5 LUFS and 0 hyperframes errors.
- [x] The QA suite catches planted defects (`tests/test_qa_suite.py`), each on the check that names it: wrong fps → `frame_rate`, a loudness miss → `loudness`, a black stretch → `black_frames`, a silence gap → `silence_gaps`, caption drift → `caption_drift`, a remote media URL → `remote_urls`.
- [x] The publish dry run converts IST to UTC correctly, across midnight and the year boundary, and makes no API write. `yt_cli` runs with no credentials at all, the payload is private with the UTC `publishAt`, and upload is refused without approval (`tests/test_publish_dry_run.py`).

## Phase 6: Orchestration

**Tasks**

- [x] Conductor skill (`.agents/skills/conductor/SKILL.md`) and `scripts/conductor.py`: `plan` (options, gate modes, runners and notes from the prompt), `preflight` (merges `cog preflight` with the tool, kit and key checks for the stages planned) and `start` (creates the episode and writes `run_plan.json`). Resume comes from `cog episode resume`, which honours `stop_after`.
- [x] Routing table. Antigravity gets only 1–4, 8 and retro. Audio, animation, VFX and QA always stay with Claude: `conductor.py` declines them with a note, and both `cog stage start` and `agy_run.py` refuse them.
- [x] `docs/PROMPT_BOOK.md` (control phrases, standard prompts, recovery, maintenance)
- [x] `docs/SETUP.md` finalized (PowerShell-first; verification uses `conductor.py preflight` and `tests
un_all.py`)
- [x] Families: Micro-world Characters and Live Interface, each with a style test and a section in `docs/creative/style-families.md`

**Verification**

- [x] Full pipeline in "stop before audio" mode from prompt #2 ("Make a Short about a hidden everyday mechanism. Stop before audio."), as episode `2026-12-08-ep001-hidden-mechanism`.
  - `conductor.py plan` gave stages 1–4 on Claude with `stop_after` 4; preflight passed; `conductor.py start` created the row, the folder and `run_plan.json`.
  - Stages 1–4 validated on attempt 1. `topic_pick` passed in auto mode through `cog topic select`.
  - `episode resume` reports "stopped after stage 4". `cog stage start … 5` is refused while `script_lock` is pending, and stage 6 is refused out of order.
- [x] Routing test (`tests/test_conductor_routing.py`): "use Antigravity for audio and animation" is declined for those stages with a one-line note, and `cog stage start` and `agy_run.py` refuse Antigravity for 5–7.
- [x] Both new family style tests pass `hyperframes check` (0 errors; warnings weighed: an intended shoulder pivot, safe-area heuristics, a short-lived counter sign). Frames reviewed and fixed (an arm hidden by the gate, a mark over a label, a viewer covering a card). Both draft renders pass `check_spec.py --draft`.

## Phase 7: First Short (system test)

**Tasks**

- [x] Stages 1–4 for a real episode (`2026-12-08-ep001-hidden-mechanism`, "Why your seatbelt locks when you yank it", topic 40, score 82.5): analysis, pillar A, research (7 claims; every key mechanism claim has two independent sources, and the numbers come from 49 CFR 571.209), story, script (48 s, 121 words), storyboard
- [ ] **gate:** script lock (hash stored). It is in pause mode: you read `04_script/script.md` and run `cog gate pass 2026-12-08-ep001-hidden-mechanism script_lock`.
- [x] Style brief (`06_animation/style_brief.md`: Blueprint Cutaway, navy, the two-path split shot) passes `cog visual check`, and the fingerprint is stored. The animatic was built on the beat timings with the stand-in voice mix (−14.0 LUFS), before any paid voice: `06_animation/animatic/animatic.mp4`.

**Verification**

- [x] All contract validations pass through stage 4 (`cog validate` 1–4). The animatic passes `hyperframes check` (0 errors; warnings are the placeholder cards' TikTok-edge heuristics and an empty frame 0, which the real scenes replace) and `check_spec.py --draft` (48.05 s).
- [ ] **gate (paid):** voice generation, then audio, final animation, QA, then **gate (public):** your approval, a scheduled private upload, verification, the videos row, and the 48 h retro

## Cleanup and handover

- [x] Reusable trial pieces are promoted: the SFX DSP into `audio_kit/dsp.py` and `sfx.py`, the paper filters into `render/lib/paper.js`, the diorama look into the Illustrated Diorama family, plus `gear-iris.js`, `counter.js` and the camera keys in `camera.js`. Sounds specific to the trial's scene (a cat chirp, claw scrabble, the nozzle whistle) were left out on purpose; `valve_hiss`, `ui_pop` and `latch_click` cover them.
- [x] Nothing outside `trials/` referenced it: a grep of code, docs and config, plus a database check (no asset rows point there). Provenance comments naming it were reworded. `trials/` (116 MB, untracked) is deleted, and it had no `.gitignore` rules left. The dry-run episodes are marked `abandoned` through `cog` and kept as Phase 1–3 evidence. The script-lock test now reads `tests/fixtures/lock_episode/`.
- [x] Final docs map (`AGENTS.md`, with the repository layout updated). The system walkthrough is in `docs/SYSTEM_GUIDE.md`: prompts, the workflow, gates and where every file is stored.
- [x] Final verification sweep against this checklist and the plan (2026-12-08):
  - `tests\run_all.py`: all 10 tests pass, with the pillar test running again rather than skipping.
  - `conductor.py preflight` passes.
  - Every task and verification item is ticked. The only open items are owner gates: the Antigravity live tests after your agy update, the paid voice steps, Checkpoint D, the script lock, and the paid and public steps of the first Short.
