# Cog & Code — YouTube CLI Setup & Usage Guide

This guide covers setting up and running `scripts/yt_cli.py`, the command-line tool for managing **Cog & Code (`@cogandcode`)** using the official [YouTube Data API v3](https://developers.google.com/youtube/data/revision_history) and [YouTube Analytics API v2](https://developers.google.com/youtube/analytics/metrics).

## 1. What the CLI Covers (vs. YouTube Studio)

| Area | Supported via `scripts/yt_cli.py` | Remains YouTube Studio-Only |
| :--- | :--- | :--- |
| **Uploads & Scheduling** | Resumable Shorts/video uploads (`videos upload`), UTC scheduling (`--publish-at`), privacy control (defaults to `unlisted`), `made-for-kids`, and `synthetic-media` flags | Shorts Related Video link, A/B Title/Thumbnail testing |
| **Metadata, Thumbnails & Captions** | List/filter videos, inspect details, update metadata, delete videos, Shorts-safe custom thumbnail upload (polls `processingStatus == "succeeded"`), `.srt`/`.vtt` captions | Shorts mobile frame picker, End Screens & Info Cards |
| **Playlists & Channel** | Full playlist CRUD, add/remove videos, fetch channel stats, update channel description/keywords/country | Profile picture, `@handle` changes, Community Posts |
| **Shorts Analytics** | Period & daily totals, per-video leaderboard, country breakdown with **Tier-1 audience share**, official `engagedViews` metric, `creatorContentType==SHORTS` filter | Shorts *"Stayed to watch vs. Swiped away"* rate, YPP/Monetization toggles |

> **Scope Note:** Comment moderation is intentionally excluded from v1 of this CLI.

## 2. Prerequisites & Installation

1. **Python 3.9+** installed locally (`python3 --version`).
2. From the `cog-and-code/` project root, create a virtual environment and install the minimal official Google dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\activate         # Windows PowerShell

pip install -r scripts/requirements.txt
```

3. Verify the CLI runs:

```bash
python3 scripts/yt_cli.py --help
```

## 3. One-Time Google Cloud & OAuth 2.0 Setup (\$0 Free)

1. Go to [Google Cloud Console](https://console.cloud.google.com/) and create a new project (for example, `cog-and-code-cli`).
2. Open **APIs & Services → Library** and enable both:
   - **YouTube Data API v3**
   - **YouTube Analytics API**
3. Open **Google Auth Platform** (or **APIs & Services → OAuth consent screen**):
   - Choose **External** user type and keep the publishing status in **Testing** (free; no app verification needed for personal channel use).
   - Under **Test users**, add the Google account email that manages the **Cog & Code** Brand Account.
   - Under **Data Access / Scopes**, add:
     - `https://www.googleapis.com/auth/youtube`
     - `https://www.googleapis.com/auth/youtube.force-ssl`
     - `https://www.googleapis.com/auth/yt-analytics.readonly`
4. Open **APIs & Services → Credentials → Create Credentials → OAuth client ID**:
   - Application type: **Desktop app** (name it `cog-and-code-cli`).
   - Download the JSON file.
5. Save the downloaded JSON **outside the Git repository** (recommended default path):

```bash
mkdir -p ~/.config/cog-and-code
chmod 700 ~/.config/cog-and-code
mv ~/Downloads/client_secret_*.json ~/.config/cog-and-code/client_secret.json
chmod 600 ~/.config/cog-and-code/client_secret.json
```

*(Optional)* Override the default paths with environment variables or per-command flags (`--client-secrets`, `--token`):

```bash
export YT_CLIENT_SECRETS="$HOME/.config/cog-and-code/client_secret.json"
export YT_TOKEN_PATH="$HOME/.config/cog-and-code/token.json"
```

## 4. Authenticate with the Cog & Code Brand Account

Run the login command once:

```bash
python3 scripts/yt_cli.py auth login
```

- A browser window will open for Google OAuth consent.
- **Important:** When Google asks *"Choose an account or brand account"*, select **Cog & Code (`@cogandcode`)**—not your personal profile or another channel.
- Your refreshable OAuth token is saved locally at `~/.config/cog-and-code/token.json` with `chmod 600` permissions.

Check or reset authentication anytime:

```bash
# Verify active token and connected channel
python3 scripts/yt_cli.py auth status --verify

# Switch Brand Account or refresh an expired Testing-mode token
python3 scripts/yt_cli.py auth login --force

# Revoke and delete local token
python3 scripts/yt_cli.py auth revoke
```

## 5. Command Reference & Examples

Every command supports `--json` for machine-readable output (useful in build/publish pipelines), and all write/delete commands support `--dry-run` to validate inputs without calling the API.

### Channel Info & Settings

```bash
# Inspect channel stats, handle, and uploads playlist ID
python3 scripts/yt_cli.py channel info

# Update channel description from a file, plus keywords
python3 scripts/yt_cli.py channel update \
  --description-file ./channel_about.txt \
  --keywords '"hidden mechanics" "how things work" "engineering explained" "clever systems"' \
  --country IN
```

### Uploading, Scheduling & Managing Shorts

As of [November 2, 2026](https://developers.google.com/youtube/data/revision_history), unverified API projects can upload `public` and `unlisted` videos without an API compliance audit, and YouTube defaults omitted `privacyStatus` to `public`. To prevent accidental early launches, `yt_cli.py` **explicitly defaults `--privacy` to `unlisted`**.

```bash
# 1. Dry-run validation before uploading
python3 scripts/yt_cli.py videos upload \
  --file ./out/ep01_qr_codes.mp4 \
  --title "Why QR Codes Still Work When Half Destroyed" \
  --description "Reed-Solomon error correction visualized in 45 seconds. #shorts" \
  --tags "qr code,reed solomon,engineering,cog and code" \
  --privacy unlisted \
  --thumbnail ./out/ep01_thumb.png \
  --captions ./out/ep01_en.srt \
  --dry-run

# 2. Upload and schedule for future publication (automatically sets privacy to private)
python3 scripts/yt_cli.py videos upload \
  --file ./out/ep01_qr_codes.mp4 \
  --title "Why QR Codes Still Work When Half Destroyed" \
  --description-file ./out/ep01_desc.txt \
  --tags "qr code,reed solomon,engineering,cog and code" \
  --publish-at "2026-12-20T14:00:00Z" \
  --thumbnail ./out/ep01_thumb.png \
  --captions ./out/ep01_en.srt \
  --playlist PLxxxxxxxxxxxxxxxx

# 3. List recent uploads (uses cheap uploads playlist, never search.list)
python3 scripts/yt_cli.py videos list --limit 20
python3 scripts/yt_cli.py videos list --privacy unlisted --query "QR"

# 4. Inspect a single video (including processingStatus)
python3 scripts/yt_cli.py videos get VIDEO_ID

# 5. Update metadata or flip an unlisted Short to public
python3 scripts/yt_cli.py videos update VIDEO_ID --title "New Title" --privacy public

# 6. Schedule an existing unlisted/private video
python3 scripts/yt_cli.py videos schedule VIDEO_ID --publish-at "2026-12-22T15:00:00Z"

# 7. Upload a Shorts custom thumbnail (auto-waits for processingStatus == 'succeeded')
python3 scripts/yt_cli.py videos thumbnail VIDEO_ID --file ./out/ep01_thumb.png

# 8. Upload .srt or .vtt captions
python3 scripts/yt_cli.py videos caption VIDEO_ID --file ./out/ep01_en.srt --lang en-US

# 9. Permanently delete a video (requires --yes in non-interactive shells)
python3 scripts/yt_cli.py videos delete VIDEO_ID --yes
```

> **Shorts Thumbnail Note:** Per the [December 3, 2026 `thumbnails.set` documentation](https://developers.google.com/youtube/data/reference/rest/v3/thumbnails/set), custom Shorts thumbnails require **Intermediate (phone) verification** and only apply reliably after `processingDetails.processingStatus == "succeeded"`. The CLI polls this automatically unless `--no-wait-processing` is passed.

### Playlists

```bash
# List playlists
python3 scripts/yt_cli.py playlists list

# Create a thematic playlist
python3 scripts/yt_cli.py playlists create \
  --title "Hidden Software Mechanics" \
  --description "Visual breakdowns of clever algorithms and protocols." \
  --privacy public

# Add or remove videos
python3 scripts/yt_cli.py playlists add-video PLAYLIST_ID --video-id VIDEO_ID
python3 scripts/yt_cli.py playlists items PLAYLIST_ID
python3 scripts/yt_cli.py playlists remove-video PLAYLIST_ID --video-id VIDEO_ID

# Update or delete a playlist (deleting a playlist keeps its videos intact)
python3 scripts/yt_cli.py playlists update PLAYLIST_ID --title "Updated Series Name"
python3 scripts/yt_cli.py playlists delete PLAYLIST_ID --yes
```

### Shorts-Aware YouTube Analytics

All `analytics` commands default to `--content-type shorts` (`creatorContentType==SHORTS`) and `--days 28`. Use `--content-type all` for channel-wide metrics or `--start-date` / `--end-date` for exact windows.

```bash
# 28-day Shorts summary (Views, Engaged Views for YPP, Avg %, Net Subs)
python3 scripts/yt_cli.py analytics summary

# Daily Shorts trend for the last 14 days
python3 scripts/yt_cli.py analytics summary --days 14 --by-day

# Top Shorts leaderboard sorted by Engaged Views (auto-resolves video titles)
python3 scripts/yt_cli.py analytics videos --days 28 --limit 15

# Country breakdown + automatic Tier-1 Engaged View Share (US/UK/CA/AU/EU)
python3 scripts/yt_cli.py analytics countries --days 28
```

## 6. 2026 Quota Buckets & Operational Limits

Under Google's [June 1, 2026 granular quota model](https://developers.google.com/youtube/data/revision_history) (free tier, resets daily at midnight Pacific Time):

- **Video Uploads (`videos.insert`):** **100 calls / day** (separate bucket — no longer consumes the general 10,000-unit pool).
- **Search Queries (`search.list`):** **100 calls / day** (never called by `yt_cli.py`; `videos list` uses `playlistItems.list` at 1 unit/page instead).
- **General Read/Write Pool:** **10,000 units / day** (`channels.list`, `playlistItems.list`, `videos.list` = 1 unit each; `videos.update`, `videos.delete`, `thumbnails.set`, `playlists.*` = 50 units each; `captions.insert` = 400 units).

## 7. Security & Troubleshooting

- **Never commit credentials:** `.gitignore` blocks `client_secret*.json`, `token.json`, `credentials/`, and `.env`. Keep `client_secret.json` and `token.json` inside `~/.config/cog-and-code/`.
- **OAuth token expires after 7 days:** Google Cloud projects left in **Testing** mode expire refresh tokens every 7 days. Re-run `python3 scripts/yt_cli.py auth login --force` to renew in seconds.
- **`access_denied` during login:** Confirm your Google account is listed under **OAuth consent screen → Test users** in Google Cloud Console.
- **Wrong channel returned by `channel info`:** Run `python3 scripts/yt_cli.py auth login --force` and pick the **Cog & Code** Brand Account on the Google account picker screen.
- **Thumbnail rejected (`forbidden`):** Complete YouTube Studio **Intermediate (phone) verification** on `@cogandcode` and ensure the image is JPEG/PNG and **≤ 2 MB**.
