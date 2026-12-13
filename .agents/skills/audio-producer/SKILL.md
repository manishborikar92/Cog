---
name: audio-producer
description: "Stage 5 of a Cog & Code Short (pipeline v5), done by the producer: 5a the voice through cog-voice cast once after script_lock, with the fixed cast voices; 5b word and phoneme alignment with whisperx and the plan retimed to the real voice; 5c SFX from the plan's events, one music bed, ambience with J-cuts, and the master mix with its report. Use when an episode is at stage 5."
---

# Audio producer (stage 5)

**Runner:** the producer (Claude only; never Antigravity). **Reads:** the [creative bible](../../../docs/creative/creative-bible.md#6-sound) (sound), `04_script/script.md`, `story.md`, `direction.md` and `scene_plan.json` (its `sound` section: the bed, ambience per scene, events), `03_research/` for pronunciations, the active narrator and cast (`cog voice list`), the [asset policy](../../../docs/standards/asset-policy.md), the [elevenlabs reference](../../../docs/reference/elevenlabs-cli.md) and the [audio reference](../../../docs/reference/audio-kit.md). **Writes:** `05_audio/` (and the plan's retimed word landings), and the database only through `cog`.

`cog` means `.venv\Scripts\cog.exe`. `el` means `.venv\Scripts\cog-voice.exe`.

**Zero AI-generated media:** ElevenLabs is for spoken voice only. Music and SFX come from the curated **human-made** libraries (each file's licence recorded) or from `cogandcode.audio` (procedural). Never invoke the `media-use` or `style-sampling` skills, nor the ElevenLabs SFX, music or TTS skills.

> **Phase 1c (landed 2026-12-13):** SFX, ambience and music are placed automatically by `cogandcode.audio.library` from the plan's `sound` section, from the licensed libraries in `assets/audio/<library>/` (each file with a `<file>.json` sidecar: source URL, licence, download date, tags, bpm), with the procedural kit as the fallback for any sound with no library match. Run `.venv\Scripts\python.exe -m cogandcode.audio.library index` after adding files (a file without a sidecar is listed as `unlicensed` and never placed). Tag a file by its folder and name words (`footstep`, `wood`, `impact`, `cloth`, `wind`, `birds`, `music`…) or with `library sidecar … --tags`. Every library is downloaded only after the owner approves it by name. The engine's runner is `render\v5\director\tools\full_sound.py` (see the director README).

## 5a: the voice

1. `cog stage start <id> 5 --runner claude`. It refuses to start unless `script_lock` has passed; `stage finish` re-checks that `script.md` still matches the locked hash.
2. **Model check.** Run `el models list` and read the current ElevenLabs model docs. Confirm the model id, tags and pause syntax still match the script. If they don't, the script needs an edit, a new animatic and a re-lock with the owner, never a silent change here.
3. **Cast.** Write `05_audio/cast.json`: `NARRATOR` → the active narrator; each `CHARACTER:<Name>` → that character's fixed cast voice (designed once with Voice Design for the channel; never a clone or imitation of a real person). A character with no cast voice yet: a library voice (`el voices list`), noted in `notes.md` for the cast.
4. **Dry run (0 credits).** `el cast --script episodes\<id>\04_script\script.md --cast episodes\<id>\05_audio\cast.json --out-dir episodes\<id>\05_audio\voice --dry-run`. Fix every missing voice. Check the segment texts are what should be spoken, and note the credit estimate (about 700–900 for 60 s).
5. **Paid step.** The owner's `script_lock` on the animatic is the go-ahead. Run the same command without `--dry-run` (add `--yes`). **One run per episode.** Never loop retries.
6. **Five checks** on `voice.wav` and `voice_timeline.json`: quality (no clipping, artefacts or truncation), pronunciation, pacing (the hook lands in 0–2 s; the pauses sit on the reveals), consistency with the cast, and the drift warning. **Transcript check:** transcribe `voice.wav` locally with faster-whisper and compare it word for word with the script. Never regenerate it yourself: fix what you can in the mix, and take anything unusable to the owner. Then record the run: `cog voice record-generation --episode <id> --voice-db-id <n> --characters <c> --credits <c> --lock-hash <script_lock hash> --reason initial` and `cog asset add 05_audio/voice/voice.wav --episode <id> --kind voice --origin elevenlabs --licence "ElevenLabs paid plan, commercial use"`.

## 5b: alignment and retime

7. **Align** the real voice with whisperx (word and phoneme times, offline; the alignment model is approved) into `05_audio/voice/alignment.json`. Mouth tracks come from the phonemes: lips closed for at least 2 frames on m, b and p. Lip sync is scored against this alignment (lead ≤ 45 ms, lag ≤ 125 ms).
8. **Retime the plan:** every camera key with a `word` lands 0.2–1.5 s before that word's real time; the blocking and world events keep their beat-relative timing. Re-run `plan_check` on the retimed plan.

## 5c: sound and the mix

9. **Cue sheet.** `.venv\Scripts\python.exe -m cogandcode.audio.build scaffold <id>`, then fill it from the plan's `sound` section:
   - **one SFX per visible action**, on the plan's event times (footsteps per surface, doors, tools, impacts); vary seeds for repeats; never over a key word;
   - **ambience per scene**, starting 0.3–0.5 s before its picture at each transition (a J-cut); a cut on an action carries the action's sound across;
   - **one music bed for the whole Short**: fill the score in `cues.json` → `"bgm"` (key, mode, tempo, progression, instruments, colour) from `direction.md`, with a `brief` saying what it should feel like and why; the swell only at the turn or the reveal; the motif on the loop beat. `.venv\Scripts\python.exe -m cogandcode.audio.bgm options` lists the fields; `… bgm check episodes\<folder>\05_audio\cues.json` validates the score and prints its chords. Each Short gets its own music; never copy an example.
10. **Render the mix:** `.venv\Scripts\python.exe -m cogandcode.audio.build render <id>`. It refuses a cue sheet with any `TODO` or an invalid score, and exits non-zero if the master misses −14 ±0.5 LUFS or −1 dBTP, if the AAC probe is under 340 kbps, or if an SFX masks a spoken word (it prints each `MASKED` word with its beat and time). Fix a masked word here: move the cue, trim its `gain_db` or pan it off centre, then render again.
11. **Listen and check the report** (`05_audio/mix/mix_report.json`): the music matches the `brief` and the direction, `stand_in_voice` is false, ducking ≥ 8 dB, `stereo.pass` and `masking.pass` are true, every ambience change is a J-cut, and the swell sits on the turn or reveal. Listen to every word `masking.crowded` lists.
12. Register every library file used (the engine lists them in `cues.json`): `cog asset add <path> --episode <id> --kind <sfx|bgm> --origin <cc0_library|royalty_free_library|code> --licence "<licence and source URL>"`.
   - **Placement rules (automatic):** one SFX per plan event; `steps` and `hammer` repeat across `until` with round-robin files; `swell` is the bed's energy, never an SFX; every ambience change is a J-cut (0.5 s lead, old bed carries 0.8 s past the cut).
   - **Music on bar lines:** `bar_cut_plan` speeds the track by at most ±4 % so the reveal (the plan's `swell` event, or `--reveal`) is a downbeat and the cut-in and cut-out sit on bar lines; if no factor fits, the music starts on the first downbeat after the lead-in with no stretch; short tracks loop by whole bars. The plan is written to `mix_report.json` under `score.bar_cut`.
13. `cog stage finish <id> 5`. It validates the lock hash, `mix.wav`, `voice_timeline.json`, `captions.srt`, the `voice_generations` row and the audio asset rows.

## Wordless pieces

If the episode option `wordless` is set, skip 5a and 5b. Build with no voice (the mixer switches to the wordless balance). Validation then needs only the mix and its asset rows.

## Done when

- `cog validate <id> 5` passes;
- the mix report shows `"pass": true` for the master, `stereo` and `masking`, and `"stand_in_voice": false`;
- the voice was generated once (plus at most a documented corrective pass the owner asked for);
- the alignment exists and the retimed plan passes `plan_check`.
