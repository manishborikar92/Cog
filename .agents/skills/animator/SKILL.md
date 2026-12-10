---
name: animator
description: "Visual development at the end of stage 4 (shot plan, 3 code-drawn key frames, stand-in-voice animatic) and stage 6 of a Cog & Code Short (Claude Code only): builds and renders the HyperFrames scenes in the episode's own look to the quality bar, and passes the measured visual anti-repetition check. Use for visual development before script_lock, or when an episode is at stage 6."
---

# Animator (stage 6)

**Runner:** Claude Code only. Never hand this stage to Antigravity.

**Reads:**
- `04_script/direction.md` first: it is the north star, and the look is the episode's own;
- `04_script/storyboard.json` and `script.md`;
- `05_audio/voice/voice_timeline.json` and `05_audio/mix/mix_report.json`;
- the [visual playbook](../../../docs/creative/visual-playbook.md): the craft rules and the **quality bar** QA measures (average shot ≤ 2.0 s, no hold over 1.0 s, motion in every frame, every SFX hit has a visual impact);
- the [brand core](../../../docs/creative/brand-core.md) (identity only: captions, safe zones, the narrator rule, the motion standard);
- the [HyperFrames reference](../../../docs/reference/hyperframes.md) and the [export spec](../../../docs/standards/export-spec.md).

**Writes:** `06_animation/`, `render/draft.mp4`, and the database only through `cog`.

`cog` means `.venv\Scripts\cog.exe`. `scenes` means `.venv\Scripts\cog-scenes.exe`. `hf` means `node $env:USERPROFILE\.claude\skills\hyperframes\scripts\plugin-cli.mjs` (or `$env:HYPERFRAMES_CLI`).

Read `AGENTS.md` first; its hard rules apply. In particular:

- **Zero-AI media.** Every pixel is drawn in code (SVG, CSS, canvas, Three.js) from the render kit. There are no generated, stock or remote images or video.
- Never invoke the `media-use` or `style-sampling` skills.
- **The narrator is heard, never seen.** No frog, monocle, gear-monocle mark, wordmark or any other logo or mascot appears in any frame.

## Steps

1. `cog stage start <id> 6 --runner claude`.
2. **Re-time `06_animation/shot_plan.md`** (written in visual development) to the real voice timeline, and fold in the art director's fixes. Anything you want to change from `direction.md` goes to the Conductor as an open question.
3. **Build the frame:** `scenes init <id> [--plate none|paper|glass] [--three] [--guides]`.
   - It writes only the kit, `data/timeline.js`, the captions layer and an empty root (plus the mix when it exists). There are no per-beat placeholders and no fixed look.
   - Put the episode's palette, type and caption colours (`--cap-text`, `--cap-hi-a`, `--cap-hi-b`) in its own stylesheet, and its drawing helpers (objects, set-piece builders) in `ep/*.js`. `scenes sync` never touches `ep/`.
   - After any change to the voice or the storyboard, run `scenes data <id>`. After a kit fix, run `scenes sync <id>`.
4. **Use the kit as techniques, not looks:** camera moves, parallax, the rig, fracture, atmosphere (fog, smoke, sparks, light rays, water), light and depth, procedural generators, counters, draw-on paths, particles, and Three.js for lit hero shots (the full list is in the [HyperFrames reference](../../../docs/reference/hyperframes.md)). Draw this episode's own objects in `ep/*.js` with them. The gear-iris and the finish pass are options; use them only if `direction.md` asks.
5. **Compositions:** add one composition per shot or sequence under `compositions/`, mounted on tracks 0–7 of `index.html` (the captions sit on track 8).
6. **Animate each shot:**
   - **Contract:** keep the HyperFrames contract (`class="clip"`, `data-start`, `data-duration`, one paused timeline per composition), and end every composition with `CC.register("<composition-id>", tl)`.
   - **Characters:** use the `svg-character-animation` skill with `CC.rig`. Heads lead, then blink, breathe, anticipate, squash and settle.
   - **Determinism:**
     - Seed every random choice with `CC.rand`.
     - Never use `Date.now()`, timers, `repeat: -1` or network fetches.
     - Assets use relative paths only.
     - Three.js draws only from `hf-seek` time.
   - **Captions:** never draw captions or text that repeats the narration; the captions layer does it. Labels and numbers stay at 28 px or larger, inside the safe area (top 200, bottom 420, right 140, left 60). Keep the 1100–1400 caption band clear of key action.
7. **Check.** `hf check --json episodes\<id>\06_animation\scenes` must show **0 errors**. Weigh every warning:
   - `outside_safe_zone` on the caption block is expected, because HyperFrames' heuristics are stricter than our band.
   - Intended pivots (shoulders, hinges) may show `rotation_pivot_drift`.
8. **Review frames.** Run `hf snapshot --at <times>` for the hook (0.5 s), each set piece, the twist and the last 0.5 s against frame 0 (the loop seam). Look at every frame against `direction.md`, the shot plan and the key frames, then fix and re-check.
8b. **Motion standard.** Every shot has primary, secondary and camera motion; every SFX hit has a visual impact (squash, shake, flash or cut) within about 80 ms; nothing holds still for more than 1.0 s. QA measures these on the render (`motion_density`, `max_hold`, `avg_shot_len`, `sfx_visual_sync`), so check them on the draft before you hand over.
9. **Draft render.**
   - `hf render episodes\<id>\06_animation\scenes --quality draft --fps 60 --output episodes\<id>\render\draft.mp4`.
   - Then `.venv\Scripts\cog-spec.exe episodes\<id>\render\draft.mp4 --draft` must pass.
10. **Measured anti-repetition.** Pick 4–6 key frames from step 8 (hook, set pieces, twist) and run `cog visual check <id> --frames <png…>`. It fails when a key frame sits within 10 bits (dHash) of a key frame of the last 5 Shorts, or when most key frames reuse one recent Short's palette (colour overlap ≥ 85 %), and it prints their direction summaries. If it fails, change the look, not just the frame. Then store it: `cog visual set <id> --summary "<one paragraph from direction.md>" --frames <png…>`.
11. `cog stage finish <id> 6`. It validates `shot_plan.md`, `scenes/index.html`, `render/draft.mp4` and the `episode_visuals` row. The thumbnail is the next stage (7, thumbnail-designer skill), never part of this one.

## Visual development (end of stage 4)

Pictures before the paid voice (plan section D). It is the default for every episode from plan version 3, and `cog gate pass … script_lock` refuses until it and the two judge reviews exist. Run it after the director has finished stage 4 and before `script_lock`; it does not start stage 6.

1. **Shot plan:** write `06_animation/shot_plan.md` from `direction.md` and the storyboard timings. The unit is the **shot**, not the beat: **25–40 shots for a 50 s Short.** One row per shot: time window, framing (wide, medium, close), camera move, primary action, secondary action, the SFX hit it syncs with, and set piece or loop seam. Then add:
   - an **energy curve** (one line per sequence: calm, rising, peak, breathe);
   - a **no repeated composition** check: no two shots share framing, subject position and camera move;
   - the planned average shot length (≤ 2.0 s) and the longest planned hold (≤ 1.0 s).
2. **Three key frames, drawn in code:** hook, twist and payoff, as finished-quality stills in the episode's look. Build them as real compositions (`scenes init <id>`, then `ep/*.js`), so they become the start of stage 6, not throwaway art. Snapshot them to `06_animation/keyframes/hook.png`, `twist.png` and `payoff.png`.
3. **Measured anti-repetition, early:** `cog visual check <id> --frames 06_animation/keyframes/*.png`. If a key frame sits within 10 bits of the last 5 Shorts, change the look now, while it is cheap.
4. **Stand-in-voice animatic:**
   - `.venv\Scripts\python.exe -m cogandcode.audio.build scaffold <id>` writes `05_audio/cues.json` from the storyboard (name any `TODO` sound before rendering);
   - `.venv\Scripts\python.exe -m cogandcode.audio.build render <id> --stand-in-voice` (0 credits, never delivered; the mix report marks it `stand_in_voice`);
   - block every shot of the shot plan on the storyboard timings: rough shapes are fine, but the cuts, camera moves, set pieces and SFX sync must be real, because that is what the art director judges;
   - render to `06_animation/animatic/animatic.mp4` and run `cog-spec --draft` on it.
5. Report to the Conductor in 10 lines or fewer. The Conductor launches the [art director](../art-director/SKILL.md); its fixes come back to you.

Never finish stage 6 on an animatic. In stage 6, once the real voice exists, run `scenes data <id>` so the beats follow the voice timeline, then re-time and finish the shots.

## Done when

- `cog validate <id> 6` passes;
- `check` shows 0 errors, and the frames have been reviewed against `direction.md`;
- the draft passes `cog-spec --draft`;
- nothing on screen shows the narrator, a logo or a mascot, and every pixel is made in code.
