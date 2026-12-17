#!/usr/bin/env python3
"""
Cog & Code (@cogandcode) — ElevenLabs Voiceover CLI.

Zero-dependency Python 3 command-line interface for official ElevenLabs
Text-to-Speech voiceover narration, with one-time generation guards
and 0-credit preflight checks.

Strictly scoped to spoken voiceover narration ONLY (no SFX, Music,
Dubbing, Voice Changer, or Image/Video endpoints).

Dependencies:
    Python 3.9+ standard library only (optional local `ffmpeg` for --normalize).

Environment Variables (.env.local / environment overrides):
    ELEVENLABS_API_KEY       ElevenLabs API key (xi-api-key)
    ELEVENLABS_KEY_PATH      Optional path override to an external key file
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from cogandcode.core.env import env_local_path, load_env, upsert_env_var

# ---------------------------------------------------------------------------
# Constants & Defaults
# ---------------------------------------------------------------------------

API_BASE_URL = "https://api.elevenlabs.io"
DEFAULT_CONFIG_DIR = Path.home() / ".config" / "cog-and-code"
DEFAULT_KEY_PATH = DEFAULT_CONFIG_DIR / "elevenlabs_api_key"

# Verified Dec 2026 defaults
DEFAULT_MODEL_ID = "eleven_v4"
DEFAULT_OUTPUT_FORMAT = "mp3_44100_128"  # Works on Starter ($6/mo) and all higher tiers

# Known model character limits & capabilities (verified Dec 2026)
MODEL_SPECS: Dict[str, Dict[str, Any]] = {
    "eleven_v4": {
        "max_chars": 100_000,
        "supports_ssml_break": False,
        "supports_audio_tags": True,
        "supports_inline_ipa": True,
        "supports_speed_style": False,
    },
    "eleven_v4_turbo": {
        "max_chars": 100_000,
        "supports_ssml_break": False,
        "supports_audio_tags": True,
        "supports_inline_ipa": True,
        "supports_speed_style": False,
    },
    "eleven_v3": {
        "max_chars": 5_000,
        "supports_ssml_break": False,
        "supports_audio_tags": True,
        "supports_inline_ipa": False,
        "supports_speed_style": False,
    },
    "eleven_multilingual_v2": {
        "max_chars": 10_000,
        "supports_ssml_break": True,
        "supports_audio_tags": False,
        "supports_inline_ipa": False,
        "supports_speed_style": True,
    },
    "eleven_flash_v2_5": {
        "max_chars": 40_000,
        "supports_ssml_break": True,
        "supports_audio_tags": False,
        "supports_inline_ipa": False,
        "supports_speed_style": True,
    },
}

VALID_OUTPUT_FORMATS = (
    "mp3_22050_32",
    "mp3_44100_32",
    "mp3_44100_64",
    "mp3_44100_96",
    "mp3_44100_128",
    "mp3_44100_192",  # Creator tier or above
    "pcm_16000",
    "pcm_22050",
    "pcm_24000",
    "pcm_44100",      # Pro tier or above
    "pcm_48000",      # Pro tier or above
    "ulaw_8000",
)

# Pacing estimation constants & YouTube Shorts platform ceiling (no arbitrary minimum duration)
SHORTS_WPM_LOW = 140.0
SHORTS_WPM_HIGH = 165.0
SHORTS_PLATFORM_MAX_SECS = 180.0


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


def _truncate(text: Optional[str], max_len: int = 50) -> str:
    cleaned = (text or "").replace("\n", " ").strip()
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 1] + "…"


def _file_extension_for_format(output_format: str) -> str:
    if output_format.startswith("mp3_"):
        return ".mp3"
    if output_format.startswith("pcm_"):
        return ".pcm"
    if output_format.startswith("ulaw_"):
        return ".ulaw"
    return ".bin"


def _confirm_action(prompt_text: str, force_yes: bool) -> None:
    if force_yes:
        return
    if not sys.stdin.isatty():
        raise CLIError("Credit-consuming or destructive action requires --yes when running non-interactively.")
    answer = input(f"{prompt_text} [y/N]: ").strip().lower()
    if answer not in ("y", "yes"):
        raise CLIError("Aborted by user (0 credits spent).")


# ---------------------------------------------------------------------------
# API Key Management & HTTP Client (Zero External Dependencies)
# ---------------------------------------------------------------------------

def _explicit_key_file(args: argparse.Namespace) -> Optional[Path]:
    raw = getattr(args, "key_file", None) or os.environ.get("ELEVENLABS_KEY_PATH")
    return Path(raw).expanduser() if raw else None


def resolve_key_path(args: argparse.Namespace) -> Path:
    load_env()
    explicit = _explicit_key_file(args)
    return explicit if explicit is not None else DEFAULT_KEY_PATH


def load_api_key(args: argparse.Namespace) -> str:
    load_env()
    explicit_arg = getattr(args, "key_file", None)
    if explicit_arg:
        key_path = Path(explicit_arg).expanduser()
        if key_path.is_file():
            file_key = key_path.read_text(encoding="utf-8").strip()
            if file_key:
                return file_key
        raise CLIError(f"ElevenLabs API key file not found or empty: {key_path}")

    env_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if env_key:
        return env_key

    key_path = resolve_key_path(args)
    if key_path.is_file():
        file_key = key_path.read_text(encoding="utf-8").strip()
        if file_key:
            return file_key
    raise CLIError(
        "ElevenLabs API key not found.\n"
        "Set ELEVENLABS_API_KEY in .env.local, or run:\n"
        "  .venv\\Scripts\\cog-voice.exe auth set-key"
    )


def save_api_key_secure(key_path: Path, api_key: str) -> None:
    cleaned = api_key.strip()
    if not cleaned:
        raise CLIError("API key cannot be empty.")
    key_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(key_path.parent, 0o700)
    except OSError:
        pass
    key_path.write_text(cleaned + "\n", encoding="utf-8")
    try:
        os.chmod(key_path, stat.S_IRUSR | stat.S_IWUSR)  # 0o600
    except OSError:
        pass


def format_api_error(status: int, body_bytes: bytes) -> str:
    detail_msg = ""
    detail_status = ""
    try:
        payload = json.loads(body_bytes.decode("utf-8", errors="replace"))
        detail = payload.get("detail")
        if isinstance(detail, dict):
            detail_status = str(detail.get("status", ""))
            detail_msg = str(detail.get("message", ""))
        elif isinstance(detail, str):
            detail_msg = detail
        elif isinstance(detail, list) and detail:
            detail_msg = str(detail[0])
        else:
            detail_msg = json.dumps(payload)
    except Exception:
        detail_msg = body_bytes.decode("utf-8", errors="replace").strip()[:300]

    header = f"ElevenLabs API error (HTTP {status}{f' / {detail_status}' if detail_status else ''})"
    msg = f"{header}: {detail_msg or 'Request failed.'}"
    if status == 401:
        msg += "\nHint: Verify ELEVENLABS_API_KEY or re-run `.venv\\Scripts\\cog-voice.exe auth set-key`."
    elif status == 403 or "tier" in detail_msg.lower() or "subscription" in detail_msg.lower():
        msg += "\nHint: Check your plan tier (e.g., mp3_44100_192 needs Creator+, pcm_44100 needs Pro+)."
    elif status == 429:
        msg += "\nHint: Rate limit or concurrency limit reached. Wait briefly before retrying."
    return msg


def api_request(
    method: str,
    path: str,
    api_key: str,
    query: Optional[Dict[str, Any]] = None,
    json_body: Optional[Dict[str, Any]] = None,
    accept: str = "application/json",
    timeout: int = 120,
) -> Tuple[bytes, Dict[str, str]]:
    """Perform an authenticated HTTP request to ElevenLabs API."""
    url = f"{API_BASE_URL}{path}"
    if query:
        filtered = {k: v for k, v in query.items() if v is not None}
        if filtered:
            url = f"{url}?{urllib.parse.urlencode(filtered)}"

    headers = {
        "xi-api-key": api_key,
        "Accept": accept,
        "User-Agent": "cog-and-code-elevenlabs-cli/1.0",
    }
    data = None
    if json_body is not None:
        data = json.dumps(json_body).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method=method.upper())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp_bytes = resp.read()
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            return resp_bytes, resp_headers
    except urllib.error.HTTPError as exc:
        err_bytes = exc.read() if exc.fp else b""
        raise CLIError(format_api_error(exc.code, err_bytes)) from exc
    except urllib.error.URLError as exc:
        raise CLIError(f"Network error contacting ElevenLabs API: {exc.reason}") from exc


def api_get_json(path: str, api_key: str, query: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    raw, _ = api_request("GET", path, api_key, query=query, accept="application/json")
    return json.loads(raw.decode("utf-8"))


def api_post_json(
    path: str,
    api_key: str,
    body: Dict[str, Any],
    query: Optional[Dict[str, Any]] = None,
) -> Tuple[Dict[str, Any], Dict[str, str]]:
    raw, headers = api_request("POST", path, api_key, query=query, json_body=body, accept="application/json")
    return json.loads(raw.decode("utf-8")), headers


# ---------------------------------------------------------------------------
# Script Loading, Pre-Flight Linting & Alignment-to-SRT Conversion
# ---------------------------------------------------------------------------

def load_script_text(script_path: Optional[str], inline_text: Optional[str], strip_markdown: bool = False) -> str:
    if script_path and inline_text:
        raise CLIError("Provide either --script or --text, not both.")
    if not script_path and not inline_text:
        raise CLIError("Provide either --script <file> or --text <string>.")
    if script_path:
        path = Path(script_path).expanduser()
        if not path.is_file():
            raise CLIError(f"Script file not found: {path}")
        text = path.read_text(encoding="utf-8")
    else:
        text = inline_text or ""

    if strip_markdown:
        # Remove YAML frontmatter if present
        if text.startswith("---\n"):
            end_idx = text.find("\n---\n", 4)
            if end_idx != -1:
                text = text[end_idx + 5 :]
        # Remove Markdown headings and HTML comments
        lines = []
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            lines.append(line)
        text = "\n".join(lines)
        text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)

    cleaned = text.strip()
    if not cleaned:
        raise CLIError("Script text is empty after trimming.")
    return cleaned


def analyze_script_preflight(
    text: str,
    model_id: str = DEFAULT_MODEL_ID,
    output_format: str = DEFAULT_OUTPUT_FORMAT,
) -> Dict[str, Any]:
    """
    Zero-credit local pre-flight analysis enforcing Cog & Code's audio rules
    and model-specific ElevenLabs best practices.
    """
    spec = MODEL_SPECS.get(model_id, {
        "max_chars": 10_000,
        "supports_ssml_break": False,
        "supports_audio_tags": True,
        "supports_inline_ipa": False,
        "supports_speed_style": True,
    })

    char_count = len(text)
    # Count spoken words excluding [audio tags] and "/IPA/" wrappers
    spoken_only = re.sub(r"\[[^\]]+\]", " ", text)
    words = re.findall(r"\b[\w'-]+\b", spoken_only)
    word_count = len(words)

    est_sec_fast = round((word_count / SHORTS_WPM_HIGH) * 60.0, 1) if word_count else 0.0
    est_sec_slow = round((word_count / SHORTS_WPM_LOW) * 60.0, 1) if word_count else 0.0

    audio_tags = re.findall(r"\[([^\]]+)\]", text)
    ipa_markers = re.findall(r'"/([^/]+)/"', text)
    ssml_breaks = re.findall(r"<break\b[^>]*>", text, flags=re.IGNORECASE)

    errors: List[str] = []
    warnings: List[str] = []

    if char_count > spec["max_chars"]:
        errors.append(
            f"Script is {char_count:,} characters, exceeding {model_id}'s limit of {spec['max_chars']:,}."
        )

    if ssml_breaks and not spec["supports_ssml_break"]:
        errors.append(
            f"Found {len(ssml_breaks)} SSML <break> tag(s), which {model_id} does NOT support. "
            "Use natural punctuation, ellipses (...), or audio tags instead."
        )

    if audio_tags and not spec["supports_audio_tags"]:
        warnings.append(
            f"Found {len(audio_tags)} [audio tag(s)] ({', '.join(audio_tags[:5])}), "
            f"which are designed for eleven_v4 / eleven_v3 and may be spoken literally by {model_id}."
        )

    if est_sec_slow > SHORTS_PLATFORM_MAX_SECS:
        warnings.append(
            f"Estimated duration ({est_sec_fast:.0f}–{est_sec_slow:.0f}s for {word_count} words) "
            f"exceeds YouTube Shorts' 180s platform limit."
        )

    # Check for unexpanded symbols/abbreviations per ElevenLabs Best Practices
    currency_hits = re.findall(r"[$€£₹]\s?\d[\d,\.]*", text)
    if currency_hits:
        warnings.append(
            f"Unexpanded currency detected ({', '.join(currency_hits[:4])}): "
            "consider spelling out amounts for predictable pronunciation."
        )
    abbrev_hits = re.findall(r"\b(?:Dr|Mr|Mrs|Ms|St|Ave|vs|etc)\.", text)
    if abbrev_hits:
        warnings.append(
            f"Abbreviations detected ({', '.join(sorted(set(abbrev_hits)))}): "
            "expand to full spoken words for consistent delivery."
        )
    if output_format == "mp3_44100_192":
        warnings.append("Output format mp3_44100_192 requires ElevenLabs Creator tier ($22/mo) or above.")
    elif output_format.startswith("pcm_"):
        warnings.append(f"Output format {output_format} requires ElevenLabs Pro tier or above.")

    # Credit multiplier note (Flash v2.5 is 0.5x credits/char)
    est_credits = int(char_count * 0.5) if model_id == "eleven_flash_v2_5" else char_count

    return {
        "model_id": model_id,
        "output_format": output_format,
        "character_count": char_count,
        "estimated_credits": est_credits,
        "word_count": word_count,
        "estimated_duration_seconds": {"fast_165wpm": est_sec_fast, "slow_150wpm": est_sec_slow},
        "audio_tags_found": audio_tags,
        "ipa_markers_found": ipa_markers,
        "ssml_breaks_found": ssml_breaks,
        "errors": errors,
        "warnings": warnings,
        "passed": len(errors) == 0,
    }


def alignment_to_words(alignment: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Convert ElevenLabs character-level alignment object:
      {characters: [...], character_start_times_seconds: [...], character_end_times_seconds: [...]}
    into clean word-level timing entries for SRT / timelines.
    """
    if not alignment:
        return []
    chars = alignment.get("characters") or []
    starts = alignment.get("character_start_times_seconds") or []
    ends = alignment.get("character_end_times_seconds") or []
    n = min(len(chars), len(starts), len(ends))
    words: List[Dict[str, Any]] = []

    buf: List[str] = []
    word_start: Optional[float] = None
    word_end: Optional[float] = None

    def _flush():
        nonlocal buf, word_start, word_end
        token = "".join(buf).strip()
        if token and word_start is not None and word_end is not None:
            words.append({
                "word": token,
                "start": round(float(word_start), 3),
                "end": round(float(word_end), 3),
            })
        buf = []
        word_start = None
        word_end = None

    for i in range(n):
        ch = chars[i]
        if ch.isspace():
            _flush()
        else:
            if word_start is None:
                word_start = starts[i]
            word_end = ends[i]
            buf.append(ch)
    _flush()
    return words


def _format_srt_timestamp(seconds: float) -> str:
    ms_total = max(int(round(seconds * 1000)), 0)
    hours, rem = divmod(ms_total, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def words_to_srt(
    words: Sequence[Dict[str, Any]],
    max_words_per_cue: int = 5,
    max_chars_per_cue: int = 30,
) -> str:
    """Group word timestamps into punchy, Shorts-safe SRT subtitle cues."""
    if not words:
        return ""
    cues: List[Tuple[float, float, str]] = []
    group: List[Dict[str, Any]] = []
    char_len = 0

    def _commit():
        nonlocal group, char_len
        if not group:
            return
        text = " ".join(w["word"] for w in group)
        cues.append((group[0]["start"], group[-1]["end"], text))
        group = []
        char_len = 0

    for w in words:
        w_text = w["word"]
        projected = char_len + (1 if group else 0) + len(w_text)
        if group and (len(group) >= max_words_per_cue or projected > max_chars_per_cue):
            _commit()
        group.append(w)
        char_len = char_len + (1 if len(group) > 1 else 0) + len(w_text)
        if w_text.endswith((".", "!", "?", ";", ":")):
            _commit()
    _commit()

    blocks = []
    for idx, (start, end, text) in enumerate(cues, start=1):
        blocks.append(
            f"{idx}\n"
            f"{_format_srt_timestamp(start)} --> {_format_srt_timestamp(max(end, start + 0.1))}\n"
            f"{text}\n"
        )
    return "\n".join(blocks)


def normalize_audio_ffmpeg(input_path: Path, output_path: Path) -> Path:
    """
    Locally normalize generated voiceover to Cog & Code's exact audio spec
    (48 kHz, stereo, -14 LUFS integrated, <= -1.0 dBTP true peak) at $0 credits.
    """
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise CLIError(
            "ffmpeg not found in PATH. Install ffmpeg locally to use --normalize "
            "(raw ElevenLabs audio is already saved)."
        )
    cmd = [
        ffmpeg_bin,
        "-y",
        "-i", str(input_path),
        "-af", "loudnorm=I=-14:TP=-1.0:LRA=11",
        "-ar", "48000",
        "-ac", "2",
        str(output_path),
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        raise CLIError(f"ffmpeg normalization failed: {proc.stderr.strip()[-300:]}")
    return output_path


# ---------------------------------------------------------------------------
# Payload Builder (Pure Function for Testing & Dry-Run)
# ---------------------------------------------------------------------------

def build_tts_request_body(
    text: str,
    model_id: str = DEFAULT_MODEL_ID,
    language_code: Optional[str] = None,
    stability: Optional[float] = None,
    similarity_boost: Optional[float] = None,
    style: Optional[float] = None,
    speed: Optional[float] = None,
    seed: Optional[int] = None,
    apply_text_normalization: str = "auto",
    pronunciation_dicts: Optional[Sequence[str]] = None,
) -> Tuple[Dict[str, Any], List[str]]:
    """Construct validated ElevenLabs TTS JSON body and return (body, warnings)."""
    warnings: List[str] = []
    spec = MODEL_SPECS.get(model_id, {})

    body: Dict[str, Any] = {
        "text": text,
        "model_id": model_id,
        "apply_text_normalization": apply_text_normalization,
    }
    if language_code:
        if model_id == "eleven_multilingual_v2":
            warnings.append("Note: language_code is not supported by eleven_multilingual_v2 and was omitted.")
        else:
            body["language_code"] = language_code

    voice_settings: Dict[str, Any] = {}
    if stability is not None:
        if not (0.0 <= stability <= 1.0):
            raise CLIError("--stability must be between 0.0 and 1.0.")
        voice_settings["stability"] = stability
    if similarity_boost is not None:
        if not (0.0 <= similarity_boost <= 1.0):
            raise CLIError("--similarity must be between 0.0 and 1.0.")
        voice_settings["similarity_boost"] = similarity_boost

    if style is not None:
        if spec and not spec.get("supports_speed_style", True):
            warnings.append(f"Note: --style is not used by {model_id} and was omitted.")
        else:
            if not (0.0 <= style <= 1.0):
                raise CLIError("--style must be between 0.0 and 1.0.")
            voice_settings["style"] = style

    if speed is not None:
        if spec and not spec.get("supports_speed_style", True):
            warnings.append(f"Note: --speed is not used by {model_id} and was omitted.")
        else:
            if not (0.7 <= speed <= 1.2):
                raise CLIError("--speed must be between 0.7 and 1.2.")
            voice_settings["speed"] = speed

    if voice_settings:
        body["voice_settings"] = voice_settings

    if seed is not None:
        if not (0 <= seed <= 4294967295):
            raise CLIError("--seed must be an integer between 0 and 4294967295.")
        body["seed"] = seed

    if pronunciation_dicts:
        if len(pronunciation_dicts) > 3:
            raise CLIError("ElevenLabs allows at most 3 pronunciation dictionaries per request.")
        locators = []
        for entry in pronunciation_dicts:
            if ":" not in entry:
                raise CLIError(
                    f"Invalid --pronunciation-dict '{entry}'. Expected format: <dictionary_id>:<version_id>"
                )
            d_id, v_id = entry.split(":", 1)
            if not d_id.strip() or not v_id.strip():
                raise CLIError(f"Invalid --pronunciation-dict '{entry}'. Both ID and version_id are required.")
            locators.append({"pronunciation_dictionary_id": d_id.strip(), "version_id": v_id.strip()})
        body["pronunciation_dictionary_locators"] = locators

    return body, warnings


# ---------------------------------------------------------------------------
# Command Handlers: AUTH
# ---------------------------------------------------------------------------

def auth_set_key(args: argparse.Namespace) -> None:
    load_env()
    explicit = _explicit_key_file(args)
    if args.from_stdin:
        key_val = sys.stdin.read().strip()
    else:
        if not sys.stdin.isatty():
            raise CLIError("Pass --from-stdin when setting an API key non-interactively.")
        import getpass
        key_val = getpass.getpass("Enter ElevenLabs API key (input hidden): ").strip()
    if not key_val:
        raise CLIError("API key cannot be empty.")

    if explicit is not None:
        save_api_key_secure(explicit, key_val)
        dest = str(explicit)
    else:
        env_path = upsert_env_var("ELEVENLABS_API_KEY", key_val)
        dest = f"{env_path} (ELEVENLABS_API_KEY)"
    _emit(
        {"saved": True, "key_path": dest},
        args.json,
        lambda d: print(f"Saved ElevenLabs API key securely to {d['key_path']} (permissions 600)."),
    )


def auth_status(args: argparse.Namespace) -> None:
    load_env()
    explicit = _explicit_key_file(args)
    env_file = env_local_path()
    env_set = bool(os.environ.get("ELEVENLABS_API_KEY", "").strip())
    fallback_path = explicit or DEFAULT_KEY_PATH
    file_exists = fallback_path.is_file()
    if explicit is not None:
        source = str(explicit) if file_exists else None
    elif env_set:
        source = f"{env_file} (ELEVENLABS_API_KEY)" if env_file.is_file() else "ELEVENLABS_API_KEY env"
    else:
        source = str(fallback_path) if file_exists else None

    result: Dict[str, Any] = {
        "configured": bool(source),
        "source": source,
        "key_path": str(explicit or env_file),
        "verified": None,
        "tier": None,
        "credits_remaining": None,
    }
    if args.verify and source:
        api_key = load_api_key(args)
        sub = api_get_json("/v1/user/subscription", api_key)
        used = int(sub.get("character_count", 0))
        limit = int(sub.get("character_limit", 0))
        result["verified"] = True
        result["tier"] = sub.get("tier")
        result["credits_remaining"] = max(limit - used, 0)

    def _fmt(d):
        print(f"API Key Configured : {'Yes' if d['configured'] else 'No'}")
        print(f"Key Source         : {d['source'] or 'Not set'}")
        if d["verified"] is True:
            print(f"Verified Plan      : {d['tier']} ({d['credits_remaining']:,} credits remaining)")

    _emit(result, args.json, _fmt)


def auth_clear(args: argparse.Namespace) -> None:
    load_env()
    explicit = _explicit_key_file(args)
    if explicit is not None:
        existed = explicit.is_file()
        if existed:
            explicit.unlink(missing_ok=True)
        target = str(explicit)
    else:
        env_file = env_local_path()
        existed = bool(os.environ.get("ELEVENLABS_API_KEY", "").strip())
        if existed or env_file.is_file():
            upsert_env_var("ELEVENLABS_API_KEY", None)
        target = f"{env_file} (ELEVENLABS_API_KEY)"
    _emit(
        {"removed": existed, "key_path": target},
        args.json,
        lambda d: print(f"Removed ElevenLabs API key from {d['key_path']}." if d["removed"] else f"No ElevenLabs API key found at {d['key_path']}."),
    )


# ---------------------------------------------------------------------------
# Command Handlers: ACCOUNT, MODELS, VOICES (0-Credit Discovery)
# ---------------------------------------------------------------------------

def account_status(args: argparse.Namespace) -> None:
    api_key = load_api_key(args)
    sub = api_get_json("/v1/user/subscription", api_key)
    used = int(sub.get("character_count", 0))
    limit = int(sub.get("character_limit", 0))
    remaining = max(limit - used, 0)
    reset_unix = sub.get("next_character_count_reset_unix")
    reset_iso = (
        dt.datetime.fromtimestamp(reset_unix, tz=dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        if reset_unix
        else "Unknown"
    )
    overage = sub.get("current_overage") or {}
    result = {
        "tier": sub.get("tier"),
        "status": sub.get("status"),
        "character_count": used,
        "character_limit": limit,
        "credits_remaining": remaining,
        "next_reset_utc": reset_iso,
        "voice_slots_used": sub.get("voice_slots_used"),
        "voice_limit": sub.get("voice_limit"),
        "current_overage": overage,
    }

    def _fmt(d):
        pct = (d["character_count"] / d["character_limit"] * 100.0) if d["character_limit"] else 0.0
        print(f"Plan Tier          : {d['tier']} ({d.get('status') or 'active'})")
        print(f"Credits Used       : {d['character_count']:,} / {d['character_limit']:,} ({pct:.1f}%)")
        print(f"Credits Remaining  : {d['credits_remaining']:,}")
        print(f"Next Reset         : {d['next_reset_utc']}")
        print(f"Voice Slots        : {d['voice_slots_used']} / {d['voice_limit']}")
        if overage.get("amount") not in (None, "0", 0):
            print(f"Current Overage    : {overage.get('amount')} {overage.get('currency', '')}")

    _emit(result, args.json, _fmt)


def models_list(args: argparse.Namespace) -> None:
    api_key = load_api_key(args)
    models_raw = api_get_json("/v1/models", api_key)
    models = []
    for m in models_raw:
        if not args.all and not m.get("can_do_text_to_speech"):
            continue
        models.append({
            "model_id": m.get("model_id"),
            "name": m.get("name"),
            "max_chars": m.get("maximum_text_length_per_request") or m.get("max_characters_request_subscribed_user"),
            "languages": len(m.get("languages") or []),
            "tts": bool(m.get("can_do_text_to_speech")),
            "description": m.get("description", ""),
        })

    def _fmt(rows):
        if not rows:
            print("No models returned.")
            return
        print(_format_table(
            ["MODEL ID", "NAME", "MAX CHARS", "LANGS"],
            [[r["model_id"], _truncate(r["name"] or "", 28), f"{r['max_chars']:,}" if r["max_chars"] else "-", r["languages"]] for r in rows],
        ))

    _emit(models, args.json, _fmt)


def voices_list(args: argparse.Namespace) -> None:
    api_key = load_api_key(args)
    resp = api_get_json("/v1/voices", api_key)
    q = args.query.lower() if args.query else None
    cat = args.category.lower() if args.category else None
    acc = args.accent.lower() if args.accent else None

    voices = []
    for v in resp.get("voices", []):
        labels = v.get("labels") or {}
        name = v.get("name", "")
        category = v.get("category", "")
        accent = str(labels.get("accent", ""))
        gender = str(labels.get("gender", ""))
        desc = str(labels.get("description", "") or v.get("description", "") or "")
        if cat and category.lower() != cat:
            continue
        if acc and acc not in accent.lower():
            continue
        if q and q not in name.lower() and q not in desc.lower() and q not in accent.lower():
            continue
        voices.append({
            "voice_id": v.get("voice_id"),
            "name": name,
            "category": category,
            "accent": accent,
            "gender": gender,
            "description": desc,
        })
        if len(voices) >= args.limit:
            break

    def _fmt(rows):
        if not rows:
            print("No matching voices found.")
            return
        print(_format_table(
            ["VOICE ID", "NAME", "CATEGORY", "ACCENT", "GENDER"],
            [[r["voice_id"], _truncate(r["name"], 24), r["category"], r["accent"] or "-", r["gender"] or "-"] for r in rows],
        ))

    _emit(voices, args.json, _fmt)


# ---------------------------------------------------------------------------
# Command Handlers: PREFLIGHT & GENERATE
# ---------------------------------------------------------------------------

_BEAT_RE = re.compile(r"^##\s+(B\d{2,3})\s*[·\-|]\s*([a-z ]+?)\s*[·\-|]\s*([\d.]+)\s*s\s*$", re.I)
_SPEAKER_RE = re.compile(r"^(NARRATOR|NONE|CHARACTER:[A-Za-z][\w .'-]*?)\s*:\s*(.*)$")
_DIRECTION_RE = re.compile(r"^(ON-SCREEN|VISUAL|SFX|CAMERA|NOTE|CLAIMS)\s*:\s*(.*)$", re.I)
_PAUSE_RE = re.compile(r"\[pause\s+([\d.]+)\]", re.I)
_TAG_RE = re.compile(r"\[[a-z][a-z \-]*\]", re.I)


@dataclass
class _ScriptLine:
    speaker: str
    raw: str
    speech: str
    pauses: List[float] = field(default_factory=list)


@dataclass
class _ScriptBeat:
    id: str
    arc: str
    duration_s: float
    lines: List[_ScriptLine] = field(default_factory=list)

    @property
    def words(self) -> int:
        return sum(len(_TAG_RE.sub("", ln.speech).split()) for ln in self.lines)


def _parse_cog_script(text: str) -> Dict[str, Any]:
    beats: List[_ScriptBeat] = []
    errors: List[str] = []
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("# "):
            continue
        if not beats and "·" in line and ":" in line and not line.startswith("##"):
            continue
        m = _BEAT_RE.match(line)
        if m:
            beats.append(_ScriptBeat(m.group(1).upper(), m.group(2).strip().lower(), float(m.group(3))))
            continue
        if line.startswith("##"):
            errors.append(f"line {n}: beat heading not in '## B01 · hook · 2.0 s' form: {line}")
            continue
        if not beats:
            continue
        m = _SPEAKER_RE.match(line)
        if m:
            spk, body = m.group(1), m.group(2).strip()
            if "<break" in body:
                errors.append(f"{beats[-1].id}: SSML <break> is not allowed; use [pause N]")
            pauses = [float(p) for p in _PAUSE_RE.findall(body)]
            speech = re.sub(r"\s{2,}", " ", _PAUSE_RE.sub(" ", body)).strip()
            beats[-1].lines.append(_ScriptLine(spk, body, "" if spk == "NONE" else speech, pauses))
            continue
        if _DIRECTION_RE.match(line):
            continue
        errors.append(f"line {n}: not a speaker, direction or beat line: {line[:60]}")
    if not beats:
        errors.append("no beats found")
    words = sum(b.words for b in beats)
    planned = sum(b.duration_s for b in beats)
    pause_total = sum(p for b in beats for ln in b.lines for p in ln.pauses)
    speech_s = words / 155.0 * 60.0 + pause_total
    return {
        "beats": beats,
        "errors": errors,
        "words": words,
        "planned_s": round(planned, 2),
        "speech_s": round(speech_s, 2),
        "speakers": sorted({ln.speaker for b in beats for ln in b.lines if ln.speaker != "NONE"}),
    }


def _cog_script_speech_text(parsed: Dict[str, Any]) -> str:
    return "\n".join(ln.speech for b in parsed["beats"] for ln in b.lines if ln.speech)


def load_cog_script(script_path: str) -> Dict[str, Any]:
    """Parse a beat script.md (beats with NARRATOR:/CHARACTER:<Name>: lines)."""
    parsed = _parse_cog_script(Path(script_path).expanduser().read_text(encoding="utf-8"))
    if parsed["errors"]:
        raise CLIError("script.md format errors:\n  - " + "\n  - ".join(parsed["errors"]))
    return parsed


def preflight(args: argparse.Namespace) -> None:
    parsed = None
    if getattr(args, "cog_script", False):
        if not args.script:
            raise CLIError("--cog-script needs --script <script.md>.")
        parsed = load_cog_script(args.script)
        text = _cog_script_speech_text(parsed)
    else:
        text = load_script_text(args.script, args.text, strip_markdown=args.strip_markdown)
    report = analyze_script_preflight(text, model_id=args.model, output_format=args.output_format)
    if parsed is not None:
        report["cog_script"] = {"beats": len(parsed["beats"]), "speakers": parsed["speakers"],
                                "planned_s": parsed["planned_s"], "speech_estimate_s": parsed["speech_s"]}
        if parsed["planned_s"] and abs(parsed["speech_s"] - parsed["planned_s"]) > 0.15 * parsed["planned_s"]:
            report["warnings"].append(f"speech estimate {parsed['speech_s']}s is more than 15% off the planned "
                                      f"{parsed['planned_s']}s; adjust words or beat durations")

    if args.check_quota:
        api_key = load_api_key(args)
        sub = api_get_json("/v1/user/subscription", api_key)
        remaining = max(int(sub.get("character_limit", 0)) - int(sub.get("character_count", 0)), 0)
        report["quota_check"] = {
            "tier": sub.get("tier"),
            "credits_remaining": remaining,
            "sufficient": remaining >= report["estimated_credits"],
        }
        if not report["quota_check"]["sufficient"]:
            report["errors"].append(
                f"Insufficient credits: need ~{report['estimated_credits']:,}, have {remaining:,} remaining."
            )
            report["passed"] = False

    def _fmt(r):
        dur = r["estimated_duration_seconds"]
        print(f"Pre-Flight Check ({'PASS' if r['passed'] else 'FAIL'}) — 0 credits used")
        print(f"  Model / Format     : {r['model_id']} / {r['output_format']}")
        print(f"  Characters / Words : {r['character_count']:,} chars (~{r['estimated_credits']:,} credits) | {r['word_count']} words")
        print(f"  Estimated Runtime  : {dur['fast_165wpm']:.1f}s – {dur['slow_150wpm']:.1f}s (at 165–150 WPM)")
        if r["audio_tags_found"]:
            print(f"  Audio Tags         : {', '.join(f'[{t}]' for t in r['audio_tags_found'])}")
        if r["ipa_markers_found"]:
            print(f"  Inline IPA         : {', '.join(r['ipa_markers_found'])}")
        if r.get("quota_check"):
            qc = r["quota_check"]
            print(f"  Account Quota      : {qc['credits_remaining']:,} remaining ({qc['tier']}) — {'OK' if qc['sufficient'] else 'INSUFFICIENT'}")
        for w in r["warnings"]:
            print(f"  WARNING: {w}")
        for e in r["errors"]:
            print(f"  ERROR: {e}")

    _emit(report, args.json, _fmt)
    if not report["passed"]:
        sys.exit(1)


def generate(args: argparse.Namespace) -> None:
    text = load_script_text(args.script, args.text, strip_markdown=args.strip_markdown)
    preflight = analyze_script_preflight(text, model_id=args.model, output_format=args.output_format)

    if not preflight["passed"]:
        for err in preflight["errors"]:
            _eprint(f"Pre-flight error: {err}")
        raise CLIError("Pre-flight validation failed. Fix the script before spending credits.")

    for warn in preflight["warnings"]:
        _eprint(f"Pre-flight warning: {warn}")

    out_dir = Path(args.out_dir).expanduser()
    metadata_path = out_dir / "metadata.json"
    existing_meta: Optional[Dict[str, Any]] = None
    if metadata_path.is_file():
        try:
            existing_meta = json.loads(metadata_path.read_text(encoding="utf-8"))
        except Exception:
            existing_meta = {"raw_lock_exists": True}

    # Strict One-Time Generation Guard
    if existing_meta is not None:
        if not args.allow_regenerate:
            raise CLIError(
                f"One-time generation guard triggered: {metadata_path} already exists "
                f"(generated at {existing_meta.get('generated_at_utc', 'unknown')}, "
                f"request_id={existing_meta.get('request_id', 'unknown')}).\n"
                "Voiceover is guarded for one-time generation per episode.\n"
                "If a genuine defect requires a single corrective regeneration, re-run with:\n"
                "  --allow-regenerate --reason \"<root cause of defect>\""
            )
        if not args.reason or len(args.reason.strip()) < 5:
            raise CLIError("--allow-regenerate requires a clear --reason (at least 5 characters) for the audit trail.")

    body, body_warnings = build_tts_request_body(
        text=text,
        model_id=args.model,
        language_code=args.language,
        stability=args.stability,
        similarity_boost=args.similarity,
        style=args.style,
        speed=args.speed,
        seed=args.seed,
        apply_text_normalization=args.text_normalization,
        pronunciation_dicts=args.pronunciation_dict,
    )
    for w in body_warnings:
        _eprint(w)

    ext = _file_extension_for_format(args.output_format)
    audio_path = out_dir / f"{args.basename}{ext}"
    timings_path = out_dir / f"{args.basename}_timings.json"
    srt_path = out_dir / f"{args.basename}.srt"
    norm_path = out_dir / f"{args.basename}_master_48k_lufs14.wav"
    endpoint = (
        f"/v1/text-to-speech/{args.voice_id}/with-timestamps"
        if args.with_timestamps
        else f"/v1/text-to-speech/{args.voice_id}"
    )

    if args.dry_run:
        preview = {
            "dry_run": True,
            "endpoint": endpoint,
            "query": {"output_format": args.output_format},
            "preflight": preflight,
            "body": body,
            "planned_outputs": {
                "audio": str(audio_path),
                "metadata": str(metadata_path),
                "timings_json": str(timings_path) if args.with_timestamps else None,
                "captions_srt": str(srt_path) if args.with_timestamps else None,
                "normalized_master": str(norm_path) if args.normalize else None,
            },
        }
        _emit(
            preview,
            args.json,
            lambda d: print(
                f"[DRY RUN] 0 credits spent.\n"
                f"  Endpoint   : POST {d['endpoint']}?output_format={args.output_format}\n"
                f"  Voice ID   : {args.voice_id}\n"
                f"  Model      : {args.model}\n"
                f"  Characters : {preflight['character_count']:,} (~{preflight['estimated_credits']:,} credits)\n"
                f"  Audio Out  : {audio_path}"
            ),
        )
        return

    api_key = load_api_key(args)

    # Optional pre-call quota check (0 credits)
    if not args.skip_quota_check:
        sub = api_get_json("/v1/user/subscription", api_key)
        remaining = max(int(sub.get("character_limit", 0)) - int(sub.get("character_count", 0)), 0)
        if remaining < preflight["estimated_credits"]:
            raise CLIError(
                f"Insufficient ElevenLabs credits: script needs ~{preflight['estimated_credits']:,}, "
                f"account has {remaining:,} remaining (0 credits spent)."
            )

    _confirm_action(
        f"Generate voiceover using {args.model} ({preflight['character_count']:,} chars / ~{preflight['estimated_credits']:,} credits) into {out_dir}?",
        args.yes,
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    request_id = None
    words: List[Dict[str, Any]] = []

    if args.with_timestamps:
        resp_json, resp_headers = api_post_json(
            endpoint,
            api_key,
            body=body,
            query={"output_format": args.output_format},
        )
        request_id = resp_headers.get("request-id")
        audio_b64 = resp_json.get("audio_base64")
        if not audio_b64:
            raise CLIError("ElevenLabs API response did not include audio_base64.")
        audio_bytes = base64.b64decode(audio_b64)
        audio_path.write_bytes(audio_bytes)

        alignment = resp_json.get("normalized_alignment") or resp_json.get("alignment")
        words = alignment_to_words(alignment)
        timings_payload = {
            "model_id": args.model,
            "voice_id": args.voice_id,
            "request_id": request_id,
            "words": words,
            "raw_alignment": alignment,
        }
        timings_path.write_text(json.dumps(timings_payload, indent=2, ensure_ascii=False), encoding="utf-8")
        srt_text = words_to_srt(words)
        srt_path.write_text(srt_text, encoding="utf-8")
    else:
        audio_bytes, resp_headers = api_request(
            "POST",
            endpoint,
            api_key,
            query={"output_format": args.output_format},
            json_body=body,
            accept="audio/mpeg" if ext == ".mp3" else "application/octet-stream",
        )
        request_id = resp_headers.get("request-id")
        audio_path.write_bytes(audio_bytes)

    normalized_out: Optional[str] = None
    if args.normalize:
        normalize_audio_ffmpeg(audio_path, norm_path)
        normalized_out = str(norm_path)

    regen_history = list((existing_meta or {}).get("regeneration_history", []))
    if existing_meta is not None:
        regen_history.append({
            "previous_request_id": existing_meta.get("request_id"),
            "previous_generated_at_utc": existing_meta.get("generated_at_utc"),
            "reason": args.reason.strip(),
            "regenerated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        })

    metadata = {
        "schema_version": 1,
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "request_id": request_id,
        "model_id": args.model,
        "voice_id": args.voice_id,
        "output_format": args.output_format,
        "character_count": preflight["character_count"],
        "estimated_credits": preflight["estimated_credits"],
        "word_count": preflight["word_count"],
        "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "voice_settings": body.get("voice_settings", {}),
        "files": {
            "audio": audio_path.name,
            "timings_json": timings_path.name if args.with_timestamps else None,
            "captions_srt": srt_path.name if args.with_timestamps else None,
            "normalized_master": norm_path.name if normalized_out else None,
        },
        "regeneration_history": regen_history,
    }
    metadata_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")

    result = {
        "generated": True,
        "request_id": request_id,
        "audio_path": str(audio_path),
        "audio_bytes": len(audio_bytes),
        "timings_path": str(timings_path) if args.with_timestamps else None,
        "srt_path": str(srt_path) if args.with_timestamps else None,
        "word_timestamps_count": len(words),
        "normalized_path": normalized_out,
        "metadata_path": str(metadata_path),
    }

    def _fmt(d):
        print("Voiceover generated and archived.")
        print(f"  Request ID : {d['request_id'] or 'n/a'}")
        print(f"  Audio      : {d['audio_path']} ({d['audio_bytes']:,} bytes)")
        if d["timings_path"]:
            print(f"  Timings    : {d['timings_path']} ({d['word_timestamps_count']} words)")
        if d["srt_path"]:
            print(f"  Subtitles  : {d['srt_path']}")
        if d["normalized_path"]:
            print(f"  Master WAV : {d['normalized_path']} (48 kHz, -14 LUFS)")
        print(f"  Audit Lock : {d['metadata_path']}")

    _emit(result, args.json, _fmt)


# ---------------------------------------------------------------------------
# Command Handlers: CAST (multi-speaker script.md -> voice.wav + timeline)
# ---------------------------------------------------------------------------

CAST_SR = 48_000
CAST_LEAD_S = 0.15        # silence before the first line
CAST_GAP_LINE_S = 0.25    # between lines inside a beat
CAST_GAP_BEAT_S = 0.35    # between beats
PAUSE_SPLIT_RE = re.compile(r"\[pause\s+([\d.]+)\]", re.I)


def cast_segments(parsed: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Every TTS request cast will make: spoken lines split at [pause N] (same credits, exact pauses)."""
    segs: List[Dict[str, Any]] = []
    n = 0
    wordless: List[Tuple[str, float]] = []      # wordless beats waiting in front of the next spoken segment
    for b in parsed["beats"]:
        if not any(ln.speaker != "NONE" and ln.speech for ln in b.lines):
            wordless.append((b.id, b.duration_s))
            continue
        for li, ln in enumerate(b.lines):
            if ln.speaker == "NONE" or not ln.speech:
                continue
            parts = PAUSE_SPLIT_RE.split(ln.raw)
            texts, pauses = parts[0::2], [float(p) for p in parts[1::2]]
            for k, t in enumerate(texts):
                t = re.sub(r"\s{2,}", " ", t).strip()
                if not t:
                    continue
                n += 1
                segs.append({"id": f"S{n:03d}", "beat": b.id, "line": li, "speaker": ln.speaker, "text": t,
                             "pause_after": pauses[k] if k < len(pauses) else 0.0, "wordless_before": wordless})
                wordless = []
    if segs and wordless:
        segs[-1]["wordless_after"] = wordless
    return segs


def load_cast_file(path: str) -> Dict[str, Dict[str, Any]]:
    raw = json.loads(Path(path).expanduser().read_text(encoding="utf-8"))
    cast: Dict[str, Dict[str, Any]] = {}
    for spk, v in raw.items():
        if spk.startswith("_"):
            continue
        cast[spk] = {"voice_id": v} if isinstance(v, str) else dict(v)
        if not cast[spk].get("voice_id"):
            raise CLIError(f"cast.json: '{spk}' has no voice_id")
    return cast


def _ffmpeg_decode_s24(path: Path) -> bytes:
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise CLIError("ffmpeg not found in PATH; it is needed to assemble voice.wav.")
    p = subprocess.run([ffmpeg_bin, "-hide_banner", "-loglevel", "error", "-i", str(path), "-f", "s24le",
                        "-ac", "1", "-ar", str(CAST_SR), "-"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode:
        raise CLIError(f"ffmpeg could not decode {path}: {p.stderr.decode(errors='replace')[-300:]}")
    return p.stdout


def assemble_voice(segs: List[Dict[str, Any]], seg_dir: Path, out_wav: Path) -> Dict[str, Any]:
    """Place segments back to back with script pauses and beat gaps; return the voice timeline."""
    import wave
    pcm = bytearray(b"\x00\x00\x00" * int(CAST_LEAD_S * CAST_SR))
    timeline: List[Dict[str, Any]] = []
    prev_beat = None
    beat_starts: Dict[str, float] = {}

    def now() -> float:
        return len(pcm) / 3 / CAST_SR

    for s in segs:
        if prev_beat is not None and timeline:
            gap = timeline[-1]["pause_after"] or (CAST_GAP_BEAT_S if s["beat"] != prev_beat else CAST_GAP_LINE_S)
            pcm += b"\x00\x00\x00" * int(gap * CAST_SR)
        for wb, wdur in s.get("wordless_before", []):    # a wordless beat keeps its planned length as silence
            beat_starts[wb] = 0.0 if not beat_starts else round(now(), 3)
            pcm += b"\x00\x00\x00" * int(wdur * CAST_SR)
        start = now()
        if s["beat"] not in beat_starts:
            beat_starts[s["beat"]] = 0.0 if not beat_starts else round(start, 3)
        pcm += _ffmpeg_decode_s24(seg_dir / s["file"])
        end = len(pcm) / 3 / CAST_SR
        words = [{"word": w["word"], "start": round(start + w["start"], 3), "end": round(start + w["end"], 3)}
                 for w in s.get("words", [])]
        timeline.append({**{k: s[k] for k in ("id", "beat", "speaker", "text", "pause_after")},
                         "start": round(start, 3), "end": round(end, 3), "words": words})
        prev_beat = s["beat"]
    for wb, wdur in (segs[-1].get("wordless_after", []) if segs else []):
        pcm += b"\x00\x00\x00" * int(CAST_GAP_BEAT_S * CAST_SR)
        beat_starts[wb] = round(now(), 3)
        pcm += b"\x00\x00\x00" * int(wdur * CAST_SR)
    pcm += b"\x00\x00\x00" * int(0.3 * CAST_SR)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(3)
        w.setframerate(CAST_SR)
        w.writeframes(bytes(pcm))
    return {"segments": timeline, "beat_starts": beat_starts, "duration_s": round(now(), 3)}


def beat_windows(parsed: Dict[str, Any], timeline: Dict[str, Any]) -> Dict[str, Dict[str, float]]:
    """Beat start/end on the real voice clock: a spoken beat starts at its first segment (the first beat
    at 0), a wordless beat where its silence starts; each beat ends where the next one starts."""
    ids = [b.id for b in parsed["beats"]]
    starts = timeline["beat_starts"]
    out: Dict[str, Dict[str, float]] = {}
    for i, bid in enumerate(ids):
        end = starts[ids[i + 1]] if i + 1 < len(ids) else timeline["duration_s"]
        out[bid] = {"start": starts[bid], "end": round(end, 3), "duration_s": round(end - starts[bid], 3)}
    return out


def cast(args: argparse.Namespace) -> None:
    parsed = load_cog_script(args.script)
    segs = cast_segments(parsed)
    if not segs:
        raise CLIError("script.md has no spoken lines (a wordless piece needs no cast).")
    cast_map = load_cast_file(args.cast) if args.cast else {}
    speakers = sorted({s["speaker"] for s in segs})
    missing = [s for s in speakers if s not in cast_map]
    out_dir = Path(args.out_dir).expanduser()
    seg_dir = out_dir / "segments"
    meta_path = out_dir / "metadata.json"
    existing = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else None
    only = {x.strip().upper() for x in args.only_lines.split(",")} if args.only_lines else None
    if only:
        unknown = only - {s["id"] for s in segs}
        if unknown:
            raise CLIError(f"--only-lines: unknown segment id(s) {', '.join(sorted(unknown))}")
    todo = [s for s in segs if not only or s["id"] in only]
    chars = sum(len(s["text"]) for s in todo)
    full_text = "\n".join(s["text"] for s in segs)
    plan = {
        "dry_run": bool(args.dry_run), "model": args.model, "speakers": speakers, "missing_voices": missing,
        "segments": [{k: s[k] for k in ("id", "beat", "speaker", "text", "pause_after")} for s in todo],
        "segments_total": len(segs), "characters": chars, "estimated_credits": chars,
        "planned_s": parsed["planned_s"], "speech_estimate_s": parsed["speech_s"],
        "outputs": {k: str(out_dir / v) for k, v in (("voice", "voice.wav"), ("timeline", "voice_timeline.json"),
                                                      ("captions", "captions.srt"), ("lock", "metadata.json"))},
        "lock_exists": existing is not None,
    }
    if args.dry_run:
        def _fmt(d):
            print(f"[DRY RUN] 0 credits spent. {len(d['segments'])} of {d['segments_total']} segments, "
                  f"{d['characters']:,} chars (~{d['estimated_credits']:,} credits) with {d['model']}")
            print(f"  speakers: {', '.join(d['speakers'])}" + (f"  MISSING voices: {', '.join(d['missing_voices'])}"
                                                               if d['missing_voices'] else ""))
            for s in d["segments"]:
                pa = f"  [pause {s['pause_after']}]" if s["pause_after"] else ""
                print(f"  {s['id']} {s['beat']} {s['speaker']:<18} {_truncate(s['text'], 60)}{pa}")
            if d["lock_exists"]:
                print("  NOTE: metadata.json exists; a real run needs --allow-regenerate --reason")
        _emit(plan, args.json, _fmt)
        return
    if missing:
        raise CLIError(f"cast.json has no voice for: {', '.join(missing)}")
    if existing is not None:
        if not args.allow_regenerate:
            raise CLIError(f"One-time generation guard: {meta_path} exists (generated "
                           f"{existing.get('generated_at_utc')}). Voice is generated once per episode; for a genuine "
                           "defect re-run with --allow-regenerate --reason \"...\" (and --only-lines S003,... to "
                           "redo only the faulty segments).")
        if not args.reason or len(args.reason.strip()) < 5:
            raise CLIError("--allow-regenerate requires a clear --reason (at least 5 characters).")
    elif only:
        raise CLIError("--only-lines needs an existing cast (metadata.json); run the full cast first.")
    old = {s["id"]: s for s in (existing or {}).get("segments", [])}
    if only:
        for s in segs:
            if s["id"] not in only:
                o = old.get(s["id"])
                if not o or o.get("text") != s["text"] or not (seg_dir / o["file"]).is_file():
                    raise CLIError(f"{s['id']} changed or its audio is missing; include it in --only-lines")
    api_key = load_api_key(args)
    if not args.skip_quota_check:
        sub = api_get_json("/v1/user/subscription", api_key)
        remaining = max(int(sub.get("character_limit", 0)) - int(sub.get("character_count", 0)), 0)
        if remaining < chars:
            raise CLIError(f"Insufficient credits: need ~{chars:,}, have {remaining:,} (0 spent).")
    _confirm_action(f"Cast {len(todo)} segment(s), {chars:,} chars (~{chars:,} credits) with {args.model} "
                    f"into {out_dir}?", args.yes)
    seg_dir.mkdir(parents=True, exist_ok=True)
    ext = _file_extension_for_format(args.output_format)
    for i, s in enumerate(segs):
        if only and s["id"] not in only:
            s.update({k: old[s["id"]][k] for k in ("file", "words", "request_id")})
            continue
        v = cast_map[s["speaker"]]
        st = v.get("settings", {})
        body, warns = build_tts_request_body(
            text=s["text"], model_id=v.get("model", args.model), language_code=args.language,
            stability=st.get("stability"), similarity_boost=st.get("similarity_boost"), style=st.get("style"),
            speed=st.get("speed"), seed=(args.seed + i) if args.seed is not None else None,
            pronunciation_dicts=args.pronunciation_dict or v.get("pronunciation_dicts"))
        for w in warns:
            _eprint(w)
        if i > 0:
            body["previous_text"] = segs[i - 1]["text"]
        if i + 1 < len(segs):
            body["next_text"] = segs[i + 1]["text"]
        resp, headers = api_post_json(f"/v1/text-to-speech/{v['voice_id']}/with-timestamps", api_key, body=body,
                                      query={"output_format": args.output_format})
        audio = resp.get("audio_base64")
        if not audio:
            raise CLIError(f"{s['id']}: response had no audio_base64")
        s["file"] = f"{s['id']}_{s['beat']}{ext}"
        (seg_dir / s["file"]).write_bytes(base64.b64decode(audio))
        s["words"] = alignment_to_words(resp.get("alignment") or resp.get("normalized_alignment"))
        s["request_id"] = headers.get("request-id")
        _eprint(f"  {s['id']} {s['speaker']}: {len(s['words'])} words")
    timeline = assemble_voice(segs, seg_dir, out_dir / "voice.wav")
    timeline["beats"] = beat_windows(parsed, timeline)
    timeline["speakers"] = {spk: cast_map[spk]["voice_id"] for spk in speakers}
    (out_dir / "voice_timeline.json").write_text(json.dumps(timeline, indent=1, ensure_ascii=False),
                                                 encoding="utf-8", newline="\n")
    all_words = [w for s in timeline["segments"] for w in s["words"]]
    (out_dir / "captions.srt").write_text(words_to_srt(all_words), encoding="utf-8", newline="\n")
    history = list((existing or {}).get("regeneration_history", []))
    if existing is not None:
        history.append({"segments": sorted(only) if only else "all", "reason": args.reason.strip(),
                        "previous_generated_at_utc": existing.get("generated_at_utc"),
                        "regenerated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
    meta = {
        "schema_version": 2, "kind": "cast",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "model_id": args.model, "output_format": args.output_format, "cast": cast_map,
        "text_sha256": hashlib.sha256(full_text.encode("utf-8")).hexdigest(),
        "character_count": sum(len(s["text"]) for s in segs), "credits_this_run": chars,
        "segments": [{k: s[k] for k in ("id", "beat", "speaker", "text", "file", "request_id", "words")} for s in segs],
        "duration_s": timeline["duration_s"], "regeneration_history": history,
    }
    meta_path.write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    drift = abs(timeline["duration_s"] - parsed["planned_s"]) / max(parsed["planned_s"], 1)
    result = {"generated": True, "segments": len(todo), "credits": chars, "duration_s": timeline["duration_s"],
              "planned_s": parsed["planned_s"], "drift_pct": round(drift * 100, 1), **plan["outputs"]}
    _emit(result, args.json, lambda d: print(
        f"Cast done: {d['segments']} segment(s), ~{d['credits']:,} credits, voice {d['duration_s']}s "
        f"(planned {d['planned_s']}s, {d['drift_pct']}% off).\n  {d['voice']}\n  {d['timeline']}\n  "
        f"{d['captions']}\n  {d['lock']}"))
    if drift > 0.15:
        _eprint("WARNING: voice length is more than 15% off the plan; the storyboard timings follow "
                "voice_timeline.json, but check the beat pacing.")


# ---------------------------------------------------------------------------
# Command Handlers: VOICE DESIGN (paid gate: the owner approves before any call)
# ---------------------------------------------------------------------------

def voices_design(args: argparse.Namespace) -> None:
    text = None
    if args.text_file:
        text = Path(args.text_file).expanduser().read_text(encoding="utf-8").strip()
    elif args.text:
        text = args.text.strip()
    if text is not None and not (100 <= len(text) <= 1000):
        raise CLIError(f"preview text must be 100-1000 characters (got {len(text)}).")
    if text is None and not args.auto_text:
        raise CLIError("give --text/--text-file (100-1000 chars) or --auto-text.")
    body: Dict[str, Any] = {"voice_description": args.description, "model_id": args.model,
                            "auto_generate_text": bool(args.auto_text and text is None),
                            "loudness": args.loudness, "guidance_scale": args.guidance_scale}
    if text is not None:
        body["text"] = text
    if args.seed is not None:
        body["seed"] = args.seed
    out_dir = Path(args.out_dir).expanduser()
    if args.dry_run:
        _emit({"dry_run": True, "endpoint": "POST /v1/text-to-voice/design", "body": body, "out_dir": str(out_dir)},
              args.json, lambda d: print(f"[DRY RUN] 0 credits spent.\n  POST /v1/text-to-voice/design\n"
                                         f"  {json.dumps(d['body'], ensure_ascii=False)}\n  previews -> {out_dir}"))
        return
    api_key = load_api_key(args)
    _confirm_action(f"Voice Design spends credits (previews of ~{len(text or '') or 'auto'} chars x 3). "
                    f"Design '{_truncate(args.description, 40)}' into {out_dir}?", args.yes)
    resp, _ = api_post_json("/v1/text-to-voice/design", api_key, body=body,
                            query={"output_format": args.output_format})
    out_dir.mkdir(parents=True, exist_ok=True)
    previews = []
    for i, p in enumerate(resp.get("previews", []), 1):
        f = out_dir / f"preview_{i}.mp3"
        f.write_bytes(base64.b64decode(p["audio_base_64"]))
        previews.append({"n": i, "file": f.name, "generated_voice_id": p["generated_voice_id"],
                         "duration_secs": p.get("duration_secs")})
    record = {"designed_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
              "request": body, "text": resp.get("text"), "previews": previews}
    (out_dir / "previews.json").write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8",
                                           newline="\n")
    _emit(record, args.json, lambda d: print(
        "\n".join(f"  preview {p['n']}: {out_dir / p['file']}  generated_voice_id={p['generated_voice_id']}"
                  for p in d["previews"])
        + "\nListen, then keep one with: voices save-design --generated-voice-id <id> --name <name> "
          "--description \"...\" --not-selected <other ids>"))


def voices_save_design(args: argparse.Namespace) -> None:
    body: Dict[str, Any] = {"voice_name": args.name, "voice_description": args.description,
                            "generated_voice_id": args.generated_voice_id}
    if args.labels:
        body["labels"] = json.loads(args.labels)
    if args.not_selected:
        body["played_not_selected_voice_ids"] = [x.strip() for x in args.not_selected.split(",") if x.strip()]
    if args.dry_run:
        _emit({"dry_run": True, "endpoint": "POST /v1/text-to-voice", "body": body}, args.json,
              lambda d: print(f"[DRY RUN]\n  POST /v1/text-to-voice\n  {json.dumps(d['body'], ensure_ascii=False)}"))
        return
    api_key = load_api_key(args)
    _confirm_action(f"Save designed voice '{args.name}' to the ElevenLabs library?", args.yes)
    resp, _ = api_post_json("/v1/text-to-voice", api_key, body=body)
    vid = resp.get("voice_id")
    _emit({"voice_id": vid, "name": resp.get("name")}, args.json, lambda d: print(
        f"Saved voice '{d['name']}': voice_id={d['voice_id']} (model={DEFAULT_MODEL_ID})"))


# ---------------------------------------------------------------------------
# Command Handlers: HISTORY (0-Credit Recovery)
# ---------------------------------------------------------------------------

def history_list(args: argparse.Namespace) -> None:
    api_key = load_api_key(args)
    resp = api_get_json("/v1/history", api_key, query={"page_size": args.limit})
    items = []
    for h in resp.get("history", []):
        ts = h.get("date_unix")
        date_str = dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc).strftime("%Y-%m-%d %H:%M") if ts else ""
        items.append({
            "history_item_id": h.get("history_item_id"),
            "date_utc": date_str,
            "voice_name": h.get("voice_name") or "",
            "model_id": h.get("model_id") or "",
            "chars": (h.get("character_count_change_to", 0) or 0) - (h.get("character_count_change_from", 0) or 0),
            "text_preview": _truncate(h.get("text"), 42),
        })

    def _fmt(rows):
        if not rows:
            print("No generation history found.")
            return
        print(_format_table(
            ["HISTORY ITEM ID", "DATE (UTC)", "VOICE", "MODEL", "TEXT"],
            [[r["history_item_id"], r["date_utc"], _truncate(r["voice_name"], 16), r["model_id"], r["text_preview"]] for r in rows],
        ))

    _emit(items, args.json, _fmt)


def history_download(args: argparse.Namespace) -> None:
    api_key = load_api_key(args)
    out_path = Path(args.out).expanduser()
    audio_bytes, _ = api_request(
        "GET",
        f"/v1/history/{args.history_item_id}/audio",
        api_key,
        accept="audio/mpeg",
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(audio_bytes)
    _emit(
        {"downloaded": True, "history_item_id": args.history_item_id, "output": str(out_path), "bytes": len(audio_bytes)},
        args.json,
        lambda d: print(f"Recovered audio from history ({d['bytes']:,} bytes, 0 credits): {d['output']}"),
    )


# ---------------------------------------------------------------------------
# Command Handlers: PRONUNCIATION DICTIONARIES
# ---------------------------------------------------------------------------

def _load_rules_json(rules_file: str) -> List[Dict[str, Any]]:
    path = Path(rules_file).expanduser()
    if not path.is_file():
        raise CLIError(f"Rules file not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CLIError(f"Invalid JSON in rules file {path}: {exc}") from exc
    rules = data.get("rules") if isinstance(data, dict) else data
    if not isinstance(rules, list) or not rules:
        raise CLIError("Rules JSON must be a non-empty list of alias/phoneme rule objects (or {'rules': [...]}).")
    for idx, rule in enumerate(rules):
        if not isinstance(rule, dict) or "string_to_replace" not in rule or "type" not in rule:
            raise CLIError(f"Rule #{idx + 1} must include 'string_to_replace' and 'type' ('alias' or 'phoneme').")
    return rules


def dict_list(args: argparse.Namespace) -> None:
    api_key = load_api_key(args)
    resp = api_get_json("/v1/pronunciation-dictionaries", api_key)
    dicts = [
        {
            "id": d.get("id"),
            "name": d.get("name"),
            "latest_version_id": d.get("latest_version_id"),
            "rules_count": d.get("latest_version_rules_num", 0),
        }
        for d in resp.get("pronunciation_dictionaries", [])
    ]

    def _fmt(rows):
        if not rows:
            print("No pronunciation dictionaries found.")
            return
        print(_format_table(
            ["DICTIONARY ID", "LATEST VERSION ID", "RULES", "NAME"],
            [[r["id"], r["latest_version_id"], r["rules_count"], _truncate(r["name"] or "", 32)] for r in rows],
        ))

    _emit(dicts, args.json, _fmt)


def dict_create(args: argparse.Namespace) -> None:
    rules = _load_rules_json(args.rules_file)
    body: Dict[str, Any] = {"name": args.name.strip(), "rules": rules}
    if args.description:
        body["description"] = args.description
    if args.dry_run:
        _emit({"dry_run": True, "body": body}, args.json, lambda d: print(f"[DRY RUN] Would create dictionary '{args.name}' with {len(rules)} rule(s)."))
        return

    api_key = load_api_key(args)
    resp, _ = api_post_json("/v1/pronunciation-dictionaries/add-from-rules", api_key, body=body)
    result = {
        "id": resp.get("id"),
        "version_id": resp.get("version_id"),
        "rules_count": resp.get("version_rules_num"),
        "locator": f"{resp.get('id')}:{resp.get('version_id')}",
    }
    _emit(result, args.json, lambda d: print(f"Created pronunciation dictionary ({d['rules_count']} rules). Use --pronunciation-dict {d['locator']}"))


def dict_add_rules(args: argparse.Namespace) -> None:
    rules = _load_rules_json(args.rules_file)
    if args.dry_run:
        _emit({"dry_run": True, "dictionary_id": args.dictionary_id, "rules": rules}, args.json, lambda d: print(f"[DRY RUN] Would add {len(rules)} rule(s) to {args.dictionary_id}."))
        return

    api_key = load_api_key(args)
    resp, _ = api_post_json(
        f"/v1/pronunciation-dictionaries/{args.dictionary_id}/add-rules",
        api_key,
        body={"rules": rules},
    )
    result = {
        "id": resp.get("id"),
        "version_id": resp.get("version_id"),
        "rules_count": resp.get("version_rules_num"),
        "locator": f"{resp.get('id')}:{resp.get('version_id')}",
    }
    _emit(result, args.json, lambda d: print(f"Updated pronunciation dictionary ({d['rules_count']} rules). New locator: {d['locator']}"))


# ---------------------------------------------------------------------------
# Argument Parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cog-voice",
        description="Cog & Code (@cogandcode) — ElevenLabs Voiceover Narration CLI",
    )
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON.")
    parser.add_argument("--key-file", help="Path to local API key file (overrides ELEVENLABS_KEY_PATH).")

    subparsers = parser.add_subparsers(dest="group", required=True)

    # --- auth ---
    p_auth = subparsers.add_parser("auth", help="Configure or verify ElevenLabs API key.")
    sp_auth = p_auth.add_subparsers(dest="action", required=True)

    p_auth_set = sp_auth.add_parser("set-key", help="Save your ElevenLabs API key securely (chmod 600).")
    p_auth_set.add_argument("--from-stdin", action="store_true", help="Read API key from stdin.")
    p_auth_set.set_defaults(func=auth_set_key)

    p_auth_st = sp_auth.add_parser("status", help="Check local API key status (0 credits).")
    p_auth_st.add_argument("--verify", action="store_true", help="Verify key against /v1/user/subscription (0 credits).")
    p_auth_st.set_defaults(func=auth_status)

    p_auth_clr = sp_auth.add_parser("clear", help="Delete the locally stored API key file.")
    p_auth_clr.set_defaults(func=auth_clear)

    # --- account ---
    p_acc = subparsers.add_parser("account", help="Inspect ElevenLabs plan tier and remaining credits (0 credits).")
    sp_acc = p_acc.add_subparsers(dest="action", required=True)
    p_acc_st = sp_acc.add_parser("status", help="Show plan tier, credit usage, and reset time.")
    p_acc_st.set_defaults(func=account_status)

    # --- models ---
    p_mod = subparsers.add_parser("models", help="Inspect live ElevenLabs TTS models (0 credits).")
    sp_mod = p_mod.add_subparsers(dest="action", required=True)
    p_mod_ls = sp_mod.add_parser("list", help="List available Text-to-Speech models.")
    p_mod_ls.add_argument("--all", action="store_true", help="Include non-TTS models.")
    p_mod_ls.set_defaults(func=models_list)

    # --- voices ---
    p_voc = subparsers.add_parser("voices", help="Search and list available narrator voices (0 credits).")
    sp_voc = p_voc.add_subparsers(dest="action", required=True)
    p_voc_ls = sp_voc.add_parser("list", help="List and filter available voices.")
    p_voc_ls.add_argument("--query", help="Filter locally by name, accent, or description.")
    p_voc_ls.add_argument("--category", help="Filter by category (e.g., premade, cloned, generated).")
    p_voc_ls.add_argument("--accent", help="Filter by accent label (e.g., american, british).")
    p_voc_ls.add_argument("--limit", type=int, default=30, help="Maximum voices to display (default: 30).")
    p_voc_ls.set_defaults(func=voices_list)

    p_voc_ds = sp_voc.add_parser("design", help="Voice Design: 3 previews from a description (SPENDS CREDITS; owner gate).")
    p_voc_ds.add_argument("--description", required=True, help="Voice description (age, accent, timbre, pace, attitude).")
    p_voc_ds.add_argument("--text", help="Preview text, 100-1000 characters.")
    p_voc_ds.add_argument("--text-file", help="File holding the preview text.")
    p_voc_ds.add_argument("--auto-text", action="store_true", help="Let ElevenLabs write the preview text.")
    p_voc_ds.add_argument("--model", choices=("eleven_ttv_v3", "eleven_multilingual_ttv_v2"), default="eleven_ttv_v3")
    p_voc_ds.add_argument("--loudness", type=float, default=0.5, help="-1..1 (0 is about -24 LUFS; default 0.5).")
    p_voc_ds.add_argument("--guidance-scale", type=float, default=5.0, help="Prompt adherence (default 5).")
    p_voc_ds.add_argument("--seed", type=int)
    p_voc_ds.add_argument("--output-format", default="mp3_44100_128")
    p_voc_ds.add_argument("--out-dir", required=True, help="e.g. .build/voice_design/narrator (gitignored).")
    p_voc_ds.add_argument("--yes", action="store_true")
    p_voc_ds.add_argument("--dry-run", action="store_true", help="Show the request; 0 credits.")
    p_voc_ds.set_defaults(func=voices_design)

    p_voc_sv = sp_voc.add_parser("save-design", help="Save one Voice Design preview as a library voice.")
    p_voc_sv.add_argument("--generated-voice-id", required=True)
    p_voc_sv.add_argument("--name", required=True)
    p_voc_sv.add_argument("--description", required=True)
    p_voc_sv.add_argument("--labels", help='JSON object, e.g. {"role": "narrator"}')
    p_voc_sv.add_argument("--not-selected", help="Comma-separated generated ids you played but did not keep.")
    p_voc_sv.add_argument("--yes", action="store_true")
    p_voc_sv.add_argument("--dry-run", action="store_true")
    p_voc_sv.set_defaults(func=voices_save_design)

    # --- cast ---
    p_cast = subparsers.add_parser("cast", help="Voice a beat script.md per segment: voice.wav, voice_timeline.json, captions.srt, lock.")
    p_cast.add_argument("--script", required=True, help="Path to beat-formatted script.md.")
    p_cast.add_argument("--cast", help='cast.json: {"NARRATOR": "<voice_id>" | {"voice_id", "settings", "model"}, "CHARACTER:Name": ...}')
    p_cast.add_argument("--out-dir", required=True, help="Output directory for generated voiceover and lock files.")
    p_cast.add_argument("--model", default=DEFAULT_MODEL_ID)
    p_cast.add_argument("--output-format", choices=VALID_OUTPUT_FORMATS, default=DEFAULT_OUTPUT_FORMAT)
    p_cast.add_argument("--language", help="ISO 639-1 code (e.g. en).")
    p_cast.add_argument("--seed", type=int, help="Base seed; segment i uses seed+i.")
    p_cast.add_argument("--pronunciation-dict", action="append", help="'<id>:<version_id>' (repeatable, max 3).")
    p_cast.add_argument("--only-lines", help="Regenerate only these segment ids (e.g. S003,S007); needs --allow-regenerate.")
    p_cast.add_argument("--allow-regenerate", action="store_true")
    p_cast.add_argument("--reason")
    p_cast.add_argument("--skip-quota-check", action="store_true")
    p_cast.add_argument("--yes", action="store_true")
    p_cast.add_argument("--dry-run", action="store_true", help="Parse, check the cast and estimate credits; 0 credits.")
    p_cast.set_defaults(func=cast)

    # --- preflight ---
    p_pre = subparsers.add_parser("preflight", help="Run 0-credit script, duration, and model-compatibility audit.")
    p_pre.add_argument("--script", help="Path to finalized script file (.txt or .md).")
    p_pre.add_argument("--text", help="Inline narration text.")
    p_pre.add_argument("--strip-markdown", action="store_true", help="Strip YAML frontmatter, # headings, and HTML comments.")
    p_pre.add_argument("--model", default=DEFAULT_MODEL_ID, help=f"Target ElevenLabs model ID (default: {DEFAULT_MODEL_ID}).")
    p_pre.add_argument("--output-format", choices=VALID_OUTPUT_FORMATS, default=DEFAULT_OUTPUT_FORMAT, help=f"Target output format (default: {DEFAULT_OUTPUT_FORMAT}).")
    p_pre.add_argument("--check-quota", action="store_true", help="Also verify remaining ElevenLabs credits via API (0 credits).")
    p_pre.add_argument("--cog-script", action="store_true", help="Treat --script as a Cog & Code script.md: send only NARRATOR/CHARACTER lines, check beat format.")
    p_pre.set_defaults(func=preflight)

    # --- generate ---
    p_gen = subparsers.add_parser("generate", help="Generate episode voiceover once with audit lock, timestamps, and .srt.")
    p_gen.add_argument("--script", help="Path to finalized script file (.txt or .md).")
    p_gen.add_argument("--text", help="Inline narration text.")
    p_gen.add_argument("--strip-markdown", action="store_true", help="Strip YAML frontmatter, # headings, and HTML comments.")
    p_gen.add_argument("--voice-id", required=True, help="ElevenLabs narrator voice ID (find via `voices list`).")
    p_gen.add_argument("--out-dir", required=True, help="Output directory for voiceover files.")
    p_gen.add_argument("--basename", default="voiceover", help="Base filename for outputs (default: voiceover).")
    p_gen.add_argument("--model", default=DEFAULT_MODEL_ID, help=f"ElevenLabs model ID (default: {DEFAULT_MODEL_ID}).")
    p_gen.add_argument("--output-format", choices=VALID_OUTPUT_FORMATS, default=DEFAULT_OUTPUT_FORMAT, help=f"Audio output format (default: {DEFAULT_OUTPUT_FORMAT}).")
    p_gen.add_argument("--language", help="Optional ISO 639-1 language code (e.g., en).")
    p_gen.add_argument("--stability", type=float, help="Voice stability (0.0 to 1.0).")
    p_gen.add_argument("--similarity", type=float, help="Voice similarity boost (0.0 to 1.0).")
    p_gen.add_argument("--style", type=float, help="Voice style exaggeration (0.0 to 1.0; ignored on eleven_v4/v3).")
    p_gen.add_argument("--speed", type=float, help="Speaking speed (0.7 to 1.2; ignored on eleven_v4/v3).")
    p_gen.add_argument("--seed", type=int, help="Optional deterministic sampling seed (0 to 4294967295).")
    p_gen.add_argument("--text-normalization", choices=("auto", "on", "off"), default="auto", help="Text normalization mode (default: auto).")
    p_gen.add_argument("--pronunciation-dict", action="append", help="Pronunciation dictionary locator '<id>:<version_id>' (repeatable, max 3).")
    p_gen.add_argument("--with-timestamps", action=argparse.BooleanOptionalAction, default=True, help="Use /with-timestamps to also write word JSON + .srt (default: true).")
    p_gen.add_argument("--normalize", action="store_true", help="Also run local ffmpeg to export 48 kHz, -14 LUFS master WAV ($0 credits).")
    p_gen.add_argument("--skip-quota-check", action="store_true", help="Skip pre-generation 0-credit quota check.")
    p_gen.add_argument("--allow-regenerate", action="store_true", help="Override one-time generation lockfile (requires --reason).")
    p_gen.add_argument("--reason", help="Documented root cause required when using --allow-regenerate.")
    p_gen.add_argument("--yes", action="store_true", help="Skip interactive confirmation prompt.")
    p_gen.add_argument("--dry-run", action="store_true", help="Validate script & payload and preview outputs without spending credits.")
    p_gen.set_defaults(func=generate)

    # --- history ---
    p_his = subparsers.add_parser("history", help="List and re-download past voiceovers at 0 credits.")
    sp_his = p_his.add_subparsers(dest="action", required=True)

    p_his_ls = sp_his.add_parser("list", help="List recent ElevenLabs generation history.")
    p_his_ls.add_argument("--limit", type=int, default=20, help="Number of history items to fetch (default: 20).")
    p_his_ls.set_defaults(func=history_list)

    p_his_dl = sp_his.add_parser("download", help="Re-download a past generation's audio at 0 credits.")
    p_his_dl.add_argument("history_item_id", help="History item ID from `history list`.")
    p_his_dl.add_argument("--out", required=True, help="Destination file path (e.g., voiceover_recovered.mp3).")
    p_his_dl.set_defaults(func=history_download)

    # --- dict ---
    p_dic = subparsers.add_parser("dict", help="Manage reusable technical-term pronunciation dictionaries.")
    sp_dic = p_dic.add_subparsers(dest="action", required=True)

    p_dic_ls = sp_dic.add_parser("list", help="List workspace pronunciation dictionaries.")
    p_dic_ls.set_defaults(func=dict_list)

    p_dic_cr = sp_dic.add_parser("create", help="Create a pronunciation dictionary from a JSON rules file.")
    p_dic_cr.add_argument("--name", required=True, help="Dictionary name (e.g., cog-and-code-tech-terms).")
    p_dic_cr.add_argument("--rules-file", required=True, help="Path to JSON file containing alias/phoneme rules.")
    p_dic_cr.add_argument("--description", help="Optional description.")
    p_dic_cr.add_argument("--dry-run", action="store_true", help="Validate rules file without calling the API.")
    p_dic_cr.set_defaults(func=dict_create)

    p_dic_add = sp_dic.add_parser("add-rules", help="Add or update rules in an existing pronunciation dictionary.")
    p_dic_add.add_argument("dictionary_id", help="Pronunciation dictionary ID.")
    p_dic_add.add_argument("--rules-file", required=True, help="Path to JSON file containing alias/phoneme rules.")
    p_dic_add.add_argument("--dry-run", action="store_true", help="Validate rules file without calling the API.")
    p_dic_add.set_defaults(func=dict_add_rules)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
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
        _eprint(f"Unexpected error: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
