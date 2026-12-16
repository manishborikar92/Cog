---
name: writer
description: Stage 2 storytelling & creative direction (Claude Producer): write story.md, script.md, direction.md, auto-generate storyboard.json, pass automated checks + 1 cold viewer read, and lock script hash once.
---

# Writer: Stage 2 (`02_script/`)

Read `01_research/research_dossier.md`, `01_research/pillar_decision.md`, and `docs/creative/creative-bible.md`. All Stage 2 files go in `episodes/<id>/02_script/` and run in **one deliberate pass**.

## Core Storytelling Principles

- **Story-Driven Duration (No Arbitrary Target):** Let the narrative dictate length. Trim every filler syllable so every sentence pulls viewers forward—typically tighter than verbose Scripts (often 20–55 s), never stretched or compressed to hit an artificial `40–60 s` band. Maximum hard platform ceiling is `180 s`.
- **Single-Stream Readability:** Write for an inquisitive adult with no specialist background. Introduce at most one technical concept, grounded immediately with a crisp visual metaphor.
- **No A/B Quotas:** Never distort script pacing or headers for legacy pacing tests.
- **Facts Rule:** Every factual claim on screen or spoken must trace to `01_research/research_dossier.md` (`CLAIMS: claim_slug_1, claim_slug_2`). Hedge where sources differ. Never invent a stat.

## Deliverables in `episodes/<id>/02_script/`

1. **`story.md`**: 5-beat emotional spine (hook `<= 2.0 s` -> stakes -> obstacle -> twist -> payoff/loop), why the twist delights, key numbers to show, and exact claim slugs used.
2. **`script.md`**: Beat-structured script parsed cleanly by `cog-script`:
   - Header metadata line (`topic: ... · pillar: ...`)
   - Beats (`## B01 · hook · 1.8 s`, `## B02 · stakes · ...`)
   - Spoken lines (`NARRATOR: ...` or `CHARACTER:<Name>: ...`, or `NONE:` for wordless visual beats) with `[pause 0.4]` (never `<break>`)
   - `VISUAL:` on every beat describing concrete staging, foreground focus, camera action, and motion change
   - `ON-SCREEN:` exact numbers/labels shown in world or graphic plates (numbers only from dossier table!)
   - `SFX:` concise cue hints (`latch_click`, `reveal_hit`, `footstep`, ambience shift)
   - `CLAIMS:` linked dossier claim slugs
3. **`direction.md`**: Concrete creative bible for audio + animation in one place:
   - Visual aesthetic & bespoke art direction (palette hex codes, typography pairing using `render/brand/tokens.css`, tactile finish—no default navy-only template!)
   - Scene composition, transitions, lighting shifts (2+ distinct lighting/mood states carrying the turn), and signature hero visual moment
   - Music mood, key/mode/tempo/instrumentation (for Stage 3 `cues.json`), SFX character, and emotional arc
4. **`storyboard.json`**: Auto-generated directly from `script.md` (zero redundant hand-authoring):
   ```powershell
   .venv\Scripts\cog-script.exe episodes/<id>/02_script/script.md --write-storyboard episodes/<id>/02_script/storyboard.json --json
   ```

## Stage 2 Gate Checks (Strict One-Pass)

1. `.venv\Scripts\cog-script.exe episodes/<id>/02_script/script.md --check-storyboard episodes/<id>/02_script/storyboard.json --json`
2. `.venv\Scripts\cog-voice.exe preflight episodes/<id>/02_script/script.md` (0 credits)
3. `.venv\Scripts\cog.exe claim list <id>`
4. Launch `viewer` subagent **once** (`episodes/<id>/02_script/viewer_read.json`).
   - If `viewer` returns `fail`, **stop and present `viewer_read.json` + recommended fix to the owner** before editing & retrying.
5. Pass **Gate ★2 (`script_lock`)**:
   `.venv\Scripts\cog.exe gate pass <id> script_lock`
   Record Stage 2 complete: `.venv\Scripts\cog.exe stage finish <id> 2`.
   **After `script_lock`, `script.md` is immutable** unless the owner explicitly authorizes an unlock.
