# `cog-yt` (`yt`): YouTube CLI reference (PowerShell)

`cog-yt` (`src/cogandcode/cli/yt.py`) covers uploads, scheduling, metadata, captions, playlists, read-only search and Shorts analytics (including the audience-retention curve). It uses the YouTube Data API v3 and Analytics API v2. The one-time OAuth setup is in [SETUP.md](../SETUP.md#youtube-api).

```powershell
.venv\Scripts\cog-yt.exe [--json] [--client-secrets PATH] [--token PATH] <group> <command> …
```

- Credentials live directly in `.env.local` as inline single-line JSON env vars: `YT_CLIENT_SECRETS_JSON` and `YT_TOKEN_JSON` (no `%USERPROFILE%\.config\cog-and-code\` defaults or fallbacks). `auth login` and automatic token refresh update `YT_TOKEN_JSON` in `.env.local`.
- `--json` gives machine-readable output. Every write or delete command accepts `--dry-run`.
- **Privacy defaults to `unlisted`**, because the API makes an upload public when privacy is omitted. Scheduled uploads (`--publish-at`) use YouTube scheduled publishing: private until the publish time, then YouTube makes them public automatically.

## In the pipeline

The Publisher (`publish/`) drives `cog-yt` through `cog-publish` (`src/cogandcode/cli/publish.py`), using `publish/metadata.json` (see [canonical spec](../specs/canonical.md#metadata-schema-publishmetadatajson)):

1. `cog-publish plan <id>` writes the approval packet and `upload_plan.json` (the full `cog-yt` argument list).
2. `cog-publish dry-run <id>` runs `cog-yt videos upload … --privacy private --publish-at <UTC> --dry-run` and checks the payload. No API call is made.
3. Only after the `final_approval` gate passes, `cog-publish upload <id> --yes` runs the same command without `--dry-run`. It then verifies the video with `videos get`, registers it with `cog video add`, and **only then** applies the custom thumbnail with `videos thumbnail` (which waits for processing). The pipeline never passes `--thumbnail` to `videos upload`: if that step failed, the upload would already exist but be unrecorded.
4. After the slot, `cog-publish verify <id>` (read-only) confirms that YouTube made the video public.

The underlying command, for reference:

```powershell
.venv\Scripts\cog-yt.exe videos upload --file episodes\<id>\render\final.mp4 `
  --title "<title>" --description-file episodes\<id>\publish\description.txt `
  --tags "<tags>" --privacy private --publish-at "<UTC ISO, e.g. 2026-12-20T13:00:00Z>" `
  --captions episodes\<id>\audio\voice\captions.srt --no-synthetic-media --no-made-for-kids --dry-run
```

IST times are converted to UTC by subtracting 5 h 30 min. For example, 18:30 IST is 13:00Z.

Check the flags with `videos upload --help` before each first use in a session. The CLI is the source of truth for flag names.

## Commands

| Group | Commands | Notes |
| --- | --- | --- |
| `auth` | `login [--force]`, `status [--verify]`, `revoke` | At the account picker, choose the **Cog & Code** Brand Account. In Testing mode the token expires every 7 days, so re-run `auth login --force` when it does. |
| `channel` | `info`, `update --description-file --keywords --country` | |
| `videos` | `upload`, `list [--limit --privacy --query]`, `search --query Q [--days 90 --order --limit --max-duration 180 --any-length --region]`, `get ID`, `update ID`, `schedule ID --publish-at`, `thumbnail ID --file`, `caption ID --file --lang`, `delete ID --yes` | A custom thumbnail waits for `processingStatus == succeeded`, and needs Intermediate (phone) verification. `delete` is permanent and always needs your explicit approval. `search` is read-only: public videos by keyword, sorted by views per day, filtered to Shorts length by default; the visual-researcher uses it for the reference study and the researcher for demand evidence. It never downloads anything. |
| `playlists` | `list`, `create`, `update`, `delete`, `items`, `add-video`, `remove-video` | |
| `analytics` | `summary [--days --by-day]`, `videos [--days --start-date --end-date --content-type --sort --limit --video-id]`, `retention --video-id ID [--duration S]`, `countries [--days]` | The default filter is `creatorContentType==SHORTS` over 28 days. `cog metrics pull` calls `analytics videos --video-id … --content-type all --start-date … --end-date …`. `retention` (read-only) gives the audience-retention curve and its steepest drops, in seconds with `--duration`; the retro maps them to beats. Its data can take a few days to appear, and `--content-type` is ignored there. |

## Quotas (free tier, reset at midnight Pacific)

- **Uploads (`videos.insert`):** 100 per day, in their own bucket.
- **`search.list`:** 100 per day. Only `videos search` calls it, once per run (plus one `videos.list` call for the statistics).
- **General pool:** 10,000 units per day.
  - Most reads cost 1 unit.
  - Updates, deletes, thumbnails and playlist changes cost 50.
  - `captions.insert` costs 400.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `invalid_grant` or expired token | Run `auth login --force`. Testing-mode tokens last 7 days. `cog preflight` warns once the token is 6 days old. |
| `access_denied` at login | Add the managing Google account under OAuth consent screen → Test users. |
| Wrong channel in `channel info` | Run `auth login --force` and pick the Cog & Code Brand Account. |
| Thumbnail `forbidden` | Complete phone verification in Studio. The image must be JPEG or PNG, ≤ 2 MB. |
