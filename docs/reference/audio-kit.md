# `cogandcode.audio`: procedural sound reference (PowerShell)

`src/cogandcode/audio/` makes every non-voice sound in a Short: sound effects, background music, the Cog motif and the mastered mix. It is numpy/scipy plus ffmpeg, seeded and deterministic. It uses no samples, no AI and no credits. **Claude Code only** (stage 5); the rules are in [asset policy](../standards/asset-policy.md).

```powershell
.venv\Scripts\python.exe -m cogandcode.audio.build scaffold <episode_id>                  # draft 05_audio\cues.json
.venv\Scripts\python.exe -m cogandcode.audio.build render <episode_id> [--stand-in-voice] [--no-register]
.venv\Scripts\python.exe -m cogandcode.audio.listening list                               # SFX registry
.venv\Scripts\python.exe -m cogandcode.audio.listening render                             # audition pack (.build/audio/listening)
.venv\Scripts\python.exe -m cogandcode.audio.mixer --bgm b.wav [--voice v.wav] [--sfx s.wav] --out mix.wav [--report r.json]
```

## Modules

| Module | What it holds |
| --- | --- |
| `dsp.py` | 48 kHz primitives: filters, envelopes, detuned saws, Karplus-Strong plucks, FM bells, a procedural noise-IR reverb, the stereo `Bus`, and WAV read/write |
| `sfx.py` | `REGISTRY` of 38 generators in 6 families. Every one takes `seed`, `pitch` (×1.0), `intensity` (0–1) and, where it applies, `dur` (s). `render(name, seed, **params)` returns a peak-normalised mono clip. |
| `identity.py` | The Cog motif (four rising notes, brass FM plus a cyan shimmer) and the `reveal_hit` used with the gear-iris |
| `bgm.py` | The music engine and its 5 presets (below). Beat energy drives filters and layers, so changes land on story beats. |
| `standin.py` | Procedural formant babble with a voice's spectrum and rhythm but no words. For animatics and tests only, never delivered. |
| `mixer.py` | The ffmpeg mix and master: voice chain, BGM ducked by a sidechain keyed on the voice, an SFX bus limiter, then an oversampled limiter loop and a linear trim |
| `build.py` | The episode build: storyboard + `cues.json` (+ `voice.wav`) → SFX track, BGM and stems, mix, report, asset rows |
| `listening.py` | The registry listing and the listening pack |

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

## BGM presets

| Preset | Style family | Key, tempo | Character |
| --- | --- | --- | --- |
| `diorama_night` | illustrated-diorama | A minor, 84 BPM | warm plucked arpeggio, soft drums |
| `blueprint_pulse` | blueprint-cutaway | D minor, 100 BPM | escapement ticks, driving eighth-note bass |
| `editorial_tick` | editorial-paper | C major, 92 BPM | pizzicato plucks, wood knocks |
| `microworld_bounce` | micro-world | G major, 108 BPM | bloops, bouncing bass |
| `interface_glide` | live-interface | E minor, 96 BPM | soft digital blips, tight drums |

Each render returns the stems `pad`, `bass`, `pulse`, `perc` and `motif`, plus `mix`. The Cog motif lands 0.9 s before the end unless `motif_at` says otherwise.

## The episode build

### Inputs

| File | Role |
| --- | --- |
| `04_script/storyboard.json` | Beats, arcs and planned durations |
| `05_audio/voice/voice_timeline.json` | When present, its `beats` windows replace the planned timing (the real voice clock) |
| `05_audio/voice/voice.wav` | The voice stem from `elevenlabs_cli.py cast`. Absent for a wordless piece. |
| `05_audio/cues.json` | The cue sheet, written by the audio producer |

### `cues.json`

```json
{
 "bgm": {"preset": "blueprint_pulse", "sections": "auto", "motif_at": null, "seed": 2},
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
- `"sections": "auto"` sets BGM energy per beat from its arc (hook 0.6, stakes 0.45, obstacle 0.35, twist 0.85, payoff 0.7, loop 0.5). A list of `{"start", "energy"}` overrides it.
- `scaffold` writes a draft: the preset from the first beat's `family_hint`, a `reveal_hit` on the first twist, and one cue per storyboard SFX note. A note that is already a registry name (for example `latch_click`) keeps it; anything else becomes `TODO`. A beat's cues are spread evenly across it as a starting point, so tune the offsets to the picture. `render` refuses to run while any `TODO` is left.

### Outputs (WAVs are gitignored)

| File | Contents |
| --- | --- |
| `05_audio/sfx/sfx.wav` | The placed SFX track |
| `05_audio/bgm/bgm.wav`, `bgm/stems/*.wav` | The music and its five stems |
| `05_audio/mix/mix.wav` | The master: 48 kHz stereo, −14 LUFS, ≤ −1 dBTP |
| `05_audio/mix/mix_report.json` | Levels, measured loudness and true peak, ducking depth, BGM sections, and `stand_in_voice` |
| `05_audio/voice/standin.wav` | Only with `--stand-in-voice` |

Unless `--stand-in-voice` or `--no-register` is given, `render` registers `sfx.wav`, `bgm.wav` and `mix.wav` with `cog asset add --origin code`.

## Mixer targets

| Measure | Target | Notes |
| --- | --- | --- |
| Integrated loudness | −14 LUFS | The mixer aims for ±0.5; QA accepts ±1 |
| True peak | ≤ −1 dBTP | Measured on the master |
| Ducking under the voice | ≥ 8 dB | About 10.5 dB as tuned (`DUCK` in `mixer.py`) |
| Pre-master balance | voice 0, BGM −9, SFX −5 dB | Wordless: BGM −2, SFX −3 dB |

Between closely spaced lines the music only partly recovers (the sidechain release is 380 ms), so the report's `between_lines_db` is often 5–8 dB in dense narration. That is expected.

## Tests

- `tests/unit/test_audio_mixer.py`: determinism, registry size, every SFX audible, a voiced mix on target, and a wordless mix passing.
- `tests/unit/test_cast_offline.py`: `cast` segmenting, the dry run, voice assembly and beat windows, at 0 credits.
