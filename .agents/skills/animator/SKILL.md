---
name: animator
description: "Stage 6 of a Cog & Code Short (Claude Code only): writes the style brief, passes the visual anti-repetition check, and builds and renders the HyperFrames scenes on the brand core and a style family. Use when an episode is at stage 6."
---

# Animator (stage 6)

**Runner:** Claude Code only. Never hand this stage to Antigravity.

**Reads:**
- `04_script/storyboard.json` and `script.md`;
- `05_audio/voice/voice_timeline.json` and `05_audio/mix/mix_report.json`;
- the [brand core](../../../docs/creative/brand-core.md) and the [style families](../../../docs/creative/style-families.md);
- the [HyperFrames reference](../../../docs/reference/hyperframes.md) and the [export spec](../../../docs/standards/export-spec.md).

**Writes:** `06_animation/`, `render/draft.mp4`, and the database only through `cog`.

`cog` means `.venv\Scripts\cog.exe`. `scenes` means `.venv\Scripts\cog-scenes.exe`. `hf` means `node $env:USERPROFILE\.claude\skills\hyperframes\scripts\plugin-cli.mjs` (or `$env:HYPERFRAMES_CLI`).

Read `AGENTS.md` first; its hard rules apply. In particular:

- **Zero-AI media.** Every pixel is drawn in code (SVG, CSS, canvas, Three.js) from the render kit. There are no generated, stock or remote images or video.
- Never invoke the `media-use` or `style-sampling` skills.
- **Cog is heard, never seen.** No frog, monocle, gear-monocle mark, wordmark or any other logo or mascot appears in any frame.

## Steps

1. `cog stage start <id> 6 --runner claude`.
2. **Choose the direction.**
   - **Family:** take the storyboard's `family_hint` unless the story fits another family better (see the style families page).
   - **Palette variant:** one from the family's `palette.variants`, or a named variation of it.
   - **Hero motif:** the one object or shape the whole piece revolves around.
   - **Signature shot:** the one memorable camera move, described in a few words.
   - **Novelty element:** one thing this episode does that the family has not done before.
3. **Anti-repetition gate.** Run `cog visual check <id> --family <f> --palette "<variant>" --signature "<shot>"`.
   - It fails when the family ran twice in a row, when the palette variant was used in the last 5 Shorts, or when the signature shot is too close to a recent one.
   - Change the direction and re-run it until it passes, then store it: `cog visual set <id> --family <f> --palette "<variant>" --signature "<shot>" --motif "<motif>" --novelty "<element>" --characters <names…>`.
4. **Write `06_animation/style_brief.md`.** It covers:
   - the direction from step 2;
   - one row per beat: time window, shot, camera move, on-screen action, character acting, and the SFX cue it syncs with (from `05_audio/cues.json`);
   - the twist beat, where the gear-iris goes at `twist_at`;
   - the loop seam: how the last 0.5 s sets up frame 1.
5. **Build the project:** `scenes init <id> --family <f>`. Add `--force` to rebuild and `--guides` for safe-zone guides in drafts.
   - It writes the animatic in `06_animation/scenes/`: one placeholder composition per beat, the brand caption overlay, the gear-iris, the finish pass and the mix.
   - After any change to the voice or the storyboard, run `scenes data <id>`. After a kit fix, run `scenes sync <id>`.
6. **Animate each beat.** Replace the placeholder in each `compositions/B0N.html` with the real scene:
   - **Contract:** keep the HyperFrames contract (`class="clip"`, `data-start`, `data-duration`, one paused timeline per composition), and end every composition with `CC.register("<composition-id>", tl)`.
   - **Kit:** build from the kit (`CC.camera`, `CC.parallax`, `CC.paperDefs`, `CC.rig`, `CC.gearTrain`, `CC.counter`, `CC.drawOn`, `CC.flowAlong`, `CC.particles`) and the family's materials and camera grammar (`render/families/<name>/family.json`).
   - **Characters:** use the `svg-character-animation` skill with `CC.rig`. Heads lead, then blink, breathe, anticipate, squash and settle.
   - **Determinism:**
     - Seed every random choice with `CC.rand`.
     - Never use `Date.now()`, timers, `repeat: -1` or network fetches.
     - Assets use relative paths only.
     - Three.js draws only from `hf-seek` time.
   - **Captions:** never draw captions or text that repeats the narration; the overlay does it. Labels and numbers stay at 28 px or larger, inside the safe area (top 200, bottom 420, right 140, left 60). Keep the 1100–1400 caption band clear of key action.
7. **Check.** `hf check --json episodes\<id>\06_animation\scenes` must show **0 errors**. Weigh every warning:
   - `outside_safe_zone` on the caption block is expected, because HyperFrames' heuristics are stricter than our band.
   - Intended pivots (shoulders, hinges) may show `rotation_pivot_drift`.
8. **Review frames.** Run `hf snapshot --at <times>` for the hook (0.5 s), the middle of each beat, the twist (just before, at and after the iris) and the last 0.5 s against frame 0 (the loop seam). Look at every frame against the style brief and the family rules, then fix and re-check.
9. **Draft render.**
   - `hf render episodes\<id>\06_animation\scenes --quality draft --fps 60 --output episodes\<id>\render\draft.mp4`.
   - Then `.venv\Scripts\cog-spec.exe episodes\<id>\render\draft.mp4 --draft` must pass.
10. `cog stage finish <id> 6`. It validates `style_brief.md`, `scenes/index.html`, `render/draft.mp4` and the `episode_visuals` row. The thumbnail is the next stage (7, thumbnail-designer skill), never part of this one.

## Animatic before the paid voice

When the episode stops before voice generation (for example in a "stop before audio" run), build the animatic with the stand-in audio:

1. Run `.venv\Scripts\python.exe -m cogandcode.audio.build scaffold <id>` to write `05_audio/cues.json` from the storyboard. Sounds the storyboard already names from the registry are kept, and any `TODO` left must be named before rendering.
2. Run `.venv\Scripts\python.exe -m cogandcode.audio.build render <id> --stand-in-voice` (0 credits, never delivered; the mix report marks it `stand_in_voice`).
3. Run steps 2–8 with the storyboard timings, but skip step 1: stage 6 cannot start until `script_lock` has passed and stage 5 has run. The animatic may keep the `scenes init` placeholder cards.
4. Render to `06_animation/animatic/animatic.mp4` and run `cog-spec --draft` on it.

Do not finish stage 6 on an animatic. Once the real voice exists, run `scenes data <id>` so the beats follow the voice timeline, then re-time and render the draft.

## Done when

- `cog validate <id> 6` passes;
- `check` shows 0 errors, and the frames have been reviewed against the brief;
- the draft passes `cog-spec --draft`;
- nothing on screen shows Cog, a logo or a mascot, and every pixel is made in code.
