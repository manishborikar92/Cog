# `cog-voice` (`elevenlabs`): Single-Narrator Voice CLI Reference

`cog-voice` (`src/cogandcode/cli/elevenlabs.py`) is the **only** path to ElevenLabs, strictly for **one English narrator voice** (`eleven_v4`, `/with-timestamps`). Multi-speaker `cast` / `CHARACTER:` synthesis has been removed. Claude Code runs it; Antigravity's permissions deny it.

```powershell
.venv\Scripts\cog-voice.exe [--json] [--key-file PATH] <command> ...
```

Key lookup: `ELEVENLABS_API_KEY` loaded from `.env.local` or the real environment (no `%USERPROFILE%\.config\cog-and-code\` defaults or fallbacks).

## Zero-Credit Commands

| Command | Use |
| --- | --- |
| `auth set-key` / `auth status --verify` / `auth clear` | Store, check, or remove the local key file |
| `account status` | Plan, credits remaining, reset date |
| `models list` | Live TTS models and limits |
| `voices list [--query --accent ...]` | Find an English narrator voice |
| `preflight --script story\script.md --cog-script --model eleven_v4 --check-quota` | Checks spoken narrator lines, syntax (rejects `<break>`), duration estimate, and quota |
| `generate ... --dry-run` | Preview endpoint, payload, and credit estimate without spending credits |
| `history list` / `history download ID --out ...` | Recover a past generation at 0 credits |
| `dict list` / `dict create` / `dict add-rules` | Manage technical-term pronunciation dictionaries |

## Paid Commands (Owner Gate — Run Once)

| Command | Use |
| --- | --- |
| `generate --script <narration.txt> --voice-id <id> --out-dir episodes\<id>\audio\voice --basename voice --model eleven_v4 --language en --stability 0.3 --similarity 0.80 --seed <int> --with-timestamps --yes` | Generates **single-narrator English voiceover once** with audit lockfile (`metadata.json`), native word timings (`voice_timings.json` + `voice_timeline.json`), and draft `voice.srt` (`cog-align` writes canonical `captions.srt`). Zero automatic retries/retakes; `--allow-regenerate --reason` requires explicit owner instruction. |
| `voices design` / `voices save-design` | Optional one-time narrator voice setup (owner-approved) |

## Model Notes (`eleven_v4`)
- No SSML `<break>` tags; use punctuation (`—`, `...`, `,`) and inline `[audio tags]` that change where the delivery changes (see [voice-direction.md](voice-direction.md)). `preflight --cog-script` runs the performance check.
- `eleven_v4` takes `stability` (0.3 for narration; 0.5 and up flattens a story read) and `similarity_boost` only.
- `style` and `speed` sliders are ignored on `eleven_v4`/`eleven_v3` and omitted automatically.
- Register the chosen English narrator with `cog voice add --role narrator --name "<name>" --voice-id <id> --model eleven_v4`.
- Record each episode run via `cog voice record-generation` and `cog asset add`.
