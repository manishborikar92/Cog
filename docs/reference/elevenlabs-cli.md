# `cog-voice`: ElevenLabs CLI Reference (PowerShell)

`cog-voice` ([`src/cogandcode/cli/elevenlabs.py`](../../src/cogandcode/cli/elevenlabs.py)) handles ElevenLabs spoken voiceover synthesis using Python stdlib (with optional `ffmpeg` for `--normalize` and `cast`). Setup instructions live in [SETUP.md](../SETUP.md#6-elevenlabs-cog-voice).

```powershell
.venv\Scripts\cog-voice.exe [--json] [--key-file PATH] <group> <command> ...
```

- API key lives in gitignored `.env.local` (`ELEVENLABS_API_KEY`), populated automatically by `auth set-key` (or overridden via `ELEVENLABS_KEY_PATH` / `--key-file`). Never commit keys.
- Active narrator reference: **Archel – Calm, Clear Narrator** (`voice_id`: `iLODXmmvhNvcXUUOnMgO`, default model `eleven_v4`).

## Zero-Credit Commands

| Command | Purpose |
| --- | --- |
| `auth set-key` / `auth status --verify` / `auth clear` | Configure, verify, or clear stored API key |
| `account status` | Inspect plan tier, remaining credits, and reset window |
| `models list [--all]` | List live TTS models |
| `voices list [--query --category --accent --limit]` | Browse available voices |
| `preflight --script <file> [--cog-script] [--model <id>] [--check-quota]` | Estimate character/credit cost, duration, tags, and model compatibility at 0 credits |
| `cast --script <script.md> --cast <cast.json> --out-dir <dir> --dry-run` | Parse beat script (`NARRATOR:` / `CHARACTER:<Name>:`), show segments, and estimate credits |
| `voices design ... --dry-run` / `voices save-design ... --dry-run` | Preview payload without calling the API |
| `history list [--limit]` / `history download ID --out <path>` | List and recover past audio at 0 credits |
| `dict list` / `dict create` / `dict add-rules` | Manage pronunciation dictionaries (`--pronunciation-dict <id>:<version_id>`) |

## Credit-Spending Commands (Confirm with Owner First)

| Command | Purpose |
| --- | --- |
| `generate --script <file> --voice-id <id> --out-dir <dir> [--with-timestamps] [--normalize]` | Single-voice TTS synthesis with word JSON, `.srt` subtitles, and audit lockfile (`metadata.json`). Refuses re-runs without `--allow-regenerate --reason "..."`. |
| `cast --script <script.md> --cast <cast.json> --out-dir <dir>` | Multi-segment synthesis (`segments/*.mp3`), assembled 48 kHz mono WAV (`voice.wav`), `voice_timeline.json`, `captions.srt`, and lockfile (`metadata.json`). Requires local `ffmpeg` for assembly. |
| `voices design ... --out-dir <dir>` / `voices save-design ...` | Voice Design previews (100–1000 char preview text) and saving a selected preview. |

## Notes

- Check `models list` for active model constraints; on `eleven_v4` / v3 models, use punctuation and `[pause N]` markers rather than SSML `<break>`.
- Default output format is `mp3_44100_128` (compatible with Starter plan and above).
