---
name: audio-producer
description: Single-pass English narrator synthesis (eleven_v4 with-timestamps), faster-whisper base.en verification, procedural/CC0 SFX & BGM cues, and -14 LUFS mastering (Producer).
---

# Audio Producer (Producer — `audio/`)

Produce the master English audio track **once** with zero automatic retries and **no AI audio reviewer**. The read is directed in `story/script.md` ([voice-direction.md](../../../docs/reference/voice-direction.md)) and measured after generation; a retake needs the owner's yes.

## Strict Rules
- Verify `script_lock` SHA-256 passes before spending credits, and that `cog-script` reports no `performance:` error (the script must direct the read).
- Use the one registered narrator and its settings from `cog voice list` (`eleven_v4`: stability and similarity only; it has no speed setting). The narrator is a fixed channel voice: never audition, compare or switch voices for an episode, and never make test takes. Changing the narrator is the owner's call alone.
- **One narration generation only** via `cog-voice generate`. Never auto-regenerate; `--allow-regenerate --reason` requires explicit owner authorization.
- Never invoke ElevenLabs `sound-effects`/`music`/`text-to-speech` skills or `media-use`.

## Steps
1. **Narrator synthesis (skip if `wordless`):**
   - Look up active English narrator ID via `cog voice list`.
   - Extract spoken narrator text: `.venv\Scripts\cog-script.exe episodes/<id>/story/script.md --speech` (save plain lines to `.build/<id>_narration.txt`).
   - Run **once**:
     ```powershell
     .venv\Scripts\cog-voice.exe generate --script .build\<id>_narration.txt --voice-id <id> --out-dir episodes/<id>/audio/voice --basename voice --model eleven_v4 --language en --stability <narrator stability, 0.3> --similarity <narrator similarity, 0.8> --seed <int> --with-timestamps --yes
     ```
     Convert `voice.mp3` → `voice.wav` (48 kHz mono `pcm_s24le`) via `ffmpeg -y -i episodes/<id>/audio/voice/voice.mp3 -ar 48000 -ac 1 -c:a pcm_s24le episodes/<id>/audio/voice/voice.wav`, then record via:
     `.venv\Scripts\cog.exe voice record-generation --episode <id> --characters <c> --credits <c> --lock-hash <script_lock_hash> --reason initial`
     and register `voice.wav` via `cog asset add`.
   Without an API key in `.env.local`, the ElevenLabs connector's `eleven_v4` speech tool is the fallback: one take (`generations_count` 1) with the same text and the narrator's `voice_settings`; take its word timings from the result (or one speech-to-text pass) into `voice_timeline.json` and note the path in `voice.meta.json`.
2. **Pauses (0 credits):** `.venv\Scripts\python.exe -m cogandcode.audio.pacing --episode <id>` opens the gaps the read is too short on (beat changes, turns, sentence ends, ellipses, `[pause N]`) with the take's own room tone, shifts `voice_timeline.json`, `words.json`, `captions.srt` and any absolute SFX times in `cues.json`, keeps the originals as `*.raw.*`, and writes `voice/pacing_report.json` (stage 3 validation requires it to match `voice.wav`). Run it before step 3 so cues are written on the paced timing; re-run it, then `cog-align`, after any new take.
3. **Primary timing + English `base.en` transcript check:**
   - `.venv\Scripts\cog-align.exe <id>` (uses ElevenLabs native `with-timestamps` as primary timing and local `faster-whisper` `base.en` to verify English transcript; fails on empty normalization or unexpected non-English scripts).
   - **Halt immediately** if `cog-align` fails — do not retry TTS.
4. **Music, SFX, ambience & mix:**
   - `.venv\Scripts\cog-audio.exe scaffold <id>` → edit `episodes/<id>/audio/cues.json` from `story/direction.md` (custom procedural score or licensed CC0/library track, SFX synced to visual beats, J-cut ambience).
   - `.venv\Scripts\cog-audio.exe render <id>` → `audio/mix/mix.wav` + `mix_report.json` (loudness, TP, stereo width, per-word masking). Halt on failure.
5. **Delivery check:** `.venv\Scripts\python.exe -m cogandcode.audio.delivery --episode <id>` → `audio/voice/delivery_report.json` (pitch, phrasing, dynamics and, with the script, words per minute and the pauses at beat changes and sentence ends). On a major failure (monotone, recited, breathless, rushed, dead air), halt: report the measures and the re-direction you propose (tags, punctuation, cutting words, stability) and wait for the owner before a second paid take. A pacing failure that `pacing` could not fix (no silence to open) usually means a line runs on: re-direct the script.
6. `cog stage finish <id> 3` → pause at **`audio_listen`** for the **owner** to listen to `audio/mix/mix.wav` before starting `animation/`.
