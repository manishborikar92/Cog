# `cog-yt`: YouTube CLI Reference (PowerShell)

`cog-yt` ([`src/cogandcode/cli/yt.py`](../../src/cogandcode/cli/yt.py)) manages YouTube uploads, scheduled publishing, metadata, thumbnails, captions, playlists, read-only search, and Shorts analytics via YouTube Data API v3 and Analytics API v2. Setup instructions live in [SETUP.md](../SETUP.md#5-youtube-api-cog-yt).

```powershell
.venv\Scripts\cog-yt.exe [--json] [--client-secrets PATH] [--token PATH] <group> <command> ...
```

- Credentials are stored in gitignored `.env.local` as single-line JSON (`YT_CLIENT_SECRETS_JSON` and `YT_TOKEN_JSON`), with optional file-path overrides (`--client-secrets` / `YT_CLIENT_SECRETS` and `--token` / `YT_TOKEN_PATH`).
- `auth login` writes the refreshed/acquired OAuth token directly back to `YT_TOKEN_JSON` in `.env.local`.
- Use `--json` for machine-readable output. Mutating or destructive commands support `--dry-run`.
- Privacy defaults to `unlisted` so an upload is never accidentally made public immediately.

## Uploading & Scheduling a Short

Run `--dry-run` first to inspect the exact payload, then execute once approved:

```powershell
.venv\Scripts\cog-yt.exe videos upload `
  --file path\to\final.mp4 `
  --title "<title>" `
  --description-file path\to\description.txt `
  --tags "<comma-separated-tags>" `
  --privacy private `
  --publish-at "2026-12-20T18:30:00+05:30" `
  --captions path\to\captions.srt `
  --thumbnail path\to\thumbnail.jpg `
  --no-synthetic-media `
  --no-made-for-kids `
  --dry-run
```

- `--publish-at` accepts ISO-8601 timestamps with explicit offsets (e.g., `+05:30` for IST) or UTC `Z`.
- Use `.venv\Scripts\cog-yt.exe videos upload --help` to confirm all optional flags.

## Command Summary

| Group | Commands | Notes |
| --- | --- | --- |
| `auth` | `login [--force]`, `status [--verify]`, `revoke` | Choose the **Cog & Code** Brand Account at login. Re-run `login --force` on `invalid_grant`. |
| `channel` | `info`, `update --description-file --keywords --country` | Read or update channel settings. |
| `videos` | `upload`, `list [--limit --privacy --query]`, `search --query Q [--days 90 --order --limit --max-duration 180 --any-length --region]`, `get ID`, `update ID`, `schedule ID --publish-at`, `thumbnail ID --file`, `caption ID --file --lang`, `delete ID --yes` | `search` is read-only. Custom thumbnails wait for `processingStatus == succeeded`. `delete` requires explicit owner approval (`--yes`). |
| `playlists` | `list`, `create`, `update`, `delete`, `items`, `add-video`, `remove-video` | Manage channel playlists. |
| `analytics` | `summary [--days --by-day]`, `videos [--days --start-date --end-date --content-type --sort --limit --video-id]`, `retention --video-id ID [--duration S]`, `countries [--days]` | Defaults to `creatorContentType==SHORTS` over 28 days. |

## Quotas (Free Tier, Resets Midnight Pacific)

- **Uploads (`videos.insert`):** 100/day separate quota.
- **Search (`search.list`):** 100/day (`videos search`).
- **General pool:** 10,000 units/day (~1 unit reads, 50 updates/deletes/thumbnails/playlists, 400 `captions.insert`).
