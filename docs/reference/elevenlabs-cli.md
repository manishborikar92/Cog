# `cog-voice` (`elevenlabs`): voice CLI reference (PowerShell)

`cog-voice` (`src/cogandcode/cli/elevenlabs.py`) is the **only** path to ElevenLabs, and it is used for spoken voice only. Claude Code runs it; Antigravity's permissions deny it. It uses only the standard library (plus ffmpeg to assemble `voice.wav`). The rules are in [asset policy](../standards/asset-policy.md#3-voice-generation-protocol), and the key setup is in [SETUP.md](../SETUP.md#elevenlabs).

```powershell
.venv\Scripts\cog-voice.exe [--json] [--key-file PATH] <group> <command> …
```

The key lives in `%USERPROFILE%\.config\cog-and-code\elevenlabs_api_key`, or in the `ELEVENLABS_API_KEY` environment variable. Never put it in the repo.

## Zero-credit commands

| Command | Use |
| --- | --- |
| `auth set-key` / `auth status --verify` / `auth clear` | Store, check or delete the local key file |
| `account status` | Plan, credits left, reset date |
| `models list` | The live TTS models. Run it **before every episode's TTS formatting** to confirm the latest model and its rules. |
| `voices list [--query --accent …]` | Find library voices (for characters) |
| `preflight --script 04_script\script.md --cog-script --model <id> --check-quota` | Sends only the spoken lines to the checks: length, cost, syntax (no SSML `<break>` on v3/v4), quota, and the speech estimate against the planned beats |
| `cast … --dry-run` | Parses the speaker tags, lists every TTS segment, flags speakers with no voice in `cast.json`, and estimates credits. No key needed. |
| `voices design … --dry-run` / `voices save-design … --dry-run` | Show the exact request without calling the API |
| `history list` / `history download ID --out …` | Recover a lost file at 0 credits |
| `dict create\|list\|add-rules` | Pronunciation dictionaries, passed to `cast` (or `generate`) with `--pronunciation-dict <id>:<version_id>` |

## Paid commands (owner gate)

| Command | Use |
| --- | --- |
| `voices design --description "…" (--text "…" \| --text-file F \| --auto-text) --out-dir .build\voice_design\narrator [--model eleven_ttv_v3] [--seed N]` | **Narrator setup only (paid, owner-approved).** ElevenLabs Voice Design: three previews from a description. Preview text must be 100–1000 characters. It writes `preview_N.mp3` (gitignored) and `previews.json` with each `generated_voice_id`. |
| `voices save-design --generated-voice-id ID --name "<name>" --description "…" [--not-selected id2,id3]` | Keeps the chosen preview as a library voice and prints its `voice_id`. Then register it with `cog voice add --role narrator --name <name> --voice-id <id> --model <model>`. |
| `cast --script episodes\<id>\04_script\script.md --cast episodes\<id>\05_audio\cast.json --out-dir episodes\<id>\05_audio\voice` | **The standard path, after the script lock.** One locked run that voices every segment with its speaker's voice (see below). It refuses to run when `metadata.json` exists. |
| `cast … --allow-regenerate --only-lines S003,S007 --reason "<root cause>"` | A corrective pass, only when the owner asks for it. It regenerates only the named segments and reuses the rest (their text must be unchanged). |
| `generate --script … --voice-id … --out-dir …` | The original single-voice command. It stays for ad-hoc narration, but episodes use `cast`, which writes the beat timeline. |

### What `cast` does

1. Parses `script.md` with `cogandcode.cli.cogscript`. Each `NARRATOR:` / `CHARACTER:<Name>:` line is split at its `[pause N]` markers into **segments** `S001`, `S002`, …. Splitting costs nothing extra (credits follow characters) and puts every pause exactly where the script marks it. `NONE:` lines are not voiced.
2. Calls `POST /v1/text-to-speech/{voice_id}/with-timestamps` once per segment, sending the neighbouring segments as `previous_text` / `next_text` so the delivery flows across cuts. `--seed N` gives segment *i* the seed *N + i*.
3. Assembles `voice.wav` (48 kHz, mono, 24-bit):
   - a 0.15 s lead-in;
   - 0.25 s between lines of one beat and 0.35 s between beats;
   - a script pause replaces the gap after its segment;
   - a wordless beat (only `NONE:` lines) keeps its planned length as silence.
4. Writes these to `--out-dir`:

| File | Contents |
| --- | --- |
| `segments/SNNN_<beat>.mp3` | The raw audio of each request |
| `voice.wav` | The assembled voice stem, which `cogandcode.audio.build` mixes |
| `voice_timeline.json` | `segments[]` (speaker, text, start, end, words with global times), `beats{}` (start, end and duration of every beat on the real voice clock), `beat_starts`, `speakers`, `duration_s` |
| `captions.srt` | Short caption cues from the word times |
| `metadata.json` | The lockfile: model, cast, text hash, per-segment request ids and words, credits, regeneration history |

`cogandcode.audio.build render` and the animator read `voice_timeline.json`, so the music, SFX cues and scenes follow the real voice timing instead of the planned beat lengths. The command warns when the voice is more than 15% longer or shorter than planned.

After a real run, record it: `cog voice record-generation --episode <id> --voice-db-id <n> --characters <c> --credits <c> --lock-hash <script_lock hash>`.

### `cast.json`

```json
{ "NARRATOR": {"voice_id": "<narrator voice id>", "settings": {"stability": 0.5, "similarity_boost": 0.8}},
  "CHARACTER:Inventor": "<library voice id>" }
```

A value is a voice id, or an object with `voice_id`, optional `settings` (`stability`, `similarity_boost`, `style`, `speed`), an optional per-voice `model` and optional `pronunciation_dicts`. Keys starting with `_` are ignored (use `_note` for comments). Script lines are tagged as described in [storytelling](../creative/storytelling.md#script-format).

## Model notes

- Never assume an older model's conventions. Check the current docs, plus `models list`, before formatting.
- On v3/v4 models, write pauses with punctuation and `[pause N]`. Use audio tags (for example `[curious]`) only where the docs list them. Do not use SSML `<break>`.
- Spell out numbers, units and acronyms the way they should be spoken, or add a dictionary rule.

## Output-format limits

| Format | Minimum plan |
| --- | --- |
| `mp3_44100_128` (default) | Starter |
| `mp3_44100_192` | Creator |
| `pcm_44100`, `pcm_48000` | Pro |

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| 401 `invalid_api_key` | Re-run `auth set-key`, or check the environment variable. |
| 403 on output format | Use `mp3_44100_128` on Starter. |
| Preflight fails on `<break>` | Replace the tag with punctuation or `[pause N]`. |
| `cast` says a voice is missing | Add the speaker's key to `cast.json` exactly as tagged, for example `CHARACTER:Strip`. |
| Lockfile blocks a run | Correct. Fix it in the mix; a corrective pass (`--allow-regenerate --only-lines … --reason …`) runs only when the owner asks for it. |
| `--only-lines` says a segment changed | The script changed after the cast. That needs a re-lock and a full cast, not a partial one. |
