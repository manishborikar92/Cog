# `cogandcode.audio`: procedural sound reference (PowerShell)

`src/cogandcode/audio/` (`cog-audio`, `cog-align`) builds every non-voice sound in a Short and verifies English speech alignment: ElevenLabs native `with-timestamps` + local `faster-whisper` `base.en` transcript check, licensed CC0/royalty-free sound libraries, procedural SFX/BGM/motif synthesis, tempo-stretched bar cuts, J-cut ambience, and the mastered mix. **Claude only**; rules live in [asset policy](../standards/asset-policy.md).

```powershell
.venv\Scripts\cog-align.exe <episode_id> [--json]                                         # verify & emit audio\voice\words.json + captions.srt
.venv\Scripts\cog-audio.exe scaffold <episode_id> [--force]                                # draft audio\cues.json
.venv\Scripts\cog-audio.exe render <episode_id> [--no-register]
.venv\Scripts\python.exe -m cogandcode.audio.bgm options                                  # what a score spec accepts
.venv\Scripts\python.exe -m cogandcode.audio.bgm examples                                 # worked example scores
.venv\Scripts\python.exe -m cogandcode.audio.bgm example <name>                           # print one as JSON
.venv\Scripts\python.exe -m cogandcode.audio.bgm check episodes\<folder>\audio\cues.json  # validate score & chords
.venv\Scripts\python.exe -m cogandcode.audio.listening list                               # SFX registry
.venv\Scripts\python.exe -m cogandcode.audio.listening render                             # audition pack (.build/audio/listening)
.venv\Scripts\python.exe -m cogandcode.audio.mixer --bgm b.wav [--voice v.wav] [--sfx s.wav] --out mix.wav [--report r.json]
.venv\Scripts\python.exe -m cogandcode.audio.masking <episode_id>                         # per-word SFX masking check
```

## Modules

| Module | What it holds |
| --- | --- |
| `align.py` | `cog-align`: ElevenLabs primary timing + local `faster-whisper` `base.en` check vs `script.md`; rejects empty norm & non-English scripts; emits `audio/voice/words.json` + `captions.srt` |
| `pacing.py` | Opens the narration's pauses after the take (beat, turn, sentence, ellipsis, `[pause N]` targets) with the take's own room tone, shifts every timing file, keeps `*.raw.*` originals, writes `voice/pacing_report.json`; never stretches the voice |
| `delivery.py` | Measured delivery check: pitch movement, pauses, phrasing, dynamics and, with the script, words per minute and beat/sentence pauses; writes `voice/delivery_report.json` |
| `dsp.py` | 48 kHz primitives: filters, envelopes, detuned saws, Karplus-Strong plucks, FM bells, seeded reverb, stereo `Bus`, WAV I/O |
| `sfx.py` | `REGISTRY` of 38 generators across 6 families. Deterministic `render(name, seed, **params)` mono clips |
| `library.py` | Indexed licensed CC0/royalty-free SFX & music packs (`assets/audio/index.json`), `ambience_cues` (J-cuts), `bar_cut_plan` |
| `identity.py` | The channel motif (`cog_motif`) and `reveal_hit` |
| `bgm.py` | Procedural score synthesizer driven by `audio/cues.json`; beat energy drives filters and layers |
| `mixer.py` | FFmpeg mix & master: voice chain, stereo width bed stage, voice-keyed sidechain ducking, `-14 LUFS` limiter, AAC probe |
| `masking.py` | Per-word speech & consonant SNR check read by both `cog-audio render` and `cog-qa` |
| `build.py` | `cog-audio`: integrates storyboard, `words.json`, `cues.json`, procedural & library SFX/ambience/music into stems + `mix.wav` |
| `listening.py` | Registry listing & audition generator |

## SFX families

| Family | Generators |
| --- | --- |
| mechanical | metal_click, latch_click, gear_ratchet, spring_snap, latch_slide, motor_whir, creak, clock_tick, valve_hiss, piston_thunk |
| ui | ui_pop, ui_click, ui_toggle, ui_swipe, notify_chime, typing |
| transition | whoosh, whoosh_fall, riser, swell, downer |
| impact | thud, boom_soft, glass_tink, wood_knock |
| nature | liquid_rush, gurgle_fill, drip, wind_bed, rain_bed, rustle, room_tone |
| digital | data_blip, data_stream, scan_sweep, glitch, confirm_beep, error_buzz |
| identity | reveal_hit, cog_motif (through `sfx.render` as well) |

The same name, seed and parameters always give the same samples. To vary a repeated sound, change the seed.

## The BGM score

Every episode gets its own music. The audio producer designs a **score spec** (or selects a sidecar-verified CC0 track via `"file"`) from `story/direction.md` and writes it to `audio/cues.json` as `"bgm"`. `cog-audio render` refuses a score that still has a `TODO`, un-sidecared files, or an old `"preset"` name.

```json
"bgm": {
 "brief": "a held breath that breaks into clockwork",
 "key": "F#", "mode": "dorian", "tempo": 92,
 "progression": ["i", "IV", {"chord": "i", "bars": 2}, "VII", "IV", "v", "i"],
 "instruments": {"pad": "saw", "bass": "eighths", "pulse": "ticks", "drums": "none"},
 "colour": {"brightness": 0.3, "reverb": 2.6},
 "sections": "auto", "motif_at": null, "seed": 4
}
```

| Field | Accepts | Notes |
| --- | --- | --- |
| `key` | A note name: `A`, `F#`, `Bb`, or with an octave, `Eb3` | Without an octave the tonic sits between D3 and C#4. The channel motif follows this key. |
| `mode` | `major`, `minor`, `dorian`, `phrygian`, `lydian`, `mixolydian`, `harmonic_minor` | It decides what the numerals in `progression` mean |
| `tempo` | BPM, 50 to 180 | |
| `progression` | One chord per bar, looped | A chord name (`Am`, `F#m7`, `Bbmaj7`, `Dsus4`) or a numeral of the mode (`i`, `iv`, `VI`, `bVII`, `V7`, `vii°`). Numerals count degrees of the spec's own mode, so in A minor `VI` is F (write `VI`, not `bVI`: a `b` or `#` shifts the mode's own degree, so `bVI` in A minor is E). Upper case is major, lower case minor. If in doubt, use chord names; `bgm check` prints the chords it resolved. `{"chord": "F", "octave": -1, "bars": 2}` revoices a chord an octave down, holds it, or both. Qualities: major, `m`, `dim`, `aug`, `sus2`, `sus4`, `7`, `maj7`, `m7`, `m7b5`, `dim7`. |
| `instruments.pad` | `saw`, `none` | A detuned-saw chord pad; energy opens its low-pass |
| `instruments.bass` | `roots`, `eighths`, `bounce`, `none` | Chord roots two octaves down. `eighths` and `bounce` drop out below energy 0.2. |
| `instruments.pulse` | `arp`, `ticks`, `pizz`, `bloops`, `blips`, `none` | A plucked arpeggio, escapement ticks, low pizzicato, pitched UI pops, or soft sine blips |
| `instruments.drums` | `soft`, `tight`, `knock`, `none` | A round or short kick with a shaker, or wood knocks on the off-beats |
| `colour.brightness` | 0 to 1 | How far energy opens the pad's filter |
| `colour.reverb` | 0.3 to 4 s | The pad's reverb decay; the pulse gets 0.8 of it |
| `sections` | `"auto"` or `[{"start", "energy"}]` | See [`cues.json`](#cuesjson) |
| `motif_at` | Seconds, or `null` | `null` puts the channel motif 0.9 s before the end. `"motif": false` drops it. |
| `seed`, `brief`, `note` | Optional | A variation seed, and free text on what the score is for |

Each render returns the stems `pad`, `bass`, `pulse`, `perc` and `motif`, plus `mix` and `meta`. `meta` records the key, tempo, resolved chord names, instruments and colour, and `build render` copies it into the mix report.

### Worked examples

`bgm.EXAMPLES` holds the five moods the channel started with, written as score specs. Study them and audition them in the listening pack. Never reuse one as the episode's score, because that is the house sound this design removes.

| Example | Key, tempo | Progression | Instruments (pad, bass, pulse, drums) | Brightness, reverb | Brief |
| --- | --- | --- | --- | --- | --- |
| `diorama_night` | A minor, 84 | `Am F C G` | saw, roots, arp, soft | 0.45, 2.2 s | warm, curious, storybook night |
| `blueprint_pulse` | D minor, 100 | `i VI III VII` (Dm Bb F C) | saw, eighths, ticks, tight | 0.6, 1.4 s | precise, driving, engineered |
| `editorial_tick` | C major, 92 | `C Am F(octave −1) G` | saw, roots, pizz, knock | 0.35, 1.6 s | wry, clockwork, documentary |
| `microworld_bounce` | G major, 108 | `I vi IV(octave −1) V` (G Em C D) | saw, bounce, bloops, soft | 0.5, 1.2 s | playful, bouncy, alive |
| `interface_glide` | E minor, 96 | `Em C G(octave −1) D` | saw, roots, blips, tight | 0.55, 1.8 s | smooth, digital, confident |

They show the levers: tempo and the pulse layer set the motion, the mode and progression set the emotional colour, brightness and reverb set the space. To design a score, start from the direction's feeling and pick each field for a reason. Write that reason in `brief`.

## The episode build

### Inputs

| File | Role |
| --- | --- |
| `story/storyboard.json` | Beats, arcs and auto-generated planned durations |
| `audio/voice/words.json` | Aligned word timestamps and beat windows from `cog-align` (fallback `voice_timeline.json`) |
| `audio/voice/voice.wav` | Single-narrator voice stem from `cog-voice generate`. Absent for a wordless piece. |
| `audio/cues.json` | The cue sheet, written by the audio producer |

### `cues.json`

```json
{
 "bgm": {"brief": "...", "key": "F#", "mode": "dorian", "tempo": 92, "progression": ["i", "IV", "VII", "i"],
         "instruments": {"pad": "saw", "bass": "eighths", "pulse": "ticks", "drums": "none"},
         "colour": {"brightness": 0.3, "reverb": 2.6}, "sections": "auto", "motif_at": null, "seed": 2},
 "sfx": [
  {"name": "latch_click", "beat": "B02", "offset": 3.9, "gain_db": -4, "note": "crisp latch click"},
  {"name": "reveal_hit", "beat": "B04", "offset": 0.0, "gain_db": -3},
  {"name": "whoosh", "t": 13.7, "gain_db": -9, "pan": -0.3, "params": {"dur": 0.8}, "seed": 5}
 ]
}
```

- A cue is placed with `t` (absolute seconds) or `beat` + `offset` (seconds into that beat).
- For `reveal_hit`, the time is the **impact**; the swell starts 0.35 s earlier.
- `gain_db` defaults to −6, `pan` to 0 (−1 left … 1 right), `seed` to the cue's index.
- `"sections": "auto"` sets BGM energy per beat from its arc (`hook 0.65`, `stakes 0.45`, `obstacle 0.35`, `twist 0.85`, `payoff 0.72`, `loop 0.5`). A list of `{"start", "energy"}` overrides it.
- `scaffold` writes a draft: a BGM score skeleton whose every creative field is `TODO`, a `reveal_hit` on the first twist, and one cue per storyboard SFX note. A note that is already a registry name (for example `latch_click`) keeps it; anything else becomes `TODO`. A beat's cues are spread evenly across it as a starting point, so tune the offsets to the picture. `scaffold` will not overwrite an existing `cues.json` without `--force`.
- `render` refuses to run while any `TODO` is left in the SFX names or the score, when the score is invalid (it lists every problem), or when `"bgm"` still names a `"preset"`.

### Outputs (WAVs are gitignored)

| File | Contents |
| --- | --- |
| `audio/sfx/sfx.wav` | The placed SFX track |
| `audio/bgm/bgm.wav`, `bgm/stems/*.wav` | The music and stems |
| `audio/mix/mix.wav` | The master: 48 kHz stereo, −14 LUFS, ≤ −1 dBTP |
| `audio/mix/stems/voice.wav`, `sfx.wav` | Pre-master voice and SFX stems at mix level for per-word masking checks |
| `audio/mix/mix_report.json` | Master loudness/TP, ducking depth, `stereo` AAC probe, `masking` results, BGM metadata, and `library_assets` |

Unless `--no-register` is given, `render` registers `sfx.wav`, `bgm.wav`, and `mix.wav` with provenance matching actual sources (library origin/licence when library clips/tracks are used, else `code`).

`render` exits non-zero when any of the three checks fails: the master targets, the stereo AAC probe (`stereo.pass`) or the masking check (`masking.pass`). It prints each masked word (`MASKED B03 13.24-13.90 s 'shatters.' …`) and each crowded one.

## Mixer targets

| Measure | Target | Notes |
| --- | --- | --- |
| Integrated loudness | −14 LUFS | The mixer aims for ±0.5; QA accepts ±1 |
| True peak | ≤ −1 dBTP | Measured on the master |
| Ducking under the voice | ≥ 8 dB | About 10.5 dB as tuned (`DUCK` in `mixer.py`) |
| Pre-master balance | voice 0, BGM −9, SFX −5 dB | Wordless: BGM −2, SFX −3 dB |

| Bed width | ≥ −6 dB side/mid per bed | Added only where a bed is narrower (`WIDTH_TARGET_DB`), gain ≤ 0.8 |
| AAC probe | ≥ 340 kbps (aims for 352) | `stereo.aac_probe_kbps`: the master encoded like `cog-finalize` (AAC-LC 384k) |
| Per-word masking | no word `masked` | `masking`: speech-band SNR < 0 dB with consonants < +6 dB is masked (major); < +4 dB is crowded (minor) |

Between closely spaced lines the music only partly recovers (the sidechain release is 380 ms), so the report's `between_lines_db` is often 5–8 dB in dense narration. That is expected.

### Stereo width and the AAC floor

A near-mono master is cheap for the AAC encoder to code, so at 384k it can come in under the export spec's 340 kbps floor (Short #1's first delivery encode: 325 kbps). The mixer prevents it:

- **Width stage (beds only, never the voice).** A seeded velvet-noise decorrelation (25 ms) of the bed's mid above 300 Hz is added to its side, just enough to bring that bed to −6 dB side/mid. L+R is untouched, so the mono fold-down is bit-identical and the low end stays mono. A bed that is already wide gets nothing.
- **Mid-side ducking.** The BGM's added width is a separate pure-side stream that ducks gently (ratio 1.6) while the bed itself ducks the usual ~10 dB, so the centre stays clear for the voice and phones that play in mono hear exactly the old mix.
- **AAC probe.** Every master is encoded like `cog-finalize` and its bitrate measured. Under 352 kbps the mix re-runs 3 dB wider, then with the added width unducked (at most three passes). `stereo` in the report holds the per-bed gain and side/mid before and after, the master's side/mid, L/R correlation and mono fold-down level, the probe bitrate of each pass and `pass` (≥ 340 kbps).
- **Reproducible.** ffmpeg 7's `sidechaincompress` dropped a random number of the bed's last frames (its output length depended on which input's end the scheduler saw first), so the same mix could probe ±10 kbps apart. Both of its inputs are now padded and the output trimmed to the bed's length, so the same inputs give a byte-identical master.

### Per-word masking

`masking.py` checks every word in `words.json` (fallback `voice_timeline.json`) against the SFX under it, on the mix-level stems in `audio/mix/stems/` (without them, it runs `voice.wav` and `sfx.wav` through the mixer's chains). Words with no audible SFX under them are skipped. A masked word fails `cog-audio render`: move the cue off the word, trim it, or pan it cleanly.

## Tests

- `tests/unit/test_audio_mixer.py`: determinism, registry size, every SFX audible, a voiced mix on target, and a wordless mix passing.
- `tests/unit/test_audio_width.py`: the width stage keeps the mono fold-down identical and is deterministic, leaves wide beds alone, and a mix of mono beds under dense narration still clears the 340 kbps AAC floor.
- `tests/unit/test_audio_masking.py`: an SFX on a word is caught as masked, a quiet one is clear, words with no SFX are skipped, and the voice timeline is read.
- `tests/unit/test_audio_bgm.py`: every example renders deterministically, numerals and chord names agree, each spec field changes the music, bad or `TODO` scores and preset names are refused, and `scaffold` writes a score skeleton.
- `tests/unit/test_redesign_contracts.py`: single-narrator `generate --dry-run`, `CHARACTER:` rejection, `wordless` detection, `align.py` empty-norm/non-English rejection, single-video-reviewer contract, hardened permissions, and `characters.js` checks.
