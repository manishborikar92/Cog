---
name: animator
description: Stage 4 bespoke animation (Claude Producer, parallel with 04_thumbnail): scaffold 04_animation/scenes via cog-scene, author high-craft HTML/SVG/GSAP/Three.js compositions, run one hyperframes check + snapshot visual inspection, render delivery once, and mux final.mp4.
---

# Animator: Stage 4 (`04_animation/`)

Read `02_script/script.md`, `02_script/direction.md`, `03_audio/mix/mix_report.json`, `docs/creative/creative-bible.md`, `docs/creative/camera-and-continuity.md`, and `/hyperframes`. Always check `/hyperframes-registry` or `render/vendor/` (`gsap.min.js`, `three/`) before building complex effects from scratch.

**Zero AI media & strict one-pass rule:** Never generate or import AI images/video/SFX, never leave remote `https://` assets in scene code, and render the full video **once**. Do NOT render an animatic or intermediate `draft.mp4`.

## Workflow

1. **Start Stage 4 & launch parallel Thumbnail:**
   - `.venv\Scripts\cog.exe stage start <id> 4`
   - Run Antigravity once for `04_thumbnail/` (see `thumbnail-designer` skill):
     `.venv\Scripts\cog-agy.exe turn <id> thumbnail-designer`
2. **Scaffold scene workspace from aligned audio:**
   ```powershell
   .venv\Scripts\cog-scene.exe scaffold <id> [--three]
   ```
   This creates `04_animation/scenes/` with:
   - `data/timeline.js` (`window.CC_DATA` synchronized to `03_audio/voice/words.json` & `mix.wav`)
   - `kit/brand/` (`tokens.css`, `finish.css`, `captions.js`, `cc-runtime.js`, licensed fonts)
   - `kit/vendor/gsap.min.js` (and `three/` when `--three`)
   - `assets/audio/mix.wav`, `compositions/captions.html`, `compositions/finish.html`, starter beat compositions, `index.html`, and starter `04_animation/shot_plan.md`.
3. **Plan shots & visual system (`04_animation/shot_plan.md`):**
   Complete camera choreography, staging transitions, colour/lighting shifts (at least 2 mood states carrying the turn), hero focal moments, and SFX visual impacts before authoring HTML scenes.
4. **Author bespoke HyperFrames compositions (`compositions/*.html`):**
   - Treat each Short as original bespoke motion craft (SVG vector illustrations, Three.js lit scenes, interactive diagrams on in-world surfaces, expressive UI/camera choreography)—never boilerplate card swaps.
   - Follow HyperFrames v0.10.23 format strictly (`<template>`, `#root { position: absolute; inset: 0; }`, matching `data-composition-id` + `CC.register("<id>", tl)`, deterministic GSAP `fromTo()` timelines, `CC.rand(...)` instead of `Math.random()`, no CSS `transform` fighting GSAP, no `requestAnimationFrame` loops).
   - Keep `compositions/captions.html` intact (`--cap-*` colours customizable in `ep/look.css`, layout safe zones locked). Keep visual subjects above the caption band (`y < 1080`) and clear of right-edge UI icons.
   - Keep continuous frame motion cleanly alive (no accidental `> 1.0 s` dead holds) and align crisp visual impacts within `±80 ms` of SFX hits in `03_audio/cues.json`.
   - Any external CC0/royalty-free kit assets added under `assets/` must be registered via `cog asset add`.
5. **Pre-render structural check + ONE visual snapshot review:**
   Run inside `episodes/<id>/04_animation/scenes/`:
   ```powershell
   npx --yes hyperframes@0.10.23 check --json
   npx --yes hyperframes@0.10.23 snapshot --review --json
   ```
   Inspect the snapshots visually for layout overlaps, clipped labels, safe-zone collisions, lighting contrast, and alignment, and fix code cleanly before rendering video.
6. **Execute ONE delivery render & finalize `final.mp4`:**
   ```powershell
   npx --yes hyperframes@0.10.23 render --quality delivery --output ../../render/picture.mp4
   .venv\Scripts\cog-finalize.exe --episode <id>
   ```
   `cog-finalize` encodes strict H.264 1080×1920 @ 30 fps (`libx264`, `yuv420p`, `bt709`, `+faststart`, `384k` AAC-LC stereo) into `episodes/<id>/render/final.mp4` and validates export spec.
7. **Register visual metadata & finish Stage 4 (once parallel `04_thumbnail` is complete):**
   ```powershell
   .venv\Scripts\cog.exe visual set <id> --summary "bespoke HyperFrames visual summary, key palette & transitions"
   .venv\Scripts\cog.exe validate <id> 4
   .venv\Scripts\cog.exe stage finish <id> 4
   ```
   If `picture.mp4` or `final.mp4` fails verification unexpectedly, **halt and report** recommended fix before attempting another render.
