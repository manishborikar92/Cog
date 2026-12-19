---
name: producer
description: End-to-end Producer orchestrating the Cog & Code functional pipeline (research -> story -> audio -> animation/thumbnail -> qa -> publish -> retro) in strict one-pass execution.
---

# Producer — End-to-End Short Workflow

Orchestrate one **Cog & Code (`@cogandcode`)** English Short cleanly in a single pass. Follow `AGENTS.md` and `docs/specs/canonical.md`. Never auto-retry, add AI audio review, or duplicate video reviewers.

## Workflow (Exact CLI Syntax)

1. **Preflight & Bootstrap**
   - `.venv\Scripts\cog-conductor.exe preflight`
   - `.venv\Scripts\cog-conductor.exe start --plan <run_plan.json>` (creates `episodes/<YYYY-MM-DD-epNNN>/`, `episode.json`, `research/channel_brief.md`, `research/pillar_decision.md`, and syncs `episodes/catalog.json`)
2. **Research (`research/`, Antigravity `researcher`)**
   - `.venv\Scripts\cog-agy.exe run <id> 1 --no-finish` → `research/topic_candidates.md`
   - Present 3 crisp pitches to owner → **Gate: `topic_pick`** (`cog gate pass <id> topic_pick --by user`, plus `cog topic select <tid> <id>` & `cog episode set <id> --pillar <P>`)
   - `.venv\Scripts\cog-agy.exe turn --skill researcher --episode <id> --message "Write research/research_dossier.md and record >=3 claims (>=2 independent sources each) via cog claim add."`
   - Spot-check core twist claims, then `cog stage finish <id> 1`
3. **Story (`story/`, Producer + Claude `viewer`)**
   - `cog stage start <id> 2 --runner claude`
   - Follow `.claude/skills/writer/SKILL.md`: author `story/story.md`, `story/script.md`, `story/direction.md` using `docs/templates/`.
   - `.venv\Scripts\cog-script.exe episodes/<id>/story/script.md --write-storyboard episodes/<id>/story/storyboard.json --episode <id>`
   - `.venv\Scripts\cog-voice.exe preflight --script episodes/<id>/story/script.md --cog-script` (0 credits)
   - Invoke `.claude/agents/viewer.md` **once** → `story/viewer_read.json`. Halt if `verdict == "fail"`.
   - **Gate: `script_lock`** (`cog gate pass <id> script_lock --by user` — locks SHA-256 hash)
   - `cog stage finish <id> 2`
4. **Audio (`audio/`, Producer — single `eleven_v4` run, measured delivery, no AI audio reviewer)**
   - `cog stage start <id> 3 --runner claude`
   - Follow `.claude/skills/audio-producer/SKILL.md`: run `cog-voice generate` **once** (unless `wordless`), `cog-align <id>`, `cog-audio scaffold <id>` → fill `cues.json` → `cog-audio render <id>`.
   - `python -m cogandcode.audio.pacing --episode <id>` right after the take (opens the pauses, 0 credits; writes `voice/pacing_report.json`), then `cog-align`, cues and the mix.
   - `python -m cogandcode.audio.delivery --episode <id>` → `audio/voice/delivery_report.json` (must pass; stage 3 validation requires it).
   - Halt immediately on transcript/script/delivery/mastering failure; a retake needs the owner's yes.
   - `cog stage finish <id> 3`
   - **Gate: `audio_listen`** (Owner listens to `audio/mix/mix.wav` before animation begins; skipped if `wordless`).
5. **Animation & Parallel Thumbnail (`animation/` & `thumbnail/`)**
   - `cog stage start <id> 4 --runner claude`
   - Launch thumbnail in parallel: `.venv\Scripts\cog-agy.exe turn --skill thumbnail-designer --episode <id> --message "Build thumbnail/ for <id> per thumbnail-designer skill."`
   - Follow `.claude/skills/animator/SKILL.md`: `cog-scene scaffold <id> [--three]`, bespoke HTML/SVG/GSAP (+ `kit/brand/characters.js` for non-speaking characters), `hyperframes check --json`, 1 `snapshot --review`, 1 `--quality delivery` render, `cog-finalize --episode <id>`, `cog visual set <id> --summary "..."`.
   - Re-run `.venv\Scripts\cog-thumb.exe check <id>` **after** `cog-finalize` so `not_a_frame` clears `deferred` before `cog stage finish <id> 4`.
   - `cog stage finish <id> 4`
6. **QA, Single Video Review & Publish Packet (`qa/` & `publish/`)**
   - `cog stage start <id> 5 --runner claude`
   - `.venv\Scripts\cog-qa.exe --episode <id>` → `qa/checks.json`, `qa/auto_findings.json`.
   - Run **one** AI video reviewer (never both) → `qa/video_review.json`:
     - Default: `.venv\Scripts\cog-agy.exe turn --skill video-reviewer --episode <id> --message "Review render/final.mp4 natively and write qa/video_review.json."`
     - Fallback (only if Antigravity unavailable): `.claude/agents/frame-reviewer.md`.
   - Record QA (`.venv\Scripts\cog.exe qa record <id> --verdict pass|fail --checks episodes/<id>/qa/checks.json --findings episodes/<id>/qa/auto_findings.json`), write `qa/qa_report.md`. Halt if any blocker/major fails.
   - `.venv\Scripts\cog-agy.exe turn --skill publisher --episode <id> --message "Draft publish/metadata.json for <id> (do not upload)."`
   - `.venv\Scripts\cog-publish.exe dry-run <id> [--at "YYYY-MM-DD HH:MM"]` (writes `upload_plan.json` & `approval_packet.md`).
   - `cog stage finish <id> 5`
   - **Gate: `final_approval`** (Owner always reviews & approves before upload).
7. **Publish (`publish/`, Producer)**
   - After explicit `cog gate pass <id> final_approval --by user`:
   - `cog stage start <id> 6 --runner claude`
   - `.venv\Scripts\cog-publish.exe upload <id> --yes` (unless `publish=none`; verifies private + `publishAt` and registers `videos` row).
   - `cog stage finish <id> 6`
8. **Retro (`retro.md`, +7d, Antigravity)**
   - `.venv\Scripts\cog-agy.exe run <id> 7`
