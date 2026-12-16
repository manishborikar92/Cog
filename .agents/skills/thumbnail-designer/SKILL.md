---
name: thumbnail-designer
description: Stage 4 parallel thumbnail design (Antigravity, one design): write 04_thumbnail/brief.md, craft one bold code-drawn 9:16 HTML/SVG thumbnail in 04_thumbnail/designs/main/index.html, render thumbnail.jpg and validate once via cog-thumb.
---

# Thumbnail Designer: Stage 4 Parallel (`04_thumbnail/`)

Read `AGENTS.md`, `GEMINI.md`, `02_script/direction.md`, `02_script/script.md`, `01_research/research_dossier.md`, `docs/standards/thumbnail-standard.md`, and `docs/creative/thumbnail-playbook.md`. Check recent episode thumbnails so titles, compositions, and colour palettes never repeat back-to-back.

## Rules

1. **One sharp concept, never three concepts or a video still:** Spend all craft budget on a single bespoke composition in `episodes/<id>/04_thumbnail/designs/main/index.html`.
2. **Code-drawn HTML/SVG only:** Build bold geometry, custom illustration, crisp display typography (`Space Grotesk` / `Inter` / `JetBrains Mono` from `render/brand/fonts/`), lighting gradients, and tactile contrast cleanly in code. Zero AI-generated images, zero remote URLs, zero narrator mascot/logo.
3. **Curiosity + Instant Phone Readability:** Max `<= 3` focal elements, at most 3 bold words (only if text adds unmistakable punch beyond the picture), strong contrast silhouette readable at `160 px` height, clean margins inside YouTube Shorts safe zones.

## One-Pass Workflow (`04_thumbnail/`)

1. Write **`04_thumbnail/brief.md`**: the visual question/curiosity gap, focal subject hierarchy, contrast palette, and why this avoids repeating recent thumbnails.
2. Author **`04_thumbnail/designs/main/index.html`** (`1080×1920` viewport, self-contained HTML/CSS/SVG referencing local fonts only).
3. Render JPEG and run automated checks once:
   ```powershell
   .venv\Scripts\cog-thumb.exe build <id>
   .venv\Scripts\cog-thumb.exe check <id> --json
   ```
   This emits `04_thumbnail/thumbnail.jpg` (`<= 2 MB`, `1080×1920`) and `04_thumbnail/thumbnail_report.json` (`verdict: "pass"`).
4. Register the generated thumbnail asset in PostgreSQL:
   ```powershell
   .venv\Scripts\cog.exe asset add episodes/<id>/04_thumbnail/thumbnail.jpg --episode <id> --kind thumbnail --origin code --licence "original HTML/SVG thumbnail"
   ```
5. Validate: `.venv\Scripts\cog.exe validate <id> 4` (or check `cog-thumb check <id>` passes; `animator` completes Stage 4). If `cog-thumb check` fails critically, stop and report exact finding + fix in `<= 10` lines rather than looping.
