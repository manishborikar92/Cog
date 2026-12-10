---
name: audio-producer
description: "Stage 5 of a Cog & Code Short (Claude Code only): voice through cog-voice cast after the script lock, procedural SFX and BGM from cogandcode.audio, and the master mix. Use when an episode is at stage 5."
---

# Audio producer (stage 5)

**Runner:** Claude Code only. Never hand this stage to Antigravity. **Reads:** `04_script/script.md`, `storyboard.json` and `direction.md` (the creative direction the score is designed from), `03_research/` for pronunciations, the active narrator (`cog voice list`), [asset policy](../../../docs/standards/asset-policy.md), the [elevenlabs reference](../../../docs/reference/elevenlabs-cli.md) and the [audio reference](../../../docs/reference/audio-kit.md). **Writes:** `05_audio/` only, and the database only through `cog`.

`cog` means `.venv\Scripts\cog.exe`. `el` means `.venv\Scripts\cog-voice.exe`.

Read `AGENTS.md` first; its hard rules apply. **Zero-AI media:** ElevenLabs is for spoken voice only. Every SFX, music bed, riser and sting comes from `cogandcode.audio` (or a registered CC0 stem in `assets/audio/cc0/`). Never invoke the `media-use` or `style-sampling` skills.

## Steps

1. `cog stage start <id> 5 --runner claude`. This refuses to start unless `script_lock` has passed; `stage finish` re-checks that `script.md` still matches the locked hash.
2. **Model check.** Run `el models list` and read the current ElevenLabs model docs. Confirm the model id, tags and pause syntax still match the script. If they don't, the script needs an edit and a re-lock (back to the Conductor), never a silent change here.
3. **Cast.** Write `05_audio/cast.json`:
   - `NARRATOR` → the active narrator's voice id from `cog voice list`;
   - each `CHARACTER:<Name>` in the script → a library voice (`el voices list`), never a clone or imitation of a real person.
4. **Dry run (0 credits).** `el cast --script episodes\<id>\04_script\script.md --cast episodes\<id>\05_audio\cast.json --out-dir episodes\<id>\05_audio\voice --dry-run`. Fix every missing voice. Check that the segment texts are what should be spoken, and note the credit estimate.
5. **Animatic audio (optional, 0 credits).** When the animator needs sound before the paid run, render with the stand-in voice (step 8 with `--stand-in-voice`). It is never delivered.
6. **Paid gate.** Voice generation spends credits:
   - In **pause** mode, show the owner the segment count, characters and credit estimate, and wait for a clear yes in chat.
   - In **no-review** mode the locked script is the approval; go ahead.
   - Then run the same command without `--dry-run` (add `--yes`). **One run per episode.** Never loop retries.
7. **Five checks** on `voice.wav` and `voice_timeline.json`: quality (no clipping, artefacts or truncation), pronunciation, pacing (the hook lands in 0–2 s; the pauses sit on the reveals), consistency with the narrator's voice, and the drift warning. For a genuine defect, run one corrective pass: `--allow-regenerate --only-lines S00N --reason "<root cause>"`. Then record the run: `cog voice record-generation --episode <id> --voice-db-id <n> --characters <c> --credits <c> --lock-hash <script_lock hash>` and `cog asset add 05_audio/voice/voice.wav --episode <id> --kind voice --origin elevenlabs --licence "ElevenLabs paid plan, commercial use"`.
8. **Cue sheet and build.**
   - `.venv\Scripts\python.exe -m cogandcode.audio.build scaffold <id>`, then replace every `TODO` with a registry name (`.venv\Scripts\python.exe -m cogandcode.audio.listening list`). Place cues on the visual actions the storyboard describes. Vary seeds for repeated sounds.
   - **Design the episode's score.** Fill every `TODO` in `cues.json` → `"bgm"` (key, mode, tempo, progression, instruments, colour) from `04_script/direction.md` and the story's emotional arc. Write in `brief` what the music should feel like and why each choice serves it. `.venv\Scripts\python.exe -m cogandcode.audio.bgm options` lists what each field accepts. The worked examples (`... bgm examples`, the [audio reference](../../../docs/reference/audio-kit.md#the-bgm-score)) show the levers. Never copy one as the score: each Short gets its own music. Keep `"sections": "auto"` unless the story needs a custom energy curve, and point `motif_at` at the loop beat if it is not the last 0.9 s.
   - `.venv\Scripts\python.exe -m cogandcode.audio.bgm check episodes\<folder>\05_audio\cues.json` validates the score and prints the chords it resolved. Check that they are the chords you meant.
   - `.venv\Scripts\python.exe -m cogandcode.audio.build render <id>`. It refuses a cue sheet with any `TODO` or an invalid score, and it exits non-zero if the master misses −14 ±0.5 LUFS or −1 dBTP, if the AAC probe of the master is under 340 kbps (`stereo` in the report; the mixer widens the music and SFX beds itself, never the voice), or if an SFX masks a spoken word (`masking`; it prints each `MASKED` word with its beat and time). Fix a masked word here, before animation: move the cue off the word, trim its `gain_db`, or pan it away from the centre, then render again.
9. **Listen and check the report** (`05_audio/mix/mix_report.json`): the music matches the score's `brief` and the direction, `stand_in_voice` is false, ducking under the voice is ≥ 8 dB, `stereo.pass` and `masking.pass` are true, the reveal hit lands on the gear-iris, and the motif is on the last beat. Listen to every word `masking.crowded` lists; trim the SFX if the word is hard to catch.
10. `cog stage finish <id> 5`. It validates the lock hash, `mix.wav`, `voice_timeline.json`, `captions.srt`, the `voice_generations` row and the audio asset rows.

## Wordless pieces

If the episode option `wordless` is set, skip steps 3–7. Build with no voice (the mixer switches to the wordless balance). Validation then needs only the mix and its asset rows.

## Done when

- `cog validate <id> 5` passes;
- the mix report shows `"pass": true` for the master, `stereo` and `masking`, and `"stand_in_voice": false`;
- the voice was generated once (plus at most a documented corrective pass).
