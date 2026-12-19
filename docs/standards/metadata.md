# Metadata & Publishing Standard

All field limits, defaults, and schema examples live in **[docs/specs/canonical.md](../specs/canonical.md#metadata-schema-publishmetadatajson)**.

## Roles
- **Antigravity (`publisher`):** writes `publish/metadata.json` only.
- **`cog-publish dry-run`:** validates `metadata.json`, generates `publish/description.txt`, `publish/upload_plan.json`, and `publish/approval_packet.md`, and confirms `privacyStatus: "private"` + future `publishAt` UTC (IST default `18:00`).
- **Producer (Claude):** uploads **once** via `cog-publish upload <id> --yes` only after explicit owner `final_approval` (`cog gate pass <id> final_approval --by user`). `final_approval` **always** waits before an upload.

## Editorial Rules
- Title (`1–55` chars, no `#` hashtags) complements rather than repeats the thumbnail headline.
- Description starts with a plain-English curiosity line and cites the verified sources from `research/research_dossier.md`.
- Always `language: "en-US"`, `caption_lang: "en"`, `category_id: "28"` (Science & Technology), `made_for_kids: false`.
- Set `synthetic_media` honestly according to YouTube's current disclosure policy (ElevenLabs narrator voice only; visuals are code-drawn or licensed human-made assets).
