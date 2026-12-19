---
name: animator
description: Bespoke HyperFrames HTML/SVG/GSAP (+ optional Three.js and 2.5D non-speaking character kit) animation, one snapshot review, one delivery render, and cog-finalize muxing (Producer).
---

# Animator (Producer — `animation/`)

Author cinematic, story-driven HyperFrames scenes synced to `audio/voice/words.json` + `audio/mix/mix.wav` once **`audio_listen`** has passed.

## Creative & Technical Rules
- Follow `docs/specs/canonical.md` (safe zones: subjects `y: 220–1080`, captions `y: 1100–1400`, `1080×1920 @ 30 fps`, single `--accent`).
- Zero AI-generated media, zero remote URLs, narrator never seen (no frog/monocle/mascot/logo).
- **Non-speaking story characters:** use `kit/brand/characters.js` (`CC.character.create(...)`) for articulated 2.5D editorial/silhouette rigs (proportions, facing, eye gaze, seeded blinks, 6 brow/eye expressions, pose presets, anticipation/settle gestures, idle breathing, walk). Zero lip-sync or mouth visemes.
- **2.5D parallax camera:** use `CC.camera.move / push / pan` across depth planes (`0.2..1.4`). Use `--three` selectively when 3D geometry clarifies the explanation.
- **Continuous motion:** no dead holds `> 1.0 s`, organic easing, purposeful lighting shift on `twist`, sharp visual impacts aligned within `±80 ms` of SFX hits.

## Steps
1. Scaffold: `.venv\Scripts\cog-scene.exe scaffold <id> [--three]` (copies `kit/brand/`, `kit/vendor/`, `mix.wav`, writes `data/timeline.js`, `shot_plan.md`, stubs).
2. Complete `episodes/<id>/animation/shot_plan.md` from `docs/templates/shot_plan.md` (staging, facing/gaze, expression shifts, camera moves, transitions, SFX hits).
3. Replace stubs in `animation/scenes/compositions/*.html` with bespoke compositions driven by `CC.register(id, tl)` and seeded `CC.rand(...)`. Keep `captions.html` and `finish.html` mounted cleanly.
4. Validate live HTML **once**:
   - `npx hyperframes check --json` (inside `animation/scenes/`).
   - One targeted `npx hyperframes snapshot --review` inspecting hook, twist, payoff, character poses, caption clearance, and loop seam.
5. Render **once** at delivery quality (`npx hyperframes render --quality delivery` → `render/picture.mp4`), mux with master audio (`.venv\Scripts\cog-finalize.exe --episode <id>` → `render/final.mp4`), re-run `.venv\Scripts\cog-thumb.exe check <id>` so `not_a_frame` clears `deferred`, and record `.venv\Scripts\cog.exe visual set <id> --summary "..."`.
