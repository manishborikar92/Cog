# The director engine (v5, phase 1b)

The director engine compiles an episode's `04_script/scene_plan.json` into a HyperFrames project. Nothing in the project is written by hand for one episode: the plan holds every position, camera key and time, and the library holds every way of drawing them. If the picture is wrong, fix the plan, or fix the library so that every later Short gains too.

```powershell
node render\v5\director\direct.mjs build  episodes\<id> [--res 540x960] [--slate "ANIMATIC r3 · STAND-IN VOICE"] [--no-sound] [--out DIR] [--force]
node render\v5\director\direct.mjs probe  episodes\<id> [--at t1,t2,...]
node render\v5\director\direct.mjs snap   episodes\<id> --at t1,t2,... [--dir DIR]
node render\v5\director\direct.mjs render episodes\<id> --name animatic_r3 [--quality draft]
node render\v5\director\direct.mjs log    episodes\<id> [--name animatic_r3]
```

- **`build`** checks the plan against the library: cast members, acting presets, expressions, word references, set piece types, VFX types and transitions. It then runs `plan_check`; a FAIL stops the build unless you pass `--force`. Next it writes the project to `episodes/<id>/04b_animatic/project/`, which is generated and gitignored. That project holds `index.html`, `hyperframes.json`, `kit/` (the library, Three.js r0.187, GSAP, the Three.js add-ons it imports, and the Kenney models the set uses), `kit/plan_data.js` and `KIT.json`, a digest of the kit. Last, it runs `tools/temp_sound.py`, which writes `assets/temp_mix.wav`. Pass `--no-sound` to skip that step and keep the mix that is already there.
- **`probe`** runs without a browser. For every camera landing, at the landing and at the end of the hold, it reports where each visible character falls in the frame: the x of the head, head top to chin, feet, and face height as a share of frame height. The head top includes the hat's crown; face size is skull to chin. It flags `FACE-IN-CAPTION-BAND` (face centre between 0.64 and 0.78 H), `HEAD-UNDER-TEXT` (the head under an on-screen text chip), `HEAD-CUT` and `EDGE`. Compose camera keys with it against the real heights of the cast.
- **`snap`** takes `hf snapshot` stills at the given times from the built project and lays them out as a 6-column `sheet.png` in `.build/director/<id>/snap/`.
- **`render`** makes the draft render at 30 fps into `04b_animatic/<name>.mp4`. It refuses a name that already exists, because renders are never overwritten. It then runs the motion gate (`cog-motion`) into `motion.json` for `--name animatic`, or into `motion_<n>.json` for `animatic_<n>`, and writes the acting log. It exits 1 when the gate fails.
- **`log`** writes the per-frame acting log, `04b_animatic/acting_log_<name>.jsonl`, and its summary `_summary.json`. The summary reports faults, the largest slide of a planted foot, steps, blinks, views, accents, presets, lip sync (the closed-mouth runs on m, b and p) and the mouth lead of each line in frames.

## Modules

| File | Pure (Node and browser) | What it does |
| --- | --- | --- |
| `direct.mjs` | Node | The one command: compile, kit sync, `index.html`, probe, snap, render, log |
| `timeline.js` | yes | The world-state timeline: `stateAt(events, present, t)` for enter/exit events, `popScale` (0 → 115% → 100%), `heightOffset` (drop with bounce, sink, rise), `todBlend` for light states |
| `camera.js` | yes | One path per scene from the plan's keys: landings with holds and creep, pass keys, quintic Hermite segments, the creep top-up (6% of frame width a second), `exact` for the loop seam, transitions, `projectPoint` |
| `performances.js` | yes | Blocking and acting to cast performances: walks with the speed solved so they land on time, standing segments to places and turns, elevation, visibility windows, props (`rest: "at_grab"`, `at: "ground"`) |
| `stage.js` | browser | Renderer, sky dome, hemisphere and key light with soft shadows, the light states (dawn, day, golden, dusk, night), post (bokeh, bloom, grain and vignette), dissolve overlay and wipe |
| `sets/pieces.js` | browser | Set pieces by type, fixed coordinates from the plan, practical lights that glow themselves |
| `vfx.js` | browser | The cloud band (races in lapses, runs back in rewinds), `dust_motes`, `dust_burst`, `rain` |
| `main.js` | browser | The page: `renderAt(t)` on every `hf-seek`, the cast as lit cards through `render/v5/cast/character.js`, prop lights, temp captions, on-screen text, projected labels, the slate |
| `tools/full_sound.py` | Python | Full sound for a render (phase 1c): `cogandcode.audio.library` places one SFX per plan event, ambience with J-cuts and one music track cut on bar lines (reveal on a downbeat) from `assets/audio/index.json`, falling back to the procedural kit where the library has no match. Writes `04b_animatic/sound_<name>/` (`mix.wav`, `cues.json`, `mix_report.json`). Flags: `--library DIR`, `--reveal T`, `--project DIR`. |
| `tools/temp_sound.py` | Python | Temp mix: the stand-in voice (joined from the beat WAVs when `standin.wav` is missing), a music bed ducked 8 dB, ambience with J-cuts, stake knocks and the plan's SFX |
| `tools/standin_voice.ps1` | PowerShell | One beat of the free local stand-in voice (SAPI), with its word timings |
| `kits/kenney/city-kit-suburban/` | asset | Kenney City Kit (Suburban), CC0 (see its `License.txt`) |

## The plan (`"engine": "director/1"`)

The plan keeps the v4 fields that `plan_check` reads (`scenes`, `camera`, `blocking`, `world`, `sound`) and adds the fields below. Positions are in metres, with +x east and +z north. A ground position is `[x, z]`. Times are film seconds, or a word reference such as `"B05:worthless"` (or `"B05:the#2"` for the second time that word is said in the beat), resolved from the word clock that `words` names.

- **`set`**: `{ id, shadow_centre: [x, z], pieces: [...] }`. Each piece is `{ id, type, ..., events?, present? }`. An event is `{ t0, t1, do: "enter" | "exit", how }`, where `how` is one of `drop`, `rise`, `sink`, `scale`, `grow`, `retract`, `fade`, `build` or `unbuild`. `present` gives the state before the first event. The types are:
  - `ground` (`color`, `texture`: grass, dirt or gravel);
  - `flat` (`rect: [x0, x1, z0, z1]`, `color`, `texture`) and `lawn` (`poly: [[x, z], ...]`);
  - `road` (`path: [[x, z], ...]`, `width`; it grows along its length and can fade);
  - `kenney` (`kit`, `height`, `items: [{ model, at, ry }]`);
  - `house_victorian` (`at`; it builds and un-builds through studs and a clipping plane);
  - `rail_fence`;
  - `stake_line` (`items: [{ at, drop? }]`, where each item has its own drop time);
  - `dash_line`;
  - `band` (with pulses, and an `opacity` override per event);
  - `lantern_post` (`items: [{ at }]`, lit by the light state's `lamp`).
- **`cast`**: maps each role to a cast member in `render/v5/cast/cast/`, either `"carpenter"` or `{ cast: "carpenter", vary: { ... } }`. A `vary` is deep-merged into the cast member, and `null` removes a part (for example `"apron": null`).
- **`blocking`**: for each role, a list of segments. A moving segment is `{ t0, t1, from, to, style: "stroll" | "march" | "hurry" | ... }`. A standing segment is `{ t0, t1, at, face: [x, z] | "camera", turn?, y? }`. Joined moving segments become one walk. A standing segment after a gap is an entrance. A change in facing becomes a turn. `y` raises the character (a porch, for example).
- **`acting`**: for each role:
  - `expr: [[t, expression, blend?], ...]`. A word reference here leads the word by 0.15 s.
  - `clips: [{ t, lead?, preset, opts }]`. Presets come from `render/v5/cast/acting/presets.js`. A word reference leads by `lead`, or 0.25 s if none is given.
  - `props: [{ id, kind, hand? | rest, show: [t0, t1], lit?: [t0, t1], events: [{ t, hold: "R" | "L" } | { t, at: "ground" | [x, y, z] }] }]`.
  - `gaze`, `energy`.
- **`lines`**: `[{ who, beat }]`. The role speaks that beat, with lip sync from the word clock.
- **`world`**: keeps `tod`, the light-state keys `[{ t, state }]`. `ost` (on-screen text chips) and `tags` (labels projected from a world point `at`) are drawn by the engine.
- **`light_states`**: optional overrides of the built-in states. Use `{ name: { base: "night", ...fields } }` for a new state.
- **`vfx`**: `[{ type, t0, t1, ... }]`.
- **`scenes[].transition_in`**: `start`, `cut_on_action` (a switch of path) or another cut type, `dissolve` (7 frames), `wipe` (a foreground trunk), or `push_through` (a 2-frame texture). Only the allowed list compiles.

## Rules the engine keeps

- The scene is a pure function of time. Bones are reset to rest every frame, randomness is seeded, and there are no timers, `Date.now()` or network fetches. Snapshots seek at random but renders play in order, so acting is checked on frames from a real render.
- A camera speed measured by the motion gate comes out at about half its nominal value, so holds keep a creep top-up of 6% of frame width a second. `exact: true` is only for the loop seam.
- Feet stay planted. A walk ends facing along its path, and a stand that faces elsewhere turns on the spot after it. A walk that starts from a stand facing elsewhere is preceded by a turn into the walk. (The body-only `endYaw` of `walk.js` twists the stance, so the engine does not use it.) The acting log measures the slide of planted feet; the pilot's is at most 1 mm.
- m, b and p close the lips for at least 2 frames, and the closure wins over the next sound (`face.js`).
- Bloom catches only what is brighter than white (threshold 1.1): lanterns and their halos, never the eye whites of a lit card.
- Practical lights glow themselves. A light carried by a character stands in front of the flat card, never inside it, so it washes the figure instead of burning a hot spot.
- Only code-drawn shapes and assets with a recorded licence are used: the cast library is code, and the Kenney kit is CC0.

## Known limits (phase 1b)

- `dissolve`, `wipe` and `push_through` are implemented but the pilot does not use them. Their first use needs a snapshot check.
- When a role leaves the frame, a prop resting on it keeps its last position.
- The probe measures the cast only, not set pieces that cover them.
- A fast walk up onto raised ground (2 m/s up the pilot's porch step) leaves a leg up to 2.4 cm short for a few frames. The solver straightens the leg; nothing shows on screen.
