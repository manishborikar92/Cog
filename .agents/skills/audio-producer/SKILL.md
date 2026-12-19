---
name: audio-producer
description: Single-pass English narrator synthesis (eleven_v4 with-timestamps), faster-whisper base.en verification, procedural/CC0 SFX & BGM cues, and -14 LUFS mastering (Producer).
---

# Audio Producer (Producer — `audio/`)

Produce the master English audio track **once** with zero automatic retries, zero retakes, and **no AI audio reviewer**.

## Strict Rules
- Verify `script_lock` SHA-256 passes before spending credits.
- **One narration generation only** via `cog-voice generate`. Never auto-regenerate; `--allow-regenerate --reason` requires explicit owner authorization.
- Never invoke ElevenLabs `sound-effects`/`music`/`text-to-speech` skills or `media-use`.

## Steps
1. **Narrator synthesis (skip if `wordless`):**
   - Look up active English narrator ID via `cog voice list`.
   - Extract spoken narrator text: `.venv\Scripts\cog-script.exe episodes/<id>/story/script.md --speech` (save plain lines to `.build/<id>_narration.txt`).
   - Run **once**:
     ```powershell
     .venv\Scripts\cog-voice.exe generate --script .build\<id>_narration.txt --voice-id <id> --out-dir episodes/<id>/audio/voice --basename voice --model eleven_v4 --language en --stability 0.48 --similarity 0.80 --seed <int> --with-timestamps --yes
     ```
     Convert `voice.mp3` → `voice.wav` (48 kHz mono `pcm_s24le`) via `ffmpeg -y -i episodes/<id>/audio/voice/voice.mp3 -ar 48000 -ac 1 -c:a pcm_s24le episodes/<id>/audio/voice/voice.wav`, then record via:
     `.venv\Scripts\cog.exe voice record-generation --episode <id> --voice-db-id <n> --characters <c> --credits <c> --lock-hash <script_lock_hash> --reason initial`
     and register `voice.wav` via `cog asset add`.
2. **Primary timing + English `base.en` transcript check:**
   - `.venv\Scripts\cog-align.exe <id>` (uses ElevenLabs native `with-timestamps` as primary timing and local `faster-whisper` `base.en` to verify English transcript; fails on empty normalization or unexpected non-English scripts).
   - **Halt immediately** if `cog-align` fails — do not retry TTS.
3. **Music, SFX, ambience & mix:**
   - `.venv\Scripts\cog-audio.exe scaffold <id>` → edit `episodes/<id>/audio/cues.json` from `story/direction.md` (custom procedural score or licensed CC0/library track, SFX synced to visual beats, J-cut ambience).
   - `.venv\Scripts\cog-audio.exe render <id>` → `audio/mix/mix.wav` + `mix_report.json` (loudness, TP, stereo width, per-word masking). Halt on failure.
4. `cog stage finish <id> 3` → pause at **`audio_listen`** for the **owner** to listen to `audio/mix/mix.wav` before starting `animation/`.
