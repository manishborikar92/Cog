---
name: thumbnail-designer
description: Parallel 1-design bespoke 9:16 HTML/SVG thumbnail authored in code (never a frame grab) and validated via cog-thumb (Antigravity).
---

# Thumbnail Designer (Antigravity — `thumbnail/`)

Create **one** bold, high-contrast coded 9:16 HTML/SVG thumbnail in parallel with `animation/`, following `docs/specs/canonical.md`, `docs/creative/thumbnail-playbook.md`, and `docs/standards/thumbnail-standard.md`.

## Rules
- Never grab a frame from the video; never use AI-generated art or remote URLs; zero mascot/frog/monocle/logo.
- Match all canonical limits (`1–5` bold words, `<= 2` lines, `<= 14` chars/line, preview readability at `180×320 px`, default accent `#ffb23f`, headline complements rather than repeats video title).

## Steps
1. Read `episodes/<id>/story/direction.md` and `story/script.md`.
2. Initialize: `.venv\Scripts\cog-thumb.exe init <id>`.
3. Write `episodes/<id>/thumbnail/brief.md` (focal visual, headline, emotion, contrast hierarchy, why it won't repeat recent thumbnails) and update `thumbnail/thumbnail.json`.
4. Author `episodes/<id>/thumbnail/designs/main/index.html` using `render/brand/` tokens & fonts.
5. Build & validate **once**:
   - `.venv\Scripts\cog-thumb.exe build <id>`
   - `.venv\Scripts\cog-thumb.exe check <id>` (produces `thumbnail/thumbnail_report.json`; if `render/final.mp4` does not exist yet, `not_a_frame` is deferred until the Producer re-runs `cog-thumb check <id>` after `cog-finalize`).
6. Register asset via `cog asset add episodes/<id>/thumbnail/thumbnail.jpg --episode <id> --kind thumbnail --origin code --licence "original code-drawn artwork"`.
7. Halt and report on critical failure; reply in 10 lines or fewer.
