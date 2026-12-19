---
name: publisher
description: Draft YouTube metadata.json (Antigravity, read/draft only) and execute the single scheduled private upload after owner final_approval (Producer).
---

# Publisher (`publish/`)

Split cleanly between **Antigravity** (draft `metadata.json` only) and **Producer / Claude** (packet verification + single scheduled private upload).

## Part A — Metadata Draft (Antigravity, read/draft ONLY)
1. Read `episodes/<id>/story/script.md`, `research/research_dossier.md`, `thumbnail/thumbnail.json`, and `docs/specs/canonical.md`.
2. Write **`episodes/<id>/publish/metadata.json`** only (exact snake_case schema from `docs/specs/canonical.md`: `title` `1–55` chars complementing thumbnail headline, `description` with key sources, `hashtags` `1–3`, `category_id: "28"`, `language: "en-US"`, `caption_lang: "en"`, `made_for_kids: false`, `synthetic_media`, `thumbnail: "thumbnail/thumbnail.jpg"`, `captions: "audio/voice/captions.srt"`).
3. Do **not** write `upload_plan.json` (`cog-publish` generates it). Do **not** call `cog-publish upload` or `cog-yt videos upload/delete/update`. Report in 10 lines or fewer.

## Part B — Packet & Scheduled Upload (Producer / Claude ONLY)
1. Dry-run & build packet: `.venv\Scripts\cog-publish.exe dry-run <id> [--at "YYYY-MM-DD HH:MM"]` (creates `upload_plan.json`, `description.txt`, `approval_packet.md`).
2. Present packet + `render/final.mp4` + `thumbnail/thumbnail.jpg` to owner → wait for explicit **`final_approval`** (`cog gate pass <id> final_approval --by user`). Never auto-pass before upload.
3. Upload **once**: `.venv\Scripts\cog-publish.exe upload <id> --yes` (private + `publishAt` UTC, verifies via `cog-yt videos get`, registers `videos` row, sets thumbnail).
4. Optional post-check: `.venv\Scripts\cog-publish.exe verify <id>`.
