---
name: animator
description: "The picture of a Cog & Code Short (pipeline v5), done by the producer. Part A, stage 4c: the 540x960 animatic from scene_plan.json with the free stand-in voice and temp sound, the motion gate, the frame reviewer and the advisory watch, then stage 4 finish and script_lock. Part B, stage 6: the full build on the real voice and mix at 1080x1920 30 fps, polishing the signature move and key acting, one draft, the motion gate and the frame reviewer. Use when an episode is at stage 4c or 6."
---

# Animation (stage 4c and stage 6)

**Runner:** the producer (Claude only; never Antigravity). Load the `hyperframes` and `hyperframes-registry` skills first. `hf` means the pinned CLI: `node %USERPROFILE%\.claude\skills\hyperframes\scripts\plugin-cli.mjs --cli-version 0.10.23` (or `HYPERFRAMES_CLI`).
**Reads:** `04_script/scene_plan.json` (the spine), `direction.md`, `script.md`, `story.md`; the [creative bible](../../../docs/creative/creative-bible.md) §3–5; the [plan of record](../../../docs/proposals/2026-12-12-v5-plan-of-record.md) §3; the [HyperFrames reference](../../../docs/reference/hyperframes.md).
**Writes:** `04b_animatic/` (part A), `06_animation/` and `render/draft.mp4` (part B), and the database only through `cog`.

**How the picture is made.** The director engine compiles `scene_plan.json` into a HyperFrames project: sets, the 2D cast as lit cards, blocking, acting presets, lip sync, the camera paths, transitions, light and VFX. **Positions and camera keys live only in the plan, never in scene code.** If the picture is wrong, fix the plan (or the library, so every later Short gains), then recompile.

> **Until the engine lands (plan of record §5, phase 1b)** the engine is the pilot spike: `render/spike/v5-pilot/animatic-v2/` (`scene.js`, `engine.js`, `index.html`), fed by `tools/plan_to_js.py`, with the characters from `render/spike/v5-bakeoff/character.js` (variant C). Copy it per episode into `04b_animatic/project/` and change only the plan and the set data. Phase 1b replaces this paragraph with the engine command.

## Rules that every render keeps

- **The scene is a pure function of time:** `renderAt(t)` runs on every `hf-seek`. Reset every bone to its rest pose before posing; never accumulate (`+=`) across frames. Snapshots seek at random but renders play in order, so check acting on frames from a real render, not only snapshots.
- **Determinism:** seed every random choice; no `Date.now()`, timers, `repeat: -1` or network fetches; relative asset paths; Three.js draws only from `hf-seek` time.
- **Camera:** speeds measured by the motion gate come out at about half the nominal pan on flat-shaded sets, so holds keep the creep top-up (at least 6% of the frame width a second, nominal); `exact: true` only for the loop seam.
- **Light:** practical lights glow themselves as well as lighting their surroundings.
- **Never overwrite a render the owner has seen;** each new render gets a new name (`animatic_r2.mp4`, `draft_r2.mp4`).
- Snapshot folders also hold contact sheets: glob `frame-*.png`.
- ffmpeg labels: `-filter_complex_script` with `drawtext … expansion=none`, and escape the colon in the font path (`C\:/Windows/Fonts/arialbd.ttf`).

## Part A: the animatic (stage 4c)

1. **The plan passes first:** `.venv\Scripts\python.exe -m cogandcode.qa.plan_check episodes\<id>\04_script\scene_plan.json`.
2. **Stand-in voice and word clock** (free, local, never published): write one text file per beat in `04b_animatic/standin/` (`B01.txt`…, plus `beats.json`), speak them with `powershell -NoProfile -File render\spike\v5-pilot\tools\standin_voice.ps1 -In <beat.txt> -Wav <beat.wav> -Json <beat.json> -Voice "Microsoft Zira Desktop" -Rate 2` (David for male characters), then align the joined track offline with faster-whisper into `04b_animatic/standin/words_aligned.json` (`word`, `start`, `end`, `beat`), the plan's word clock.
3. **Build:** compile the plan (`python render\spike\v5-pilot\tools\plan_to_js.py episodes\<id> <project>\plan.js` until phase 1b), 540×960, temp captions in the band.
4. **Temp sound:** `.venv\Scripts\python.exe render\spike\v5-pilot\tools\temp_sound.py episodes\<id> <project>` (the stand-in voice, a music bed ducked 8 dB, ambience per scene with J-cuts, the plan's key SFX; −14 LUFS).
5. **Render:** `hf render <project> -o episodes\<id>\04b_animatic\animatic.mp4 --fps 30 --quality draft` (about 3 min). Self-check first with `hf snapshot <project> --at <t1,t2,…> --no-end -o <dir> --timeout 200000` and a 6×4 contact sheet; fix what you see before the render.
6. **Motion gate:** `.venv\Scripts\cog-motion.exe episodes\<id>\04b_animatic\animatic.mp4 --out episodes\<id>\04b_animatic\motion.json --keep-frames <scratch>`. A FAIL is fixed in the plan and re-rendered under a new name (then copied to `animatic.mp4` only if the owner has not seen the old one) before any review.
7. **Frame review:** launch the `frame-reviewer` agent on the episode for the **animatic**. Fix every blocker and major in the plan or the library, confirm each with `hf snapshot --at <its time>` (and acting on frames from a render), re-render, re-run the motion gate, then one fresh re-check. Minors are fixed without a re-check.
8. **Advisory watch:** `.venv\Scripts\cog-agy.exe watch episodes\<id>\04b_animatic\animatic.mp4`. If its retelling misses the story, or it got lost somewhere, fix the words or the plan now, while it is free. It has no vote.
9. `cog stage finish <id> 4` (for v5 it checks the plan, the motion report and the review), then the **owner watches the animatic** ([producer](../producer/SKILL.md) §4): their yes is `script_lock`.

## Part B: the full build (stage 6)

The real voice and mix exist when you start (stage 5): build the picture to them.

1. `cog stage start <id> 6 --runner claude`.
2. **Retime:** the plan's word landings follow the real word times from `05_audio/voice/` and the whisperx alignment (stage 5b); mouths come from the phoneme times. Re-run `plan_check`.
3. **Compile at full quality:** 1080×1920, 30 fps, the real mix, the house captions (in the caption arm of `story.md`), full light and VFX. `hf check --json <project>`: 0 errors.
4. **Polish where it shows:** the signature move and the 2–3 key acting beats (the expression just before the word, an expression and a gesture on every emotional beat, anticipation, accent and settle, drawn grips on props), the one big VFX moment, the loop seam against frame 0. Put anything reusable into the library, not into this episode, and note it in `notes.md`.
5. **Shot plan for the record:** `06_animation/shot_plan.md`, one row per scene and camera key (time, framing, subject, word, transition), generated from the plan.
6. **Draft render, once:** `hf render <project> --quality draft --fps 30 -o episodes\<id>\render\draft.mp4` (about 7 min); `.venv\Scripts\cog-spec.exe episodes\<id>\render\draft.mp4 --draft` and `cog-motion episodes\<id>\render\draft.mp4 --out episodes\<id>\06_animation\motion.json` must pass.
7. **Frame review:** launch the `frame-reviewer` agent on the episode for the **draft**. Fix blockers and majors where they live (plan, library, polish), confirm with snapshots and render frames, re-render as `draft_r2.mp4`, then one fresh re-check. Minors without a re-check. Still open after round 2: take it to the owner. Then `.venv\Scripts\cog-agy.exe watch episodes\<id>\render\<the last draft>` (advisory).
8. **Record:** `cog visual set <id> --summary "<the sets, cast, signature move and VFX moment, one paragraph>" --frames <4–6 key frame PNGs>`.
9. `cog stage finish <id> 6`. The delivery render happens once, in QA.

## Done when

Part A: the plan passes `plan_check`, `motion.json` says PASS, `frame_review.json` says `pass` (or the owner locks over it), stage 4 validates and `script_lock` is passed or waiting on the owner. Part B: `cog validate <id> 6` passes; `hf check` shows 0 errors; the draft passes `cog-spec --draft` and the motion gate; `frame_review.json` says `pass`, or the owner accepted what is open; nothing on screen shows the narrator, a logo or a mascot; every asset is code or a recorded licence.
