# Thumbnail standard (Stage 4 parallel)

**Status:** binding. Thumbnail creation runs in **parallel with Stage 4 animation** under `04_thumbnail/` (`thumbnail-designer` skill + `cog-thumb`). Never extract or crop a video frame.
**Knowledge base:** [thumbnail playbook](../creative/thumbnail-playbook.md) · **Related:** [QA standard](qa-standard.md) · [metadata standard](metadata.md)

## 1. Deliverables (`04_thumbnail/`)

| Item | Requirement |
| --- | --- |
| Folder & Design | `04_thumbnail/brief.md`, one strong composition in `04_thumbnail/designs/main/index.html` |
| Outputs | `04_thumbnail/thumbnail.jpg`, `04_thumbnail/thumbnail_report.json` (non-deferred passing verdict), plus `assets` row (`cog asset add`) |
| Runner | Antigravity (`cog-agy turn <id> thumbnail-designer`), one focused pass |
| Media Rule | 100% code-drawn HTML/CSS/SVG using vendored fonts; zero AI images, remote URLs, or narrator mascot/logo |

## 2. One-Concept Process

1. **Brief (`brief.md`):** core curiosity gap, visual subject, stark palette contrast, working title pairing (honest to the video).
2. **Design (`designs/main/index.html`):** build ONE cohesive 9:16 composition at **1080×1920** (mark `data-thumb="subject"` and optional `data-thumb="headline"`, `<= 3` focal visual elements, headline `1–5` words max inside `y 6–80%`).
3. **Build & Verify (`cog-thumb build <id>` & `cog-thumb check <id>`):** renders JPEG (`1080–2160 px` wide, `<= 2 MiB`, 9:16), checks contrast, safe zone, legible headline luminance at 180 px width, subject isolation, and anti-repeat dHash/palette check against prior thumbnails (`cog-thumb` checks both `04_thumbnail/` and historical `07_thumbnail/`).
4. **Register & Handoff:** `cog asset add episodes/<id>/04_thumbnail/thumbnail.jpg --episode <id> --kind thumbnail --origin code --licence "..."`. Owner reviews the finished thumbnail alongside `render/final.mp4` at Gate ★3 (`final_approval`).

`cog-qa` automatically merges `cog-thumb check` into `05_qa/checks.json` at Stage 5. If `cog-thumb check` fails critically, stop and report recommended fix in one concise block—never loop blind redesigns.
