# Thumbnail Standard

All dimensions, word/char caps, phone preview size, and anti-repeat thresholds live **once** in **[docs/specs/canonical.md](../specs/canonical.md#thumbnail-spec)**.

- Authored in parallel with `animation/` under `episodes/<id>/thumbnail/` using `cog-thumb init <id>` → `thumbnail/brief.md`, `thumbnail/thumbnail.json`, `thumbnail/designs/main/index.html` → `cog-thumb build <id>` → `cog-thumb check <id>`.
- Code-drawn HTML/SVG only using `render/brand/` tokens & fonts; never a video frame grab, zero AI-generated art, zero mascot/logo.
- Anti-repeat checks compare against active `episodes/*/thumbnail/thumbnail.jpg` files only (legacy `07_thumbnail/` fallback removed).
