---
name: audio-producer
description: Stage 3 audio production (Claude only, one pass): generate paid voice once from locked script, align & verify transcript with cog-align (faster-whisper), author cues.json from direction.md, and render master mix via cog-audio.
---

# Audio Producer: Stage 3 (`03_audio/`)

**Claude Producer only.** Antigravity never runs audio, ElevenLabs, FFmpeg, or `cogandcode.audio`. Never invoke `sound-effects`, `music`, or `text-to-speech` skills.

Read `02_script/script.md`, `02_script/direction.md`, `02_script/storyboard.json`, and `docs/reference/audio-kit.md`.

## Strict One-Pass Rule

- **ElevenLabs TTS runs ONCE** after `script_lock` (never regenerate to tweak pauses or words—use `cog-voice preflight` at Stage 2 first).
- If `cog-align` or `cog-audio render` fails (transcript mismatch, master loudness failure, or masked dialogue that cannot be trivially resolved cleanly in the cue design before render), **halt and report to the owner** for explicit direction before retrying paid synthesis.

## Workflow

1. Start Stage 3:
   ```powershell
   .venv\Scripts\cog.exe stage start <id> 3
   ```
2. **Generate paid voice ONCE** (unless `[wordless]`):
   ```powershell
   .venv\Scripts\cog-voice.exe cast <id>
   ```
   Writes `03_audio/voice/voice.wav` and `voice_timeline.json`, and records credits in `voice_generations`.
3. **Align & verify transcript locally (`faster-whisper` via `cog-align`):**
   ```powershell
   .venv\Scripts\cog-align.exe <id> --json
   ```
   - Confirms spoken audio matches `02_script/script.md` (catches dropped words, truncation, or garbled reads immediately).
   - Emits canonical **`03_audio/voice/words.json`** (accurate word timestamps + aligned beat windows) and **`03_audio/voice/captions.srt`**.
   - **If `cog-align` exits non-zero:** stop immediately and report `transcript_check` output + recommended fix to owner.
4. **Scaffold & design audio cues from `02_script/direction.md`:**
   ```powershell
   .venv\Scripts\cog-audio.exe scaffold <id>
   ```
   Edit `03_audio/cues.json` thoroughly on the first authoring pass:
   - **BGM:** design a cohesive custom procedural score (`key`, `mode`, `tempo`, `progression`, `instruments`, `colour`, dynamic beat `sections`) OR point to a verified, sidecar-licensed library file in `assets/audio/` (`bar_cut_plan` aligns reveals on downbeats automatically).
   - **SFX:** replace all `TODO` cues with verified procedural `sfx.REGISTRY` hits (inspect options via `python -m cogandcode.audio.listening list`) or sidecar-licensed files from `assets/audio/index.json`—avoid stepping heavily on consonant speech bands!
   - **Ambience (optional):** specify room/environment beds (`{"kind": "day breeze", "t0": ..., "t1": ..., "gain_db": -24}`); `cog-audio` applies automatic J-cuts across scene shifts.
5. **Render master mix & validate gates:**
   ```powershell
   .venv\Scripts\cog-audio.exe render <id>
   ```
   Writes `03_audio/sfx/sfx.wav`, `bgm/bgm.wav`, `mix/mix.wav`, `mix/stems/{voice,sfx}.wav`, and `mix/mix_report.json` (`-14.0 LUFS ± 1`, `<= -1.0 dBTP`, stereo width, zero masked words), and registers stems/assets in PostgreSQL.
6. Validate and finish Stage 3:
   ```powershell
   .venv\Scripts\cog.exe validate <id> 3
   .venv\Scripts\cog.exe stage finish <id> 3
   ```
