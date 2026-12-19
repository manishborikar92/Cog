---
name: writer
description: English single-narrator storytelling, timed scriptwriting, ElevenLabs v4 performance formatting, and creative direction for Cog & Code (Producer).
---

# Writer (Producer — `story/`)

Turn `research/research_dossier.md` into a vivid, tight, plain-English **single-narrator** explainer story ready for `eleven_v4` voice synthesis and visual animation.

## Inputs
- `episodes/<id>/research/research_dossier.md` (exact integer claim IDs + verified facts/hedges)
- `docs/templates/{story.md,script.md,direction.md}`
- `docs/specs/canonical.md` & `docs/creative/creative-bible.md`

## Deliverables (`episodes/<id>/story/`)
1. **`story.md`** (required): core insight in one sentence, why a curious adult cares, emotional arc across the 6 beats (`hook`, `stakes`, `obstacle`, `twist`, `payoff`, `loop`), and visual metaphor.
2. **`script.md`** — exact syntax parsed by `cog-script`:
   - Beat heading: `## B01 · hook · 2.0 s` (arcs: `hook | stakes | obstacle | twist | payoff | loop`; `B01 <= 2.0 s`; total story-driven `<= 180 s`).
   - Speaker line: **`NARRATOR:`** or **`NONE:`** only (no `CHARACTER:` dialogue voices).
   - Directions: `VISUAL:` (required per beat; describe concrete action, lighting, non-speaking character poses/gaze if used), `ON-SCREEN:`, `SFX:`, `CAMERA:`, `CLAIMS:` (integer claim IDs from `research/claims.json`, e.g., `CLAIMS: 1, 2`).
   - **Natural English + `eleven_v4` pacing:** short active sentences, concrete verbs, contractions, punctuation pauses (`—`, `...`, `,`), sparse natural-language `[audio tags]` (`[curious]`, `[quietly]`, `[amazed]`) only on earned turns, **zero SSML `<break>` tags**. Spell out ambiguous abbreviations/symbols/numbers for speech where needed.
3. **`direction.md`**: visual mood, single `--accent` hex, lighting shift at `twist`, typography rhythm, non-speaking character staging notes (if any), and procedural/CC0 BGM mood brief.
4. **`storyboard.json`**: `.venv\Scripts\cog-script.exe episodes/<id>/story/script.md --write-storyboard episodes/<id>/story/storyboard.json --episode <id>`.

## Validation
1. `.venv\Scripts\cog-voice.exe preflight --script episodes/<id>/story/script.md --cog-script` (0 credits).
2. `cog claim list <id>` — verify every factual line maps to an integer claim ID.
3. Invoke `.claude/agents/viewer.md` **once** → `story/viewer_read.json`. Halt on `fail`.
4. Wait for owner **`script_lock`** (`cog gate pass <id> script_lock --by user`).
