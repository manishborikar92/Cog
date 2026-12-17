#!/usr/bin/env python3
"""
Cog & Code (@cogandcode) — YouTube Channel Management CLI.

Official YouTube Data API v3 & YouTube Analytics API v2 command-line interface
for programmatic YouTube Shorts publishing, metadata/thumbnail/caption updates,
playlist management, channel settings, and Shorts-aware analytics.

Dependencies:
    pip install -e ".[dev]"

Environment Variables (.env.local / environment overrides):
    YT_CLIENT_SECRETS_JSON  Inline JSON for Google OAuth Desktop client secrets
    YT_TOKEN_JSON           Inline JSON for stored OAuth user credentials
    YT_CLIENT_SECRETS       Optional file path override for client_secret.json
    YT_TOKEN_PATH           Optional file path override for token.json
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import stat
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from cogandcode.core.env import env_local_path, load_env, upsert_env_var

# ---------------------------------------------------------------------------
# Constants & Defaults
# ---------------------------------------------------------------------------

DEFAULT_CONFIG_DIR = Path.home() / ".config" / "cog-and-code"
DEFAULT_CLIENT_SECRETS = DEFAULT_CONFIG_DIR / "client_secret.json"
DEFAULT_TOKEN_PATH = DEFAULT_CONFIG_DIR / "token.json"

# Least-privilege scopes for Upload, Metadata, Thumbnails, Captions,
# Playlists, Channel Settings, and Read-Only YouTube Analytics.
SCOPES = [
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]

DEFAULT_CATEGORY_ID = "28"  # Science & Technology
DEFAULT_LANGUAGE = "en-US"
DEFAULT_PRIVACY = "unlisted"  # Explicit safe default (Nov 2026 API defaults omitted privacy to public)

VALID_PRIVACY_STATUSES = ("public", "unlisted", "private")
VALID_VIDEO_EXTENSIONS = (".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v", ".mpeg", ".mpg")
VALID_THUMBNAIL_EXTENSIONS = (".jpg", ".jpeg", ".png")
VALID_CAPTION_EXTENSIONS = (".srt", ".vtt", ".sbv")
MAX_THUMBNAIL_BYTES = 2 * 1024 * 1024  # conservative: the API allows 50 MiB since Sep 2026 (2 MiB for Movies)

# High-RPM Tier-1 countries (ISO 3166-1 alpha-2) tracked for Cog & Code
TIER_1_COUNTRIES = {
    "US", "GB", "CA", "AU", "NZ", "IE",
    "DE", "CH", "NO", "SE", "DK", "NL", "FI", "AT", "BE", "FR",
}

ANALYTICS_CORE_METRICS = (
    "views,engagedViews,estimatedMinutesWatched,"
    "averageViewDuration,averageViewPercentage,"
    "subscribersGained,subscribersLost,likes,comments,shares"
)


# ---------------------------------------------------------------------------
# Exceptions & Output Helpers
# ---------------------------------------------------------------------------

class CLIError(Exception):
    """User-facing CLI error with clean exit behavior."""


def _eprint(msg: str) -> None:
    print(msg, file=sys.stderr)


def _emit(data: Any, as_json: bool, formatter=None) -> None:
    if as_json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    elif formatter is not None:
        formatter(data)
    else:
        print(json.dumps(data, indent=2, ensure_ascii=False))


def _format_table(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    str_rows = [[str(cell) for cell in row] for row in rows]
    widths = [len(h) for h in headers]
    for row in str_rows:
        for idx, cell in enumerate(row):
            if idx < len(widths):
                widths[idx] = max(widths[idx], len(cell))
    header_line = "  ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
    sep_line = "  ".join("-" * widths[i] for i in range(len(headers)))
    lines = [header_line, sep_line]
    for row in str_rows:
        lines.append("  ".join(row[i].ljust(widths[i]) for i in range(len(headers))))
    return "\n".join(lines)


def _truncate(text: str, max_len: int = 52) -> str:
    text = text.replace("\n", " ").strip()
    if len(text) <= max_len:
        return text
    return text[: max_len - 1] + "…"


# ---------------------------------------------------------------------------
# Validation Helpers
# ---------------------------------------------------------------------------

def parse_rfc3339_utc(timestamp: str, require_future: bool = True) -> str:
    """Validate an RFC 3339 timestamp and normalize to UTC 'YYYY-MM-DDTHH:MM:SSZ'."""
    raw = timestamp.strip()
    if not raw:
        raise CLIError("Timestamp cannot be empty. Use RFC 3339 format, e.g. 2026-12-20T15:00:00Z.")
    normalized_in = raw[:-1] + "+00:00" if raw.endswith(("Z", "z")) else raw
    try:
        parsed = dt.datetime.fromisoformat(normalized_in)
    except ValueError as exc:
        raise CLIError(
            f"Invalid RFC 3339 timestamp '{timestamp}'. "
            "Expected format like '2026-12-20T15:00:00Z' or '2026-12-20T20:30:00+05:30'."
        ) from exc
    if parsed.tzinfo is None:
        raise CLIError(
            f"Timestamp '{timestamp}' must include a timezone offset or 'Z' (UTC), "
            "e.g. '2026-12-20T15:00:00Z'."
        )
    utc_dt = parsed.astimezone(dt.timezone.utc)
    if require_future and utc_dt <= dt.datetime.now(dt.timezone.utc):
        raise CLIError(
            f"Scheduled publish time '{utc_dt.strftime('%Y-%m-%dT%H:%M:%SZ')}' must be in the future."
        )
    return utc_dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso_date(date_str: str) -> str:
    """Validate YYYY-MM-DD date string."""
    try:
        parsed = dt.date.fromisoformat(date_str.strip())
    except ValueError as exc:
        raise CLIError(f"Invalid date '{date_str}'. Expected YYYY-MM-DD.") from exc
    return parsed.isoformat()


def resolve_date_range(
    start_date: Optional[str],
    end_date: Optional[str],
    days: int,
) -> Tuple[str, str]:
    """Resolve analytics start/end dates in YYYY-MM-DD format."""
    if days <= 0:
        raise CLIError("--days must be a positive integer.")
    today = dt.date.today()
    resolved_end = parse_iso_date(end_date) if end_date else today.isoformat()
    if start_date:
        resolved_start = parse_iso_date(start_date)
    else:
        end_dt = dt.date.fromisoformat(resolved_end)
        resolved_start = (end_dt - dt.timedelta(days=days)).isoformat()
    if resolved_start > resolved_end:
        raise CLIError(f"Start date ({resolved_start}) cannot be after end date ({resolved_end}).")
    return resolved_start, resolved_end


def validate_video_file(path_str: str) -> Path:
    path = Path(path_str).expanduser()
    if not path.is_file():
        raise CLIError(f"Video file not found: {path}")
    if path.suffix.lower() not in VALID_VIDEO_EXTENSIONS:
        raise CLIError(
            f"Unsupported video extension '{path.suffix}'. "
            f"Supported: {', '.join(VALID_VIDEO_EXTENSIONS)}"
        )
    if path.stat().st_size == 0:
        raise CLIError(f"Video file is empty (0 bytes): {path}")
    return path


def validate_thumbnail_file(path_str: str) -> Path:
    path = Path(path_str).expanduser()
    if not path.is_file():
        raise CLIError(f"Thumbnail file not found: {path}")
    if path.suffix.lower() not in VALID_THUMBNAIL_EXTENSIONS:
        raise CLIError(
            f"Unsupported thumbnail extension '{path.suffix}'. "
            f"YouTube accepts JPEG or PNG ({', '.join(VALID_THUMBNAIL_EXTENSIONS)})."
        )
    size = path.stat().st_size
    if size == 0:
        raise CLIError(f"Thumbnail file is empty (0 bytes): {path}")
    if size > MAX_THUMBNAIL_BYTES:
        mb = size / (1024 * 1024)
        raise CLIError(f"Thumbnail is {mb:.2f} MB, exceeding YouTube's 2.00 MB limit: {path}")
    return path


def validate_caption_file(path_str: str) -> Path:
    path = Path(path_str).expanduser()
    if not path.is_file():
        raise CLIError(f"Caption file not found: {path}")
    if path.suffix.lower() not in VALID_CAPTION_EXTENSIONS:
        raise CLIError(
            f"Unsupported caption extension '{path.suffix}'. "
            f"Supported: {', '.join(VALID_CAPTION_EXTENSIONS)}"
        )
    if path.stat().st_size == 0:
        raise CLIError(f"Caption file is empty (0 bytes): {path}")
    return path


def read_text_arg(inline_text: Optional[str], file_path: Optional[str], label: str) -> Optional[str]:
    if inline_text is not None and file_path is not None:
        raise CLIError(f"Provide either --{label} or --{label}-file, not both.")
    if file_path is not None:
        path = Path(file_path).expanduser()
        if not path.is_file():
            raise CLIError(f"{label.capitalize()} file not found: {path}")
        return path.read_text(encoding="utf-8").strip()
    return inline_text


def parse_tags(tags_str: Optional[str]) -> Optional[List[str]]:
    if tags_str is None:
        return None
    tags = [t.strip() for t in tags_str.split(",") if t.strip()]
    return tags


# ---------------------------------------------------------------------------
# Google API & OAuth 2.0 Client Layer
# ---------------------------------------------------------------------------

def _import_google_libs():
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        from googleapiclient.errors import HttpError
        from googleapiclient.http import MediaFileUpload
        return Request, Credentials, InstalledAppFlow, build, HttpError, MediaFileUpload
    except ImportError as exc:
        raise CLIError(
            "Missing Google API Python dependencies. Install them with:\n"
            '  .venv\\Scripts\\python.exe -m pip install -e ".[dev]"'
        ) from exc


def resolve_auth_paths(args: argparse.Namespace) -> Tuple[Path, Path]:
    load_env()
    secrets_raw = getattr(args, "client_secrets", None) or os.environ.get("YT_CLIENT_SECRETS")
    token_raw = getattr(args, "token", None) or os.environ.get("YT_TOKEN_PATH")
    secrets_path = Path(secrets_raw).expanduser() if secrets_raw else DEFAULT_CLIENT_SECRETS
    token_path = Path(token_raw).expanduser() if token_raw else DEFAULT_TOKEN_PATH
    return secrets_path, token_path


def _explicit_secrets_file(args: argparse.Namespace) -> Optional[Path]:
    raw = getattr(args, "client_secrets", None) or os.environ.get("YT_CLIENT_SECRETS")
    return Path(raw).expanduser() if raw else None


def _explicit_token_file(args: argparse.Namespace) -> Optional[Path]:
    raw = getattr(args, "token", None) or os.environ.get("YT_TOKEN_PATH")
    return Path(raw).expanduser() if raw else None


def _save_token_secure(token_path: Path, token_json: str) -> None:
    token_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(token_path.parent, 0o700)
    except OSError:
        pass
    token_path.write_text(token_json, encoding="utf-8")
    try:
        os.chmod(token_path, stat.S_IRUSR | stat.S_IWUSR)  # 0o600
    except OSError:
        pass


def _persist_token_json(token_json: str, token_path: Optional[Path]) -> None:
    if token_path is not None:
        _save_token_secure(token_path, token_json)
        return
    compact = json.dumps(json.loads(token_json), separators=(",", ":"))
    upsert_env_var("YT_TOKEN_JSON", compact)


def load_credentials(
    secrets_path: Optional[Path],
    token_path: Optional[Path],
    interactive: bool = False,
    open_browser: bool = True,
    force_reauth: bool = False,
):
    """Load, refresh, or interactively acquire OAuth 2.0 user credentials."""
    load_env()
    Request, Credentials, InstalledAppFlow, _, _, _ = _import_google_libs()

    creds = None
    env_token_raw = os.environ.get("YT_TOKEN_JSON", "").strip() if token_path is None else ""
    if not force_reauth:
        if token_path is not None and token_path.is_file():
            try:
                creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
            except Exception as exc:
                if not interactive:
                    raise CLIError(
                        f"Stored token at {token_path} could not be read. "
                        "Re-authenticate with: .venv\\Scripts\\cog-yt.exe auth login --force"
                    ) from exc
                creds = None
        elif env_token_raw:
            try:
                creds = Credentials.from_authorized_user_info(json.loads(env_token_raw), SCOPES)
            except Exception as exc:
                if not interactive:
                    raise CLIError(
                        "Stored YT_TOKEN_JSON in .env.local could not be parsed. "
                        "Re-authenticate with: .venv\\Scripts\\cog-yt.exe auth login --force"
                    ) from exc
                creds = None
        elif token_path is None and DEFAULT_TOKEN_PATH.is_file():
            try:
                creds = Credentials.from_authorized_user_file(str(DEFAULT_TOKEN_PATH), SCOPES)
            except Exception:
                creds = None

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token and not force_reauth:
        try:
            creds.refresh(Request())
            _persist_token_json(creds.to_json(), token_path)
            return creds
        except Exception as exc:
            if not interactive:
                raise CLIError(
                    "OAuth token refresh failed. Re-authenticate with:\n"
                    "  .venv\\Scripts\\cog-yt.exe auth login --force"
                ) from exc

    if not interactive:
        raise CLIError(
            "Not authenticated (OAuth token not found or expired).\n"
            "Run: .venv\\Scripts\\cog-yt.exe auth login"
        )

    env_secrets_raw = os.environ.get("YT_CLIENT_SECRETS_JSON", "").strip() if secrets_path is None else ""
    if secrets_path is not None:
        if not secrets_path.is_file():
            raise CLIError(
                f"OAuth client secrets file not found at: {secrets_path}\n"
                "Download your Desktop OAuth JSON from Google Cloud Console and save it there, "
                "or set YT_CLIENT_SECRETS_JSON in .env.local."
            )
        flow = InstalledAppFlow.from_client_secrets_file(str(secrets_path), SCOPES)
    elif env_secrets_raw:
        flow = InstalledAppFlow.from_client_config(json.loads(env_secrets_raw), SCOPES)
    elif DEFAULT_CLIENT_SECRETS.is_file():
        flow = InstalledAppFlow.from_client_secrets_file(str(DEFAULT_CLIENT_SECRETS), SCOPES)
    else:
        raise CLIError(
            "OAuth client secrets not found (checked YT_CLIENT_SECRETS_JSON in .env.local).\n"
            "Set YT_CLIENT_SECRETS_JSON in .env.local or pass --client-secrets /path/to/client_secret.json."
        )

    creds = flow.run_local_server(port=0, open_browser=open_browser)
    _persist_token_json(creds.to_json(), token_path)
    return creds


def build_youtube_client(args: argparse.Namespace):
    _, _, _, build, _, _ = _import_google_libs()
    load_env()
    creds = load_credentials(_explicit_secrets_file(args), _explicit_token_file(args), interactive=False)
    return build("youtube", "v3", credentials=creds)


def build_analytics_client(args: argparse.Namespace):
    _, _, _, build, _, _ = _import_google_libs()
    load_env()
    creds = load_credentials(_explicit_secrets_file(args), _explicit_token_file(args), interactive=False)
    return build("youtubeAnalytics", "v2", credentials=creds)


def format_http_error(exc: Exception) -> str:
    """Extract a clean, actionable error message from Google API HttpError."""
    status = getattr(getattr(exc, "resp", None), "status", None)
    reason = ""
    message = str(exc)
    content = getattr(exc, "content", None)
    if content:
        try:
            payload = json.loads(content.decode("utf-8") if isinstance(content, bytes) else content)
            err = payload.get("error", {})
            message = err.get("message", message)
            errors = err.get("errors", [])
            if errors and isinstance(errors, list):
                reason = errors[0].get("reason", "")
        except Exception:
            pass
    parts = ["YouTube API error"]
    if status:
        parts.append(f"(HTTP {status}{f' / {reason}' if reason else ''})")
    parts.append(f": {message}")
    hint = ""
    if reason == "quotaExceeded":
        hint = "\nHint: Daily YouTube API quota bucket exhausted. Quotas reset at midnight Pacific Time."
    elif reason in ("forbidden", "insufficientPermissions"):
        hint = "\nHint: Ensure you selected the Cog & Code Brand Account during `auth login` and granted all requested scopes."
    elif reason == "uploadLimitExceeded":
        hint = "\nHint: Daily upload limit reached (100 videos/day via API or channel-tier upload cap)."
    elif status == 400 and "parameters.filters" in message and ("SHORTS" in message or "VIDEO_ON_DEMAND" in message):
        hint = "\nHint: The channel may have no indexed Shorts/videos yet; retry with `--content-type all`."
    return " ".join(parts) + hint


# ---------------------------------------------------------------------------
# Payload Builders (Pure functions for clean testing & dry-run support)
# ---------------------------------------------------------------------------

def build_video_upload_body(
    title: str,
    description: str = "",
    tags: Optional[List[str]] = None,
    category_id: str = DEFAULT_CATEGORY_ID,
    language: str = DEFAULT_LANGUAGE,
    privacy: str = DEFAULT_PRIVACY,
    publish_at: Optional[str] = None,
    made_for_kids: bool = False,
    synthetic_media: bool = False,
) -> Tuple[Dict[str, Any], Optional[str]]:
    """Construct videos.insert request body and return (body, warning_message)."""
    if not title or not title.strip():
        raise CLIError("Video title cannot be empty.")
    if len(title.strip()) > 100:
        raise CLIError(f"Video title is {len(title.strip())} characters (YouTube maximum is 100).")
    if privacy not in VALID_PRIVACY_STATUSES:
        raise CLIError(f"Invalid privacy status '{privacy}'. Choose from: {', '.join(VALID_PRIVACY_STATUSES)}")

    warning = None
    effective_privacy = privacy
    normalized_publish_at = None

    if publish_at:
        normalized_publish_at = parse_rfc3339_utc(publish_at, require_future=True)
        if effective_privacy != "private":
            warning = (
                f"Note: --publish-at requires privacyStatus='private' until publication. "
                f"Overriding '{effective_privacy}' -> 'private'."
            )
            effective_privacy = "private"

    snippet: Dict[str, Any] = {
        "title": title.strip(),
        "description": description,
        "categoryId": str(category_id),
        "defaultLanguage": language,
        "defaultAudioLanguage": language,
    }
    if tags:
        snippet["tags"] = tags

    status: Dict[str, Any] = {
        "privacyStatus": effective_privacy,
        "selfDeclaredMadeForKids": bool(made_for_kids),
        "containsSyntheticMedia": bool(synthetic_media),
    }
    if normalized_publish_at:
        status["publishAt"] = normalized_publish_at

    return {"snippet": snippet, "status": status}, warning


def wait_for_video_processing(
    youtube,
    video_id: str,
    timeout_secs: int = 300,
    poll_interval_secs: int = 5,
) -> str:
    """
    Poll videos.list(part='processingDetails') until processingStatus == 'succeeded'.
    Required for reliable Shorts custom thumbnail application (Dec 3, 2026 API update).
    """
    deadline = time.monotonic() + max(timeout_secs, 1)
    last_status = "unknown"
    while True:
        resp = youtube.videos().list(part="processingDetails", id=video_id).execute()
        items = resp.get("items", [])
        if not items:
            raise CLIError(f"Video '{video_id}' not found while checking processing status.")
        proc = items[0].get("processingDetails", {})
        last_status = proc.get("processingStatus", "unknown")
        if last_status == "succeeded":
            return last_status
        if last_status in ("failed", "terminated"):
            failure = proc.get("processingFailureReason", "unspecified")
            raise CLIError(f"Video processing {last_status} for '{video_id}' (reason: {failure}).")
        if time.monotonic() >= deadline:
            raise CLIError(
                f"Timed out after {timeout_secs}s waiting for video '{video_id}' to finish processing "
                f"(last status: '{last_status}'). Retry thumbnail later with:\n"
                f"  .venv\\Scripts\\cog-yt.exe videos thumbnail {video_id} --file <thumbnail>"
            )
        _eprint(f"Waiting for YouTube processing ({video_id}): status='{last_status}'...")
        time.sleep(max(poll_interval_secs, 1))


def upload_thumbnail_for_video(
    youtube,
    video_id: str,
    thumb_path: Path,
    wait_processing: bool = True,
    timeout_secs: int = 300,
    poll_interval_secs: int = 5,
) -> Dict[str, Any]:
    """Validate processing gate (if enabled) and call thumbnails.set."""
    _, _, _, _, _, MediaFileUpload = _import_google_libs()
    if wait_processing:
        wait_for_video_processing(
            youtube,
            video_id,
            timeout_secs=timeout_secs,
            poll_interval_secs=poll_interval_secs,
        )
    mimetype = "image/png" if thumb_path.suffix.lower() == ".png" else "image/jpeg"
    media = MediaFileUpload(str(thumb_path), mimetype=mimetype, resumable=False)
    return youtube.thumbnails().set(videoId=video_id, media_body=media).execute()


def upload_caption_for_video(
    youtube,
    video_id: str,
    caption_path: Path,
    language: str = DEFAULT_LANGUAGE,
    name: str = "English",
    is_draft: bool = False,
) -> Dict[str, Any]:
    """Upload an .srt/.vtt/.sbv caption track via captions.insert."""
    _, _, _, _, _, MediaFileUpload = _import_google_libs()
    body = {
        "snippet": {
            "videoId": video_id,
            "language": language,
            "name": name,
            "isDraft": bool(is_draft),
        }
    }
    media = MediaFileUpload(str(caption_path), mimetype="application/octet-stream", resumable=True)
    return youtube.captions().insert(part="snippet", body=body, media_body=media).execute()


# ---------------------------------------------------------------------------
# Command Handlers: AUTH
# ---------------------------------------------------------------------------

def auth_login(args: argparse.Namespace) -> None:
    load_env()
    secrets_file = _explicit_secrets_file(args)
    token_file = _explicit_token_file(args)
    creds = load_credentials(
        secrets_file,
        token_file,
        interactive=True,
        open_browser=not args.no_browser,
        force_reauth=args.force,
    )
    _, _, _, build, _, _ = _import_google_libs()
    youtube = build("youtube", "v3", credentials=creds)
    resp = youtube.channels().list(mine=True, part="snippet").execute()
    items = resp.get("items", [])
    channel = items[0]["snippet"] if items else {}
    channel_id = items[0]["id"] if items else None
    token_dest = str(token_file) if token_file is not None else f"{env_local_path()} (YT_TOKEN_JSON)"
    result = {
        "authenticated": True,
        "token_path": token_dest,
        "channel_id": channel_id,
        "channel_title": channel.get("title"),
        "channel_handle": channel.get("customUrl"),
        "scopes": list(creds.scopes or SCOPES),
    }

    def _fmt(d):
        print("Authentication successful.")
        print(f"  Channel : {d.get('channel_title') or 'Unknown'} ({d.get('channel_handle') or 'no handle'})")
        print(f"  ID      : {d.get('channel_id') or 'Unknown'}")
        print(f"  Token   : {d['token_path']} (permissions 600)")

    _emit(result, args.json, _fmt)


def auth_status(args: argparse.Namespace) -> None:
    load_env()
    secrets_file = _explicit_secrets_file(args)
    token_file = _explicit_token_file(args)
    env_file = env_local_path()

    if secrets_file is not None:
        secrets_exists = secrets_file.is_file()
        secrets_src = str(secrets_file)
    elif os.environ.get("YT_CLIENT_SECRETS_JSON", "").strip():
        secrets_exists = True
        secrets_src = f"{env_file} (YT_CLIENT_SECRETS_JSON)" if env_file.is_file() else "YT_CLIENT_SECRETS_JSON env"
    else:
        secrets_exists = DEFAULT_CLIENT_SECRETS.is_file()
        secrets_src = f"{env_file} (YT_CLIENT_SECRETS_JSON)"

    if token_file is not None:
        token_exists = token_file.is_file()
        token_src = str(token_file)
    elif os.environ.get("YT_TOKEN_JSON", "").strip():
        token_exists = True
        token_src = f"{env_file} (YT_TOKEN_JSON)" if env_file.is_file() else "YT_TOKEN_JSON env"
    else:
        token_exists = DEFAULT_TOKEN_PATH.is_file()
        token_src = f"{env_file} (YT_TOKEN_JSON)"

    status: Dict[str, Any] = {
        "client_secrets_exists": secrets_exists,
        "client_secrets_path": secrets_src,
        "token_exists": token_exists,
        "token_path": token_src,
        "authenticated": False,
        "channel_title": None,
        "channel_handle": None,
        "channel_id": None,
    }
    if token_exists:
        try:
            creds = load_credentials(secrets_file, token_file, interactive=False)
            status["authenticated"] = bool(creds and creds.valid)
            status["expiry"] = creds.expiry.isoformat() if getattr(creds, "expiry", None) else None
            if args.verify and status["authenticated"]:
                _, _, _, build, _, _ = _import_google_libs()
                youtube = build("youtube", "v3", credentials=creds)
                resp = youtube.channels().list(mine=True, part="snippet").execute()
                items = resp.get("items", [])
                if items:
                    status["channel_id"] = items[0]["id"]
                    status["channel_title"] = items[0]["snippet"].get("title")
                    status["channel_handle"] = items[0]["snippet"].get("customUrl")
        except CLIError as exc:
            status["error"] = str(exc)

    def _fmt(d):
        print(f"Authenticated   : {'Yes' if d['authenticated'] else 'No'}")
        print(f"Client secrets  : {d['client_secrets_path']} ({'found' if d['client_secrets_exists'] else 'missing'})")
        print(f"Token           : {d['token_path']} ({'found' if d['token_exists'] else 'missing'})")
        if d.get("expiry"):
            print(f"Token expiry    : {d['expiry']}")
        if d.get("channel_title"):
            print(f"Active channel  : {d['channel_title']} ({d.get('channel_handle') or 'no handle'}) [{d.get('channel_id')}]")
        if d.get("error"):
            print(f"Note            : {d['error']}")

    _emit(status, args.json, _fmt)


def auth_revoke(args: argparse.Namespace) -> None:
    load_env()
    token_file = _explicit_token_file(args)
    env_file = env_local_path()
    revoked_remote = False
    removed_local = False

    token_raw = None
    if token_file is not None and token_file.is_file():
        token_raw = token_file.read_text(encoding="utf-8")
        target = str(token_file)
    elif token_file is None and os.environ.get("YT_TOKEN_JSON", "").strip():
        token_raw = os.environ.get("YT_TOKEN_JSON", "")
        target = f"{env_file} (YT_TOKEN_JSON)"
    else:
        target = str(token_file or env_file)

    if token_raw:
        try:
            token_data = json.loads(token_raw)
            token_val = token_data.get("refresh_token") or token_data.get("token")
            if token_val:
                data = urllib.parse.urlencode({"token": token_val}).encode("utf-8")
                req = urllib.request.Request(
                    "https://oauth2.googleapis.com/revoke",
                    data=data,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    method="POST",
                )
                try:
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        revoked_remote = resp.status == 200
                except urllib.error.URLError:
                    revoked_remote = False
        except Exception:
            pass
        if token_file is not None:
            token_file.unlink(missing_ok=True)
        else:
            upsert_env_var("YT_TOKEN_JSON", None)
        removed_local = True

    result = {
        "revoked_remote": revoked_remote,
        "removed_local_token": removed_local,
        "token_path": target,
    }

    def _fmt(d):
        if d["removed_local_token"]:
            print(f"Removed local token: {d['token_path']}")
            print(f"Remote OAuth revoke: {'succeeded' if d['revoked_remote'] else 'skipped/unavailable'}")
        else:
            print(f"No local token found at {d['token_path']}.")

    _emit(result, args.json, _fmt)


# ---------------------------------------------------------------------------
# Command Handlers: CHANNEL
# ---------------------------------------------------------------------------

def _get_my_channel(youtube, parts: str = "snippet,statistics,contentDetails,brandingSettings,status") -> Dict[str, Any]:
    resp = youtube.channels().list(mine=True, part=parts).execute()
    items = resp.get("items", [])
    if not items:
        raise CLIError(
            "No YouTube channel found for the authenticated account. "
            "Make sure you selected the Cog & Code Brand Account during `auth login`."
        )
    return items[0]


def channel_info(args: argparse.Namespace) -> None:
    youtube = build_youtube_client(args)
    ch = _get_my_channel(youtube)
    snippet = ch.get("snippet", {})
    stats = ch.get("statistics", {})
    branding = ch.get("brandingSettings", {}).get("channel", {})
    uploads_id = ch.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
    result = {
        "id": ch.get("id"),
        "title": snippet.get("title"),
        "handle": snippet.get("customUrl"),
        "country": snippet.get("country") or branding.get("country"),
        "published_at": snippet.get("publishedAt"),
        "subscribers": int(stats.get("subscriberCount", 0)),
        "total_views": int(stats.get("viewCount", 0)),
        "video_count": int(stats.get("videoCount", 0)),
        "uploads_playlist_id": uploads_id,
        "keywords": branding.get("keywords", ""),
        "description": snippet.get("description", ""),
    }

    def _fmt(d):
        print(f"Channel          : {d['title']} ({d['handle'] or 'no handle'})")
        print(f"Channel ID       : {d['id']}")
        print(f"Country          : {d['country'] or 'Not set'}")
        print(f"Subscribers      : {d['subscribers']:,}")
        print(f"Total Views      : {d['total_views']:,}")
        print(f"Videos           : {d['video_count']:,}")
        print(f"Uploads Playlist : {d['uploads_playlist_id']}")
        if d["keywords"]:
            print(f"Keywords         : {d['keywords']}")
        if d["description"]:
            print(f"\nDescription:\n{d['description']}")

    _emit(result, args.json, _fmt)


def channel_update(args: argparse.Namespace) -> None:
    description = read_text_arg(args.description, args.description_file, "description")
    if description is None and args.keywords is None and args.country is None:
        raise CLIError("Specify at least one field to update: --description, --description-file, --keywords, or --country.")
    if args.country is not None and (len(args.country.strip()) != 2 or not args.country.strip().isalpha()):
        raise CLIError("--country must be a 2-letter ISO 3166-1 code (e.g., US, GB, IN).")

    if args.dry_run:
        payload = {
            "dry_run": True,
            "updates": {
                k: v for k, v in {
                    "description": description,
                    "keywords": args.keywords,
                    "country": args.country.upper() if args.country else None,
                }.items() if v is not None
            },
        }
        _emit(payload, args.json, lambda d: print(f"[DRY RUN] Would update channel brandingSettings:\n{json.dumps(d['updates'], indent=2)}"))
        return

    youtube = build_youtube_client(args)
    ch = _get_my_channel(youtube, parts="brandingSettings")
    branding = ch.get("brandingSettings", {})
    channel_settings = dict(branding.get("channel", {}))

    if description is not None:
        channel_settings["description"] = description
    if args.keywords is not None:
        channel_settings["keywords"] = args.keywords
    if args.country is not None:
        channel_settings["country"] = args.country.upper()

    body = {"id": ch["id"], "brandingSettings": {"channel": channel_settings}}
    updated = youtube.channels().update(part="brandingSettings", body=body).execute()
    result = {
        "id": updated.get("id"),
        "brandingSettings": updated.get("brandingSettings", {}).get("channel", {}),
    }

    def _fmt(d):
        print(f"Updated channel {d['id']}.")
        cs = d["brandingSettings"]
        print(f"  Country  : {cs.get('country', 'Not set')}")
        print(f"  Keywords : {cs.get('keywords', '')}")

    _emit(result, args.json, _fmt)


# ---------------------------------------------------------------------------
# Command Handlers: VIDEOS
# ---------------------------------------------------------------------------

def videos_list(args: argparse.Namespace) -> None:
    if args.limit <= 0:
        raise CLIError("--limit must be a positive integer.")
    youtube = build_youtube_client(args)
    ch = _get_my_channel(youtube, parts="contentDetails")
    uploads_id = ch.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
    if not uploads_id:
        raise CLIError("Could not determine the channel's uploads playlist ID.")

    # Collect video IDs cheaply via playlistItems.list (1 unit per 50 items)
    video_ids: List[str] = []
    page_token = None
    # Fetch slightly more if filtering locally so --limit still returns enough matches
    fetch_cap = args.limit if (not args.privacy and not args.query) else max(args.limit * 4, 200)
    while len(video_ids) < fetch_cap:
        batch_size = min(50, fetch_cap - len(video_ids))
        resp = youtube.playlistItems().list(
            part="contentDetails",
            playlistId=uploads_id,
            maxResults=batch_size,
            pageToken=page_token,
        ).execute()
        for item in resp.get("items", []):
            vid = item.get("contentDetails", {}).get("videoId")
            if vid:
                video_ids.append(vid)
        page_token = resp.get("nextPageToken")
        if not page_token:
            break

    # Hydrate full video metadata in batches of 50 via videos.list (1 unit per batch)
    videos: List[Dict[str, Any]] = []
    query_lower = args.query.lower() if args.query else None
    for idx in range(0, len(video_ids), 50):
        chunk = video_ids[idx : idx + 50]
        resp = youtube.videos().list(
            part="snippet,status,statistics,contentDetails",
            id=",".join(chunk),
        ).execute()
        for item in resp.get("items", []):
            snippet = item.get("snippet", {})
            status = item.get("status", {})
            stats = item.get("statistics", {})
            privacy = status.get("privacyStatus", "")
            if args.privacy and privacy != args.privacy:
                continue
            title = snippet.get("title", "")
            desc = snippet.get("description", "")
            if query_lower and query_lower not in title.lower() and query_lower not in desc.lower():
                continue
            videos.append({
                "id": item.get("id"),
                "title": title,
                "privacy": privacy,
                "publish_at": status.get("publishAt") or "",
                "published_at": snippet.get("publishedAt", ""),
                "duration": item.get("contentDetails", {}).get("duration", ""),
                "views": int(stats.get("viewCount", 0)),
                "likes": int(stats.get("likeCount", 0)),
                "url": f"https://youtu.be/{item.get('id')}",
            })
            if len(videos) >= args.limit:
                break
        if len(videos) >= args.limit:
            break

    def _fmt(rows):
        if not rows:
            print("No videos found matching the criteria.")
            return
        table_rows = [
            [
                v["id"],
                v["privacy"],
                (v["publish_at"] or v["published_at"])[:16].replace("T", " "),
                f"{v['views']:,}",
                _truncate(v["title"], 48),
            ]
            for v in rows
        ]
        print(_format_table(["VIDEO ID", "PRIVACY", "PUBLISHED / SCHED", "VIEWS", "TITLE"], table_rows))

    _emit(videos, args.json, _fmt)


_ISO_DUR = re.compile(r"^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?$")


def iso_duration_s(value: str) -> Optional[float]:
    """ISO 8601 video duration ("PT1M5S") in seconds, or None when it can't be read."""
    m = _ISO_DUR.match(value or "")
    if not m or not any(m.groups()):
        return None
    d, h, mi, sec = (float(g) if g else 0.0 for g in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + sec


def search_rows(items: List[Dict[str, Any]], now: dt.datetime, max_duration_s: Optional[float]) -> List[Dict[str, Any]]:
    """videos.list items -> rows with views per day since publishing (view velocity), filtered to Shorts-length
    videos when max_duration_s is set. Pure, so it is tested offline."""
    rows = []
    for item in items:
        sn, st, cd = item.get("snippet", {}), item.get("statistics", {}), item.get("contentDetails", {})
        dur = iso_duration_s(cd.get("duration", ""))
        if max_duration_s is not None and (dur is None or dur > max_duration_s):
            continue
        pub = sn.get("publishedAt", "")
        try:
            age_days = max((now - dt.datetime.fromisoformat(pub.replace("Z", "+00:00"))).total_seconds() / 86400, 1 / 24)
        except ValueError:
            age_days = None
        views = int(st.get("viewCount", 0) or 0)
        rows.append({
            "id": item.get("id"), "title": sn.get("title", ""), "channel": sn.get("channelTitle", ""),
            "published_at": pub, "age_days": round(age_days, 1) if age_days else None, "duration_s": dur,
            "views": views, "views_per_day": round(views / age_days) if age_days else None,
            "likes": int(st.get("likeCount", 0) or 0), "comments": int(st.get("commentCount", 0) or 0),
            "url": f"https://www.youtube.com/shorts/{item.get('id')}",
        })
    return sorted(rows, key=lambda r: -(r["views_per_day"] or 0))


def videos_search(args: argparse.Namespace) -> None:
    """Read-only search of public videos (search.list, then videos.list for stats). Used to study what performs in
    our niche and to cite demand evidence; it never downloads media."""
    if not 1 <= args.limit <= 50:
        raise CLIError("--limit must be between 1 and 50.")
    youtube = build_youtube_client(args)
    now = dt.datetime.now(dt.timezone.utc)
    after = (now - dt.timedelta(days=args.days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    kwargs: Dict[str, Any] = {"part": "id", "q": args.query, "type": "video", "order": args.order,
                              "publishedAfter": after, "maxResults": args.limit, "safeSearch": "moderate"}
    if args.region:
        kwargs["regionCode"] = args.region
    if not args.any_length:
        kwargs["videoDuration"] = "short"  # under 4 minutes; Shorts (<= 3 min) are filtered below
    resp = youtube.search().list(**kwargs).execute()
    ids = [it.get("id", {}).get("videoId") for it in resp.get("items", []) if it.get("id", {}).get("videoId")]
    items: List[Dict[str, Any]] = []
    if ids:
        items = youtube.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids)).execute().get("items", [])
    rows = search_rows(items, now, None if args.any_length else args.max_duration)
    result = {"query": args.query, "days": args.days, "order": args.order, "count": len(rows), "videos": rows}

    def _fmt(d):
        print(f"Search '{d['query']}' (last {d['days']} days, order={d['order']}): {d['count']} videos, by views/day")
        if not d["videos"]:
            return
        table_rows = [[v["id"], f"{v['views']:,}", f"{v['views_per_day'] or 0:,}", f"{v['duration_s'] or 0:.0f}s",
                       f"{v['age_days'] or 0:.0f}d", _truncate(v["channel"], 18), _truncate(v["title"], 40)]
                      for v in d["videos"]]
        print(_format_table(["VIDEO ID", "VIEWS", "VIEWS/DAY", "LEN", "AGE", "CHANNEL", "TITLE"], table_rows))

    _emit(result, args.json, _fmt)


def videos_get(args: argparse.Namespace) -> None:
    youtube = build_youtube_client(args)
    resp = youtube.videos().list(
        part="snippet,status,statistics,contentDetails,processingDetails",
        id=args.video_id,
    ).execute()
    items = resp.get("items", [])
    if not items:
        raise CLIError(f"Video not found: {args.video_id}")
    v = items[0]
    snippet = v.get("snippet", {})
    status = v.get("status", {})
    stats = v.get("statistics", {})
    proc = v.get("processingDetails", {})
    result = {
        "id": v.get("id"),
        "url": f"https://youtu.be/{v.get('id')}",
        "title": snippet.get("title"),
        "description": snippet.get("description"),
        "tags": snippet.get("tags", []),
        "category_id": snippet.get("categoryId"),
        "language": snippet.get("defaultLanguage"),
        "privacy": status.get("privacyStatus"),
        "publish_at": status.get("publishAt"),
        "made_for_kids": status.get("selfDeclaredMadeForKids"),
        "synthetic_media": status.get("containsSyntheticMedia"),
        "processing_status": proc.get("processingStatus"),
        "duration": v.get("contentDetails", {}).get("duration"),
        "views": int(stats.get("viewCount", 0)),
        "likes": int(stats.get("likeCount", 0)),
        "comments": int(stats.get("commentCount", 0)),
    }

    def _fmt(d):
        print(f"Title             : {d['title']}")
        print(f"URL               : {d['url']}")
        print(f"Privacy           : {d['privacy']}")
        if d["publish_at"]:
            print(f"Scheduled Publish : {d['publish_at']}")
        print(f"Processing Status : {d['processing_status'] or 'unknown'}")
        print(f"Category / Lang   : {d['category_id']} / {d['language'] or 'default'}")
        print(f"Made for Kids     : {d['made_for_kids']}")
        print(f"Synthetic Media   : {d['synthetic_media']}")
        print(f"Stats             : {d['views']:,} views | {d['likes']:,} likes | {d['comments']:,} comments")
        if d["tags"]:
            print(f"Tags              : {', '.join(d['tags'])}")
        if d["description"]:
            print(f"\nDescription:\n{d['description']}")

    _emit(result, args.json, _fmt)


def videos_upload(args: argparse.Namespace) -> None:
    video_path = validate_video_file(args.file)
    description = read_text_arg(args.description, args.description_file, "description") or ""
    tags = parse_tags(args.tags)

    thumb_path = validate_thumbnail_file(args.thumbnail) if args.thumbnail else None
    caption_path = validate_caption_file(args.captions) if args.captions else None

    body, warning = build_video_upload_body(
        title=args.title,
        description=description,
        tags=tags,
        category_id=args.category,
        language=args.language,
        privacy=args.privacy,
        publish_at=args.publish_at,
        made_for_kids=args.made_for_kids,
        synthetic_media=args.synthetic_media,
    )
    if warning:
        _eprint(warning)

    if args.dry_run:
        preview = {
            "dry_run": True,
            "file": str(video_path),
            "size_bytes": video_path.stat().st_size,
            "body": body,
            "notify_subscribers": args.notify_subscribers,
            "thumbnail": str(thumb_path) if thumb_path else None,
            "captions": str(caption_path) if caption_path else None,
            "playlist_id": args.playlist,
        }
        _emit(preview, args.json, lambda d: print(f"[DRY RUN] Upload payload validated:\n{json.dumps(d, indent=2)}"))
        return

    _, _, _, _, _, MediaFileUpload = _import_google_libs()
    youtube = build_youtube_client(args)

    chunk_bytes = max(args.chunk_size_mb, 1) * 1024 * 1024
    media = MediaFileUpload(str(video_path), chunksize=chunk_bytes, resumable=True)
    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
        notifySubscribers=args.notify_subscribers,
    )

    _eprint(f"Uploading {video_path.name} ({video_path.stat().st_size / (1024 * 1024):.2f} MB)...")
    response = None
    while response is None:
        status_obj, response = request.next_chunk()
        if status_obj:
            pct = int(status_obj.progress() * 100)
            _eprint(f"  Upload progress: {pct}%")

    video_id = response["id"]
    result: Dict[str, Any] = {
        "id": video_id,
        "url": f"https://youtu.be/{video_id}",
        "shorts_url": f"https://youtube.com/shorts/{video_id}",
        "title": response.get("snippet", {}).get("title"),
        "privacy": response.get("status", {}).get("privacyStatus"),
        "publish_at": response.get("status", {}).get("publishAt"),
        "thumbnail_set": False,
        "captions_uploaded": False,
        "playlist_added": False,
    }

    if thumb_path:
        upload_thumbnail_for_video(
            youtube,
            video_id,
            thumb_path,
            wait_processing=not args.no_wait_processing,
            timeout_secs=args.processing_timeout,
        )
        result["thumbnail_set"] = True

    if caption_path:
        upload_caption_for_video(
            youtube,
            video_id,
            caption_path,
            language=args.caption_lang,
            name=args.caption_name,
        )
        result["captions_uploaded"] = True

    if args.playlist:
        youtube.playlistItems().insert(
            part="snippet",
            body={
                "snippet": {
                    "playlistId": args.playlist,
                    "resourceId": {"kind": "youtube#video", "videoId": video_id},
                }
            },
        ).execute()
        result["playlist_added"] = True

    def _fmt(d):
        print("Upload complete.")
        print(f"  Video ID    : {d['id']}")
        print(f"  URL         : {d['url']}")
        print(f"  Shorts URL  : {d['shorts_url']}")
        print(f"  Privacy     : {d['privacy']}")
        if d["publish_at"]:
            print(f"  Scheduled   : {d['publish_at']}")
        if d["thumbnail_set"]:
            print("  Thumbnail   : Applied")
        if d["captions_uploaded"]:
            print("  Captions    : Uploaded")
        if d["playlist_added"]:
            print(f"  Playlist    : Added to {args.playlist}")

    _emit(result, args.json, _fmt)


def videos_update(args: argparse.Namespace) -> None:
    description = read_text_arg(args.description, args.description_file, "description")
    tags = parse_tags(args.tags)

    has_snippet_change = any(
        x is not None for x in (args.title, description, tags, args.category, args.language)
    )
    has_status_change = any(
        x is not None for x in (args.privacy, args.made_for_kids, args.synthetic_media)
    )
    if not has_snippet_change and not has_status_change:
        raise CLIError("Specify at least one field to update (e.g. --title, --description, --tags, --privacy).")

    if args.title is not None and len(args.title.strip()) > 100:
        raise CLIError(f"Video title is {len(args.title.strip())} characters (YouTube maximum is 100).")

    if args.dry_run:
        preview = {
            "dry_run": True,
            "video_id": args.video_id,
            "updates": {
                k: v for k, v in {
                    "title": args.title,
                    "description": description,
                    "tags": tags,
                    "categoryId": args.category,
                    "defaultLanguage": args.language,
                    "privacyStatus": args.privacy,
                    "selfDeclaredMadeForKids": args.made_for_kids,
                    "containsSyntheticMedia": args.synthetic_media,
                }.items() if v is not None
            },
        }
        _emit(preview, args.json, lambda d: print(f"[DRY RUN] Would update video {d['video_id']}:\n{json.dumps(d['updates'], indent=2)}"))
        return

    youtube = build_youtube_client(args)
    parts_needed = []
    if has_snippet_change:
        parts_needed.append("snippet")
    if has_status_change:
        parts_needed.append("status")

    existing_resp = youtube.videos().list(part=",".join(parts_needed), id=args.video_id).execute()
    items = existing_resp.get("items", [])
    if not items:
        raise CLIError(f"Video not found: {args.video_id}")
    existing = items[0]

    body: Dict[str, Any] = {"id": args.video_id}
    if has_snippet_change:
        snippet = dict(existing.get("snippet", {}))
        if args.title is not None:
            snippet["title"] = args.title.strip()
        if description is not None:
            snippet["description"] = description
        if tags is not None:
            snippet["tags"] = tags
        if args.category is not None:
            snippet["categoryId"] = str(args.category)
        if args.language is not None:
            snippet["defaultLanguage"] = args.language
            snippet["defaultAudioLanguage"] = args.language
        body["snippet"] = snippet

    if has_status_change:
        status = dict(existing.get("status", {}))
        if args.privacy is not None:
            status["privacyStatus"] = args.privacy
        if args.made_for_kids is not None:
            status["selfDeclaredMadeForKids"] = bool(args.made_for_kids)
        if args.synthetic_media is not None:
            status["containsSyntheticMedia"] = bool(args.synthetic_media)
        body["status"] = status

    updated = youtube.videos().update(part=",".join(parts_needed), body=body).execute()
    result = {
        "id": updated.get("id"),
        "title": updated.get("snippet", {}).get("title"),
        "privacy": updated.get("status", {}).get("privacyStatus"),
        "updated_parts": parts_needed,
    }
    _emit(result, args.json, lambda d: print(f"Updated video {d['id']} ({', '.join(d['updated_parts'])})."))


def videos_schedule(args: argparse.Namespace) -> None:
    publish_at_utc = parse_rfc3339_utc(args.publish_at, require_future=True)
    if args.dry_run:
        preview = {
            "dry_run": True,
            "video_id": args.video_id,
            "status": {"privacyStatus": "private", "publishAt": publish_at_utc},
        }
        _emit(preview, args.json, lambda d: print(f"[DRY RUN] Would schedule {d['video_id']} for {publish_at_utc} (privacyStatus='private')."))
        return

    youtube = build_youtube_client(args)
    existing_resp = youtube.videos().list(part="status", id=args.video_id).execute()
    items = existing_resp.get("items", [])
    if not items:
        raise CLIError(f"Video not found: {args.video_id}")
    status = dict(items[0].get("status", {}))
    status["privacyStatus"] = "private"
    status["publishAt"] = publish_at_utc

    updated = youtube.videos().update(
        part="status",
        body={"id": args.video_id, "status": status},
    ).execute()
    result = {
        "id": updated.get("id"),
        "privacy": updated.get("status", {}).get("privacyStatus"),
        "publish_at": updated.get("status", {}).get("publishAt"),
    }
    _emit(result, args.json, lambda d: print(f"Scheduled video {d['id']} for {d['publish_at']} (privacy: {d['privacy']})."))


def videos_thumbnail(args: argparse.Namespace) -> None:
    thumb_path = validate_thumbnail_file(args.file)
    if args.dry_run:
        preview = {
            "dry_run": True,
            "video_id": args.video_id,
            "thumbnail": str(thumb_path),
            "size_bytes": thumb_path.stat().st_size,
            "wait_processing": not args.no_wait_processing,
        }
        _emit(preview, args.json, lambda d: print(f"[DRY RUN] Would upload thumbnail {d['thumbnail']} for video {d['video_id']}."))
        return

    youtube = build_youtube_client(args)
    resp = upload_thumbnail_for_video(
        youtube,
        args.video_id,
        thumb_path,
        wait_processing=not args.no_wait_processing,
        timeout_secs=args.processing_timeout,
        poll_interval_secs=args.poll_interval,
    )
    result = {"video_id": args.video_id, "thumbnail": str(thumb_path), "items": resp.get("items", [])}
    _emit(result, args.json, lambda d: print(f"Thumbnail applied to video {d['video_id']}."))


def videos_caption(args: argparse.Namespace) -> None:
    caption_path = validate_caption_file(args.file)
    if args.dry_run:
        preview = {
            "dry_run": True,
            "video_id": args.video_id,
            "file": str(caption_path),
            "language": args.lang,
            "name": args.name,
            "is_draft": args.draft,
        }
        _emit(preview, args.json, lambda d: print(f"[DRY RUN] Would upload captions {d['file']} ({d['language']}) to {d['video_id']}."))
        return

    youtube = build_youtube_client(args)
    resp = upload_caption_for_video(
        youtube,
        args.video_id,
        caption_path,
        language=args.lang,
        name=args.name,
        is_draft=args.draft,
    )
    result = {
        "caption_id": resp.get("id"),
        "video_id": args.video_id,
        "language": resp.get("snippet", {}).get("language"),
        "name": resp.get("snippet", {}).get("name"),
    }
    _emit(result, args.json, lambda d: print(f"Uploaded caption track '{d['name']}' ({d['language']}) to video {d['video_id']}."))


def _confirm_destructive(prompt_text: str, force_yes: bool) -> None:
    if force_yes:
        return
    if not sys.stdin.isatty():
        raise CLIError("Destructive action requires --yes when running non-interactively.")
    answer = input(f"{prompt_text} [y/N]: ").strip().lower()
    if answer not in ("y", "yes"):
        raise CLIError("Aborted by user.")


def videos_delete(args: argparse.Namespace) -> None:
    if args.dry_run:
        _emit({"dry_run": True, "delete_video_id": args.video_id}, args.json, lambda d: print(f"[DRY RUN] Would permanently delete video {d['delete_video_id']}."))
        return
    _confirm_destructive(f"Permanently delete YouTube video '{args.video_id}'? This cannot be undone.", args.yes)
    youtube = build_youtube_client(args)
    youtube.videos().delete(id=args.video_id).execute()
    _emit({"deleted": True, "video_id": args.video_id}, args.json, lambda d: print(f"Deleted video {d['video_id']}."))


# ---------------------------------------------------------------------------
# Command Handlers: PLAYLISTS
# ---------------------------------------------------------------------------

def playlists_list(args: argparse.Namespace) -> None:
    youtube = build_youtube_client(args)
    playlists: List[Dict[str, Any]] = []
    page_token = None
    while len(playlists) < args.limit:
        batch_size = min(50, args.limit - len(playlists))
        resp = youtube.playlists().list(
            mine=True,
            part="snippet,status,contentDetails",
            maxResults=batch_size,
            pageToken=page_token,
        ).execute()
        for item in resp.get("items", []):
            playlists.append({
                "id": item.get("id"),
                "title": item.get("snippet", {}).get("title", ""),
                "privacy": item.get("status", {}).get("privacyStatus", ""),
                "item_count": item.get("contentDetails", {}).get("itemCount", 0),
                "description": item.get("snippet", {}).get("description", ""),
            })
        page_token = resp.get("nextPageToken")
        if not page_token:
            break

    def _fmt(rows):
        if not rows:
            print("No playlists found.")
            return
        print(_format_table(
            ["PLAYLIST ID", "PRIVACY", "ITEMS", "TITLE"],
            [[p["id"], p["privacy"], p["item_count"], _truncate(p["title"], 48)] for p in rows],
        ))

    _emit(playlists, args.json, _fmt)


def playlists_create(args: argparse.Namespace) -> None:
    description = read_text_arg(args.description, args.description_file, "description") or ""
    body = {
        "snippet": {"title": args.title.strip(), "description": description},
        "status": {"privacyStatus": args.privacy},
    }
    if args.dry_run:
        _emit({"dry_run": True, "body": body}, args.json, lambda d: print(f"[DRY RUN] Would create playlist:\n{json.dumps(d['body'], indent=2)}"))
        return

    youtube = build_youtube_client(args)
    resp = youtube.playlists().insert(part="snippet,status", body=body).execute()
    result = {
        "id": resp.get("id"),
        "title": resp.get("snippet", {}).get("title"),
        "privacy": resp.get("status", {}).get("privacyStatus"),
        "url": f"https://www.youtube.com/playlist?list={resp.get('id')}",
    }
    _emit(result, args.json, lambda d: print(f"Created playlist '{d['title']}' ({d['privacy']}): {d['url']}"))


def playlists_update(args: argparse.Namespace) -> None:
    description = read_text_arg(args.description, args.description_file, "description")
    if args.title is None and description is None and args.privacy is None:
        raise CLIError("Specify at least one field to update: --title, --description, --description-file, or --privacy.")
    if args.dry_run:
        updates = {k: v for k, v in {"title": args.title, "description": description, "privacy": args.privacy}.items() if v is not None}
        _emit({"dry_run": True, "playlist_id": args.playlist_id, "updates": updates}, args.json, lambda d: print(f"[DRY RUN] Would update playlist {d['playlist_id']}: {d['updates']}"))
        return

    youtube = build_youtube_client(args)
    resp = youtube.playlists().list(id=args.playlist_id, part="snippet,status").execute()
    items = resp.get("items", [])
    if not items:
        raise CLIError(f"Playlist not found: {args.playlist_id}")
    existing = items[0]
    snippet = dict(existing.get("snippet", {}))
    status = dict(existing.get("status", {}))
    if args.title is not None:
        snippet["title"] = args.title.strip()
    if description is not None:
        snippet["description"] = description
    if args.privacy is not None:
        status["privacyStatus"] = args.privacy

    updated = youtube.playlists().update(
        part="snippet,status",
        body={"id": args.playlist_id, "snippet": snippet, "status": status},
    ).execute()
    result = {
        "id": updated.get("id"),
        "title": updated.get("snippet", {}).get("title"),
        "privacy": updated.get("status", {}).get("privacyStatus"),
    }
    _emit(result, args.json, lambda d: print(f"Updated playlist {d['id']} ('{d['title']}', {d['privacy']})."))


def playlists_delete(args: argparse.Namespace) -> None:
    if args.dry_run:
        _emit({"dry_run": True, "delete_playlist_id": args.playlist_id}, args.json, lambda d: print(f"[DRY RUN] Would delete playlist {d['delete_playlist_id']}."))
        return
    _confirm_destructive(f"Delete playlist '{args.playlist_id}'? (Videos inside will NOT be deleted.)", args.yes)
    youtube = build_youtube_client(args)
    youtube.playlists().delete(id=args.playlist_id).execute()
    _emit({"deleted": True, "playlist_id": args.playlist_id}, args.json, lambda d: print(f"Deleted playlist {d['playlist_id']}."))


def playlists_items(args: argparse.Namespace) -> None:
    youtube = build_youtube_client(args)
    items: List[Dict[str, Any]] = []
    page_token = None
    while len(items) < args.limit:
        batch_size = min(50, args.limit - len(items))
        resp = youtube.playlistItems().list(
            playlistId=args.playlist_id,
            part="snippet,contentDetails",
            maxResults=batch_size,
            pageToken=page_token,
        ).execute()
        for item in resp.get("items", []):
            snippet = item.get("snippet", {})
            items.append({
                "playlist_item_id": item.get("id"),
                "position": snippet.get("position", 0),
                "video_id": item.get("contentDetails", {}).get("videoId") or snippet.get("resourceId", {}).get("videoId"),
                "title": snippet.get("title", ""),
            })
        page_token = resp.get("nextPageToken")
        if not page_token:
            break

    def _fmt(rows):
        if not rows:
            print("Playlist has no items.")
            return
        print(_format_table(
            ["POS", "VIDEO ID", "PLAYLIST ITEM ID", "TITLE"],
            [[r["position"], r["video_id"], r["playlist_item_id"], _truncate(r["title"], 44)] for r in rows],
        ))

    _emit(items, args.json, _fmt)


def playlists_add_video(args: argparse.Namespace) -> None:
    snippet: Dict[str, Any] = {
        "playlistId": args.playlist_id,
        "resourceId": {"kind": "youtube#video", "videoId": args.video_id},
    }
    if args.position is not None:
        snippet["position"] = args.position
    if args.dry_run:
        _emit({"dry_run": True, "snippet": snippet}, args.json, lambda d: print(f"[DRY RUN] Would add video {args.video_id} to playlist {args.playlist_id}."))
        return

    youtube = build_youtube_client(args)
    resp = youtube.playlistItems().insert(part="snippet", body={"snippet": snippet}).execute()
    result = {
        "playlist_item_id": resp.get("id"),
        "playlist_id": args.playlist_id,
        "video_id": args.video_id,
        "position": resp.get("snippet", {}).get("position"),
    }
    _emit(result, args.json, lambda d: print(f"Added video {d['video_id']} to playlist {d['playlist_id']} (item ID: {d['playlist_item_id']})."))


def playlists_remove_video(args: argparse.Namespace) -> None:
    if not args.playlist_item_id and not args.video_id:
        raise CLIError("Provide either --playlist-item-id or --video-id.")
    if args.dry_run:
        _emit(
            {"dry_run": True, "playlist_id": args.playlist_id, "video_id": args.video_id, "playlist_item_id": args.playlist_item_id},
            args.json,
            lambda d: print(f"[DRY RUN] Would remove item from playlist {d['playlist_id']}."),
        )
        return

    youtube = build_youtube_client(args)
    item_id = args.playlist_item_id
    if not item_id:
        page_token = None
        while not item_id:
            resp = youtube.playlistItems().list(
                playlistId=args.playlist_id,
                part="contentDetails",
                maxResults=50,
                pageToken=page_token,
            ).execute()
            for item in resp.get("items", []):
                if item.get("contentDetails", {}).get("videoId") == args.video_id:
                    item_id = item.get("id")
                    break
            page_token = resp.get("nextPageToken")
            if not page_token:
                break
        if not item_id:
            raise CLIError(f"Video '{args.video_id}' was not found in playlist '{args.playlist_id}'.")

    youtube.playlistItems().delete(id=item_id).execute()
    _emit(
        {"removed": True, "playlist_id": args.playlist_id, "playlist_item_id": item_id},
        args.json,
        lambda d: print(f"Removed playlist item {d['playlist_item_id']} from playlist {d['playlist_id']}."),
    )


# ---------------------------------------------------------------------------
# Command Handlers: ANALYTICS
# ---------------------------------------------------------------------------

def _analytics_filter(content_type: str) -> Optional[str]:
    if content_type == "shorts":
        return "creatorContentType==SHORTS"
    if content_type == "video":
        return "creatorContentType==VIDEO_ON_DEMAND"
    return None


def _rows_to_dicts(resp: Dict[str, Any]) -> List[Dict[str, Any]]:
    headers = [col["name"] for col in resp.get("columnHeaders", [])]
    return [dict(zip(headers, row)) for row in resp.get("rows", [])]


def analytics_summary(args: argparse.Namespace) -> None:
    start_date, end_date = resolve_date_range(args.start_date, args.end_date, args.days)
    analytics = build_analytics_client(args)
    query_kwargs: Dict[str, Any] = {
        "ids": "channel==MINE",
        "startDate": start_date,
        "endDate": end_date,
        "metrics": ANALYTICS_CORE_METRICS,
    }
    if args.by_day:
        query_kwargs["dimensions"] = "day"
        query_kwargs["sort"] = "day"
    flt = _analytics_filter(args.content_type)
    if flt:
        query_kwargs["filters"] = flt

    resp = analytics.reports().query(**query_kwargs).execute()
    rows = _rows_to_dicts(resp)
    result = {
        "start_date": start_date,
        "end_date": end_date,
        "content_type": args.content_type,
        "rows": rows,
    }

    def _fmt(d):
        print(f"Analytics Summary ({d['start_date']} to {d['end_date']}, filter={d['content_type']})")
        if not d["rows"]:
            print("  No analytics data returned for this period.")
            return
        if args.by_day:
            table_rows = [
                [
                    r.get("day", ""),
                    f"{int(r.get('views', 0)):,}",
                    f"{int(r.get('engagedViews', 0)):,}",
                    f"{float(r.get('averageViewPercentage', 0)):.1f}%",
                    f"{int(r.get('subscribersGained', 0)) - int(r.get('subscribersLost', 0)):+d}",
                ]
                for r in d["rows"]
            ]
            print(_format_table(["DAY", "VIEWS", "ENGAGED VIEWS", "AVG VIEW %", "NET SUBS"], table_rows))
        else:
            r = d["rows"][0]
            net_subs = int(r.get("subscribersGained", 0)) - int(r.get("subscribersLost", 0))
            print(f"  Views                 : {int(r.get('views', 0)):,}")
            print(f"  Engaged Views (YPP)   : {int(r.get('engagedViews', 0)):,}")
            print(f"  Watch Time (minutes)  : {int(r.get('estimatedMinutesWatched', 0)):,}")
            print(f"  Avg View Duration (s) : {float(r.get('averageViewDuration', 0)):.1f}s")
            print(f"  Avg View Percentage   : {float(r.get('averageViewPercentage', 0)):.1f}%")
            print(f"  Subscribers (Net)     : {net_subs:+d} (+{int(r.get('subscribersGained', 0))} / -{int(r.get('subscribersLost', 0))})")
            print(f"  Likes / Comments / Sh : {int(r.get('likes', 0)):,} / {int(r.get('comments', 0)):,} / {int(r.get('shares', 0)):,}")

    _emit(result, args.json, _fmt)


def analytics_videos(args: argparse.Namespace) -> None:
    start_date, end_date = resolve_date_range(args.start_date, args.end_date, args.days)
    analytics = build_analytics_client(args)
    query_kwargs: Dict[str, Any] = {
        "ids": "channel==MINE",
        "startDate": start_date,
        "endDate": end_date,
        "dimensions": "video",
        "metrics": ANALYTICS_CORE_METRICS,
        "sort": f"-{args.sort}",
        "maxResults": args.limit,
    }
    filters = [f for f in (_analytics_filter(args.content_type),) if f]
    video_ids = [v.strip() for chunk in (args.video_id or []) for v in chunk.split(",") if v.strip()]
    if video_ids:
        # Restrict the report to specific videos.
        filters.append("video==" + ",".join(video_ids))
    if filters:
        query_kwargs["filters"] = ";".join(filters)

    resp = analytics.reports().query(**query_kwargs).execute()
    rows = _rows_to_dicts(resp)

    # Enrich video IDs with titles in a single cheap videos.list call (1 unit)
    titles_by_id: Dict[str, str] = {}
    if rows:
        vid_ids = [r["video"] for r in rows if r.get("video")]
        if vid_ids:
            youtube = build_youtube_client(args)
            for idx in range(0, len(vid_ids), 50):
                meta = youtube.videos().list(part="snippet", id=",".join(vid_ids[idx : idx + 50])).execute()
                for item in meta.get("items", []):
                    titles_by_id[item["id"]] = item.get("snippet", {}).get("title", "")
    for r in rows:
        r["title"] = titles_by_id.get(r.get("video", ""), "")

    result = {
        "start_date": start_date,
        "end_date": end_date,
        "content_type": args.content_type,
        "videos": rows,
    }

    def _fmt(d):
        print(f"Top Videos ({d['start_date']} to {d['end_date']}, filter={d['content_type']})")
        if not d["videos"]:
            print("  No video analytics returned for this period.")
            return
        table_rows = [
            [
                r.get("video", ""),
                f"{int(r.get('engagedViews', 0)):,}",
                f"{int(r.get('views', 0)):,}",
                f"{float(r.get('averageViewPercentage', 0)):.1f}%",
                f"+{int(r.get('subscribersGained', 0))}",
                _truncate(r.get("title", ""), 40),
            ]
            for r in d["videos"]
        ]
        print(_format_table(["VIDEO ID", "ENGAGED", "VIEWS", "AVG %", "SUBS", "TITLE"], table_rows))

    _emit(result, args.json, _fmt)


def analytics_countries(args: argparse.Namespace) -> None:
    start_date, end_date = resolve_date_range(args.start_date, args.end_date, args.days)
    analytics = build_analytics_client(args)
    query_kwargs: Dict[str, Any] = {
        "ids": "channel==MINE",
        "startDate": start_date,
        "endDate": end_date,
        "dimensions": "country",
        "metrics": "views,engagedViews,estimatedMinutesWatched,averageViewPercentage",
        "sort": "-engagedViews",
        "maxResults": args.limit,
    }
    flt = _analytics_filter(args.content_type)
    if flt:
        query_kwargs["filters"] = flt

    resp = analytics.reports().query(**query_kwargs).execute()
    rows = _rows_to_dicts(resp)

    total_engaged = sum(int(r.get("engagedViews", 0)) for r in rows)
    tier1_engaged = sum(int(r.get("engagedViews", 0)) for r in rows if r.get("country") in TIER_1_COUNTRIES)
    tier1_pct = (tier1_engaged / total_engaged * 100.0) if total_engaged > 0 else 0.0

    for r in rows:
        code = r.get("country", "")
        ev = int(r.get("engagedViews", 0))
        r["tier_1"] = code in TIER_1_COUNTRIES
        r["engaged_share_pct"] = round((ev / total_engaged * 100.0), 2) if total_engaged > 0 else 0.0

    result = {
        "start_date": start_date,
        "end_date": end_date,
        "content_type": args.content_type,
        "total_engaged_views": total_engaged,
        "tier_1_engaged_views": tier1_engaged,
        "tier_1_share_pct": round(tier1_pct, 2),
        "countries": rows,
    }

    def _fmt(d):
        print(f"Audience by Country ({d['start_date']} to {d['end_date']}, filter={d['content_type']})")
        if not d["countries"]:
            print("  No country analytics returned for this period.")
            return
        print(f"Tier-1 Engaged View Share: {d['tier_1_share_pct']:.1f}% ({d['tier_1_engaged_views']:,} / {d['total_engaged_views']:,})\n")
        table_rows = [
            [
                r.get("country", ""),
                "Tier-1" if r["tier_1"] else "-",
                f"{int(r.get('engagedViews', 0)):,}",
                f"{r['engaged_share_pct']:.1f}%",
                f"{int(r.get('views', 0)):,}",
                f"{float(r.get('averageViewPercentage', 0)):.1f}%",
            ]
            for r in d["countries"]
        ]
        print(_format_table(["COUNTRY", "TIER", "ENGAGED", "SHARE", "VIEWS", "AVG %"], table_rows))

    _emit(result, args.json, _fmt)


def retention_drops(points: List[Dict[str, float]], min_drop: float = 0.04) -> List[Dict[str, float]]:
    """The steepest falls in an audience-retention curve: consecutive points whose watch ratio drops by at
    least `min_drop` (absolute), steepest first. Pure, so the retro and tests can use it offline."""
    drops = []
    for a, b in zip(points, points[1:]):
        d = float(a["watch_ratio"]) - float(b["watch_ratio"])
        if d >= min_drop:
            drop = {"from_ratio": a["elapsed_ratio"], "to_ratio": b["elapsed_ratio"], "drop": round(d, 4)}
            if "time_s" in a:
                drop["time_s"] = a["time_s"]
            drops.append(drop)
    return sorted(drops, key=lambda x: -x["drop"])


def analytics_retention(args: argparse.Namespace) -> None:
    """Audience retention for one video (read-only): watch ratio by elapsed-time ratio. With --duration the
    points also carry seconds, so the retro can map each drop to a beat (quality plan, step 20)."""
    start_date, end_date = resolve_date_range(args.start_date, args.end_date, args.days)
    analytics = build_analytics_client(args)
    resp = analytics.reports().query(
        ids="channel==MINE", startDate=start_date, endDate=end_date,
        dimensions="elapsedVideoTimeRatio", metrics="audienceWatchRatio,relativeRetentionPerformance",
        filters=f"video=={args.video_id}", sort="elapsedVideoTimeRatio",
    ).execute()
    points = []
    for r in _rows_to_dicts(resp):
        pt = {"elapsed_ratio": float(r.get("elapsedVideoTimeRatio", 0)),
              "watch_ratio": float(r.get("audienceWatchRatio", 0)),
              "relative": float(r.get("relativeRetentionPerformance", 0) or 0)}
        if args.duration:
            pt["time_s"] = round(pt["elapsed_ratio"] * args.duration, 2)
        points.append(pt)
    result = {"video_id": args.video_id, "start_date": start_date, "end_date": end_date,
              "duration_s": args.duration, "points": points, "drops": retention_drops(points)[:8]}

    def _fmt(d):
        print(f"Retention {d['video_id']} ({d['start_date']} to {d['end_date']}): {len(d['points'])} points")
        if not d["points"]:
            print("  No retention data yet (it can take a few days to appear).")
            return
        for dr in d["drops"]:
            at = f"{dr['time_s']:.1f}s" if "time_s" in dr else f"{dr['from_ratio']:.0%}"
            print(f"  drop {dr['drop']:.0%} at {at}")

    _emit(result, args.json, _fmt)


# ---------------------------------------------------------------------------
# Argument Parser Construction
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cog-yt",
        description="Cog & Code (@cogandcode) — YouTube Channel Management CLI",
    )
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON.")
    parser.add_argument("--client-secrets", help="Path to Google OAuth client_secret.json (overrides YT_CLIENT_SECRETS).")
    parser.add_argument("--token", help="Path to OAuth token.json (overrides YT_TOKEN_PATH).")

    subparsers = parser.add_subparsers(dest="group", required=True)

    # --- auth ---
    p_auth = subparsers.add_parser("auth", help="Manage YouTube OAuth 2.0 authentication.")
    sp_auth = p_auth.add_subparsers(dest="action", required=True)

    p_auth_login = sp_auth.add_parser("login", help="Authenticate with Google OAuth and save token.")
    p_auth_login.add_argument("--force", action="store_true", help="Force new browser login (e.g., to switch Brand Account).")
    p_auth_login.add_argument("--no-browser", action="store_true", help="Print the auth URL instead of opening a browser automatically.")
    p_auth_login.set_defaults(func=auth_login)

    p_auth_status = sp_auth.add_parser("status", help="Show local OAuth status and optionally verify active channel.")
    p_auth_status.add_argument("--verify", action="store_true", help="Call YouTube API to verify the connected channel.")
    p_auth_status.set_defaults(func=auth_status)

    p_auth_revoke = sp_auth.add_parser("revoke", help="Revoke and delete the local OAuth token.")
    p_auth_revoke.set_defaults(func=auth_revoke)

    # --- channel ---
    p_ch = subparsers.add_parser("channel", help="Inspect or update channel details.")
    sp_ch = p_ch.add_subparsers(dest="action", required=True)

    p_ch_info = sp_ch.add_parser("info", help="Fetch channel metadata, handle, and statistics.")
    p_ch_info.set_defaults(func=channel_info)

    p_ch_upd = sp_ch.add_parser("update", help="Update channel description, keywords, or country.")
    p_ch_upd.add_argument("--description", help="New channel description text.")
    p_ch_upd.add_argument("--description-file", help="Path to a UTF-8 text file containing the channel description.")
    p_ch_upd.add_argument("--keywords", help="Space-separated channel keywords (quote multi-word phrases).")
    p_ch_upd.add_argument("--country", help="2-letter ISO country code (e.g., US, GB, IN).")
    p_ch_upd.add_argument("--dry-run", action="store_true", help="Validate and preview changes without calling the API.")
    p_ch_upd.set_defaults(func=channel_update)

    # --- videos ---
    p_vid = subparsers.add_parser("videos", help="Upload, schedule, inspect, update, or delete videos & Shorts.")
    sp_vid = p_vid.add_subparsers(dest="action", required=True)

    p_vid_list = sp_vid.add_parser("list", help="List uploaded videos (quota-efficient via uploads playlist).")
    p_vid_list.add_argument("--limit", type=int, default=25, help="Maximum videos to display (default: 25).")
    p_vid_list.add_argument("--privacy", choices=VALID_PRIVACY_STATUSES, help="Filter by privacy status.")
    p_vid_list.add_argument("--query", help="Filter locally by substring in title or description.")
    p_vid_list.set_defaults(func=videos_list)

    p_vid_search = sp_vid.add_parser("search", help="Search public videos (read-only) with view velocity, for reference study and demand evidence.")
    p_vid_search.add_argument("--query", required=True, help="Search terms.")
    p_vid_search.add_argument("--days", type=int, default=90, help="Only videos published in the last N days (default: 90).")
    p_vid_search.add_argument("--order", choices=("viewCount", "relevance", "date", "rating"), default="viewCount",
                              help="search.list order before the views/day sort (default: viewCount).")
    p_vid_search.add_argument("--limit", type=int, default=25, help="Results to fetch, 1-50 (default: 25).")
    p_vid_search.add_argument("--max-duration", type=float, default=180.0, help="Keep videos up to N seconds (default: 180, the Shorts limit).")
    p_vid_search.add_argument("--any-length", action="store_true", help="Do not restrict to Shorts length.")
    p_vid_search.add_argument("--region", help="ISO 3166-1 region code, e.g. US.")
    p_vid_search.set_defaults(func=videos_search)

    p_vid_get = sp_vid.add_parser("get", help="Show full metadata and processing status for a video.")
    p_vid_get.add_argument("video_id", help="YouTube video ID.")
    p_vid_get.set_defaults(func=videos_get)

    p_vid_up = sp_vid.add_parser("upload", help="Upload a video or YouTube Short with optional schedule, thumbnail, and captions.")
    p_vid_up.add_argument("--file", required=True, help="Path to video file (.mp4, .mov, .webm, etc.).")
    p_vid_up.add_argument("--title", required=True, help="Video title (max 100 characters).")
    p_vid_up.add_argument("--description", help="Video description text.")
    p_vid_up.add_argument("--description-file", help="Path to a text file for the description.")
    p_vid_up.add_argument("--tags", help="Comma-separated tags.")
    p_vid_up.add_argument("--category", default=DEFAULT_CATEGORY_ID, help=f"YouTube category ID (default: {DEFAULT_CATEGORY_ID} Science & Technology).")
    p_vid_up.add_argument("--language", default=DEFAULT_LANGUAGE, help=f"Default metadata/audio language (default: {DEFAULT_LANGUAGE}).")
    p_vid_up.add_argument("--privacy", choices=VALID_PRIVACY_STATUSES, default=DEFAULT_PRIVACY, help=f"Privacy status (default: {DEFAULT_PRIVACY}).")
    p_vid_up.add_argument("--publish-at", help="Schedule publication time in RFC 3339 format (e.g., 2026-12-20T15:00:00Z). Automatically sets privacy to 'private'.")
    p_vid_up.add_argument("--made-for-kids", action=argparse.BooleanOptionalAction, default=False, help="Set selfDeclaredMadeForKids flag (default: false).")
    p_vid_up.add_argument("--synthetic-media", action=argparse.BooleanOptionalAction, default=False, help="Set containsSyntheticMedia disclosure flag (default: false).")
    p_vid_up.add_argument("--notify-subscribers", action=argparse.BooleanOptionalAction, default=True, help="Notify subscribers on publish (default: true).")
    p_vid_up.add_argument("--thumbnail", help="Optional custom thumbnail (.jpg/.png, <= 2 MB).")
    p_vid_up.add_argument("--no-wait-processing", action="store_true", help="Do not poll processingStatus before uploading thumbnail.")
    p_vid_up.add_argument("--processing-timeout", type=int, default=300, help="Seconds to wait for processing before thumbnail upload (default: 300).")
    p_vid_up.add_argument("--captions", help="Optional caption file (.srt/.vtt/.sbv) to upload.")
    p_vid_up.add_argument("--caption-lang", default=DEFAULT_LANGUAGE, help=f"Caption track language (default: {DEFAULT_LANGUAGE}).")
    p_vid_up.add_argument("--caption-name", default="English", help="Caption track label (default: English).")
    p_vid_up.add_argument("--playlist", help="Optional playlist ID to add the uploaded video to.")
    p_vid_up.add_argument("--chunk-size-mb", type=int, default=8, help="Resumable upload chunk size in MB (default: 8).")
    p_vid_up.add_argument("--dry-run", action="store_true", help="Validate files and preview request payload without uploading.")
    p_vid_up.set_defaults(func=videos_upload)

    p_vid_upd = sp_vid.add_parser("update", help="Update metadata or status of an existing video.")
    p_vid_upd.add_argument("video_id", help="YouTube video ID.")
    p_vid_upd.add_argument("--title", help="New video title.")
    p_vid_upd.add_argument("--description", help="New video description.")
    p_vid_upd.add_argument("--description-file", help="Path to a text file for the description.")
    p_vid_upd.add_argument("--tags", help="Comma-separated tags (replaces existing tags).")
    p_vid_upd.add_argument("--category", help="YouTube category ID.")
    p_vid_upd.add_argument("--language", help="Default metadata/audio language (e.g., en-US).")
    p_vid_upd.add_argument("--privacy", choices=VALID_PRIVACY_STATUSES, help="New privacy status.")
    p_vid_upd.add_argument("--made-for-kids", action=argparse.BooleanOptionalAction, default=None, help="Set selfDeclaredMadeForKids flag.")
    p_vid_upd.add_argument("--synthetic-media", action=argparse.BooleanOptionalAction, default=None, help="Set containsSyntheticMedia flag.")
    p_vid_upd.add_argument("--dry-run", action="store_true", help="Validate and preview changes without calling the API.")
    p_vid_upd.set_defaults(func=videos_update)

    p_vid_sched = sp_vid.add_parser("schedule", help="Schedule a video's publication time (sets privacy to private).")
    p_vid_sched.add_argument("video_id", help="YouTube video ID.")
    p_vid_sched.add_argument("--publish-at", required=True, help="Future RFC 3339 timestamp (e.g., 2026-12-20T15:00:00Z).")
    p_vid_sched.add_argument("--dry-run", action="store_true", help="Validate timestamp and preview payload.")
    p_vid_sched.set_defaults(func=videos_schedule)

    p_vid_thumb = sp_vid.add_parser("thumbnail", help="Set a custom thumbnail (polls processing status for Shorts safety).")
    p_vid_thumb.add_argument("video_id", help="YouTube video ID.")
    p_vid_thumb.add_argument("--file", required=True, help="Path to JPEG or PNG image (<= 2 MB).")
    p_vid_thumb.add_argument("--no-wait-processing", action="store_true", help="Upload immediately without checking processingStatus.")
    p_vid_thumb.add_argument("--processing-timeout", type=int, default=300, help="Seconds to wait for processing (default: 300).")
    p_vid_thumb.add_argument("--poll-interval", type=int, default=5, help="Seconds between processing status checks (default: 5).")
    p_vid_thumb.add_argument("--dry-run", action="store_true", help="Validate image without calling the API.")
    p_vid_thumb.set_defaults(func=videos_thumbnail)

    p_vid_cap = sp_vid.add_parser("caption", help="Upload an .srt/.vtt/.sbv caption track to a video.")
    p_vid_cap.add_argument("video_id", help="YouTube video ID.")
    p_vid_cap.add_argument("--file", required=True, help="Path to caption file (.srt, .vtt, or .sbv).")
    p_vid_cap.add_argument("--lang", default=DEFAULT_LANGUAGE, help=f"Caption language code (default: {DEFAULT_LANGUAGE}).")
    p_vid_cap.add_argument("--name", default="English", help="Caption track display name (default: English).")
    p_vid_cap.add_argument("--draft", action="store_true", help="Upload caption track as a draft.")
    p_vid_cap.add_argument("--dry-run", action="store_true", help="Validate caption file without calling the API.")
    p_vid_cap.set_defaults(func=videos_caption)

    p_vid_del = sp_vid.add_parser("delete", help="Permanently delete a video.")
    p_vid_del.add_argument("video_id", help="YouTube video ID.")
    p_vid_del.add_argument("--yes", action="store_true", help="Skip interactive confirmation prompt.")
    p_vid_del.add_argument("--dry-run", action="store_true", help="Preview deletion without calling the API.")
    p_vid_del.set_defaults(func=videos_delete)

    # --- playlists ---
    p_pl = subparsers.add_parser("playlists", help="Create, manage, and populate YouTube playlists.")
    sp_pl = p_pl.add_subparsers(dest="action", required=True)

    p_pl_list = sp_pl.add_parser("list", help="List channel playlists.")
    p_pl_list.add_argument("--limit", type=int, default=25, help="Maximum playlists to display (default: 25).")
    p_pl_list.set_defaults(func=playlists_list)

    p_pl_create = sp_pl.add_parser("create", help="Create a new playlist.")
    p_pl_create.add_argument("--title", required=True, help="Playlist title.")
    p_pl_create.add_argument("--description", help="Playlist description.")
    p_pl_create.add_argument("--description-file", help="Path to a text file for playlist description.")
    p_pl_create.add_argument("--privacy", choices=VALID_PRIVACY_STATUSES, default="public", help="Privacy status (default: public).")
    p_pl_create.add_argument("--dry-run", action="store_true", help="Preview playlist creation without calling the API.")
    p_pl_create.set_defaults(func=playlists_create)

    p_pl_upd = sp_pl.add_parser("update", help="Update a playlist's title, description, or privacy.")
    p_pl_upd.add_argument("playlist_id", help="YouTube playlist ID.")
    p_pl_upd.add_argument("--title", help="New playlist title.")
    p_pl_upd.add_argument("--description", help="New playlist description.")
    p_pl_upd.add_argument("--description-file", help="Path to a text file for playlist description.")
    p_pl_upd.add_argument("--privacy", choices=VALID_PRIVACY_STATUSES, help="New privacy status.")
    p_pl_upd.add_argument("--dry-run", action="store_true", help="Preview playlist update without calling the API.")
    p_pl_upd.set_defaults(func=playlists_update)

    p_pl_del = sp_pl.add_parser("delete", help="Delete a playlist (keeps videos intact).")
    p_pl_del.add_argument("playlist_id", help="YouTube playlist ID.")
    p_pl_del.add_argument("--yes", action="store_true", help="Skip interactive confirmation prompt.")
    p_pl_del.add_argument("--dry-run", action="store_true", help="Preview playlist deletion without calling the API.")
    p_pl_del.set_defaults(func=playlists_delete)

    p_pl_items = sp_pl.add_parser("items", help="List videos inside a playlist.")
    p_pl_items.add_argument("playlist_id", help="YouTube playlist ID.")
    p_pl_items.add_argument("--limit", type=int, default=50, help="Maximum items to display (default: 50).")
    p_pl_items.set_defaults(func=playlists_items)

    p_pl_add = sp_pl.add_parser("add-video", help="Add a video to a playlist.")
    p_pl_add.add_argument("playlist_id", help="YouTube playlist ID.")
    p_pl_add.add_argument("--video-id", required=True, help="YouTube video ID to add.")
    p_pl_add.add_argument("--position", type=int, help="Optional 0-based position in the playlist.")
    p_pl_add.add_argument("--dry-run", action="store_true", help="Preview action without calling the API.")
    p_pl_add.set_defaults(func=playlists_add_video)

    p_pl_rem = sp_pl.add_parser("remove-video", help="Remove a video from a playlist.")
    p_pl_rem.add_argument("playlist_id", help="YouTube playlist ID.")
    p_pl_rem.add_argument("--video-id", help="YouTube video ID to locate and remove.")
    p_pl_rem.add_argument("--playlist-item-id", help="Exact playlistItem ID (skips lookup).")
    p_pl_rem.add_argument("--dry-run", action="store_true", help="Preview action without calling the API.")
    p_pl_rem.set_defaults(func=playlists_remove_video)

    # --- analytics ---
    p_an = subparsers.add_parser("analytics", help="Fetch Shorts-aware YouTube Analytics reports.")
    sp_an = p_an.add_subparsers(dest="action", required=True)

    def _add_analytics_common(sub: argparse.ArgumentParser) -> None:
        sub.add_argument("--days", type=int, default=28, help="Rolling lookback days when --start-date is omitted (default: 28).")
        sub.add_argument("--start-date", help="Start date (YYYY-MM-DD).")
        sub.add_argument("--end-date", help="End date (YYYY-MM-DD, default: today).")
        sub.add_argument(
            "--content-type",
            choices=("shorts", "all", "video"),
            default="shorts",
            help="Filter by creatorContentType (default: shorts).",
        )

    p_an_sum = sp_an.add_parser("summary", help="Channel totals (or daily breakdown) including Engaged Views.")
    _add_analytics_common(p_an_sum)
    p_an_sum.add_argument("--by-day", action="store_true", help="Show day-by-day rows instead of period totals.")
    p_an_sum.set_defaults(func=analytics_summary)

    p_an_vid = sp_an.add_parser("videos", help="Per-video performance leaderboard.")
    _add_analytics_common(p_an_vid)
    p_an_vid.add_argument("--sort", choices=("engagedViews", "views", "estimatedMinutesWatched", "subscribersGained"), default="engagedViews", help="Sort metric descending (default: engagedViews).")
    p_an_vid.add_argument("--limit", type=int, default=20, help="Maximum videos to show (default: 20).")
    p_an_vid.add_argument("--video-id", action="append", help="Only these video IDs (repeatable or comma-separated).")
    p_an_vid.set_defaults(func=analytics_videos)

    p_an_ret = sp_an.add_parser("retention", help="Audience-retention curve for one video, with its steepest drops.")
    _add_analytics_common(p_an_ret)
    p_an_ret.add_argument("--video-id", required=True, help="The video to read.")
    p_an_ret.add_argument("--duration", type=float, help="Video length in seconds, to express drops in seconds.")
    p_an_ret.set_defaults(func=analytics_retention)

    p_an_geo = sp_an.add_parser("countries", help="Audience breakdown by country with Tier-1 share calculation.")
    _add_analytics_common(p_an_geo)
    p_an_geo.add_argument("--limit", type=int, default=25, help="Maximum countries to show (default: 25).")
    p_an_geo.set_defaults(func=analytics_countries)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    # Titles from search and channel listings can hold emoji; a Windows console (cp1252) would crash on them.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        args.func(args)
        return 0
    except CLIError as exc:
        _eprint(f"Error: {exc}")
        return 1
    except KeyboardInterrupt:
        _eprint("\nCancelled.")
        return 130
    except Exception as exc:
        # Handle Google API HttpError cleanly if googleapiclient is installed
        if exc.__class__.__name__ == "HttpError":
            _eprint(format_http_error(exc))
            return 1
        _eprint(f"Unexpected error: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
