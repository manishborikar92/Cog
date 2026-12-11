---
name: animator
description: "Stage 6 of a Cog & Code Short, done by the producer: builds the picture in HyperFrames from the house style and the component kit on the real voice and mix, self-checks with contact sheets and hf check, renders one draft, gets the frame-reviewer's fresh review and fixes it. Use when an episode is at stage 6."
---

# Animation (stage 6)

**Runner:** the producer (Claude only; never Antigravity). Load the `hyperframes` and `hyperframes-registry` skills first, and use the pinned CLI (`node %USERPROFILE%\.claude\skills\hyperframes\scripts\plugin-cli.mjs`, or `HYPERFRAMES_CLI`); `hf` below means that CLI.
**Reads:** `04_script/direction.md`, `script.md`, `storyboard.json`; `05_audio/voice/voice_timeline.json` and `05_audio/cues.json` (the hit times); the dossier's numbers table; the [creative bible](../../../docs/creative/creative-bible.md) sections 3–5; the [HyperFrames reference](../../../docs/reference/hyperframes.md).
**Writes:** `06_animation/`, `render/draft.mp4`, and the database only through `cog`.

The voice and the mix exist when you start: build the picture to them.

## Steps

1. `cog stage start <id> 6 --runner claude`.
2. **Shot plan** (`06_animation/shot_plan.md`), on the real timing. One row per shot: time window, framing, camera move, primary and secondary action, the sound hit it lands on, and the set piece, signature shot or loop seam. Every shot shows what the narration says at that moment. Add the episode's accent colour to `direction.md` if it isn't there.
3. **Scaffold:** `.venv\Scripts\cog-scenes.exe init <id> [--plate none|paper|glass] [--three] [--guides]`. It mounts the house style (`render/brand/`), the component kit (`render/lib/`), the captions on the voice timeline, and the mix. After a kit fix, `cog-scenes sync <id>`.
4. **Build from the house style first** (`CC.stage`, `CC.lit`, `CC.drift`, `CC.tag`, `CC.flag`, `CC.isolate`, `CC.fault`, `.cc-readout`; the motion test in `render/house/` shows them working), then registry blocks (transitions, overlays, kinetic type) and the kit (camera, rig, particles, light, atmosphere, counters, diagrams, fracture, generators, Three.js hero shots). Draw this episode's own subjects and set pieces in `ep/*.js`. Set only the accent colour and the subject drawings per episode; the house style holds everything else.
5. **Animate** one composition per shot or sequence under `compositions/`, on tracks 0–7 of `index.html` (captions sit on track 8):
   - the HyperFrames contract: `class="clip"`, `data-start`, `data-duration`, one paused timeline per composition, ending with `CC.register("<composition-id>", tl)`;
   - determinism: seed every random choice with `CC.rand`; no `Date.now()`, timers, `repeat: -1` or network fetches; relative asset paths; Three.js draws only from `hf-seek` time;
   - characters with the `svg-character-animation` skill and `CC.rig`;
   - never draw text that repeats the narration (the captions do it); labels 28 px or larger, inside the safe zones, clear of the 1100–1400 caption band;
   - every number on screen comes from the numbers table;
   - every sound hit gets a visual impact within about 80 ms.
6. **Self-check loop** until you would show it to the owner:
   - `hf check --json episodes\<id>\06_animation\scenes`: 0 errors; weigh every warning (`outside_safe_zone` on the caption block is expected);
   - stills with `hf snapshot --at <t1,t2,…>`: about 24 evenly spaced times tiled into one 6×4 contact sheet (`ffmpeg … -vf "scale=270:-1,tile=6x4"`), plus full size for the hook, each set piece, the twist and the loop seam against frame 0. Judge them in the bible's directing order: sound, rhythm, camera, directing. Fix what you see; no extra renders.
7. **Draft render, once:** `hf render episodes\<id>\06_animation\scenes --quality draft --fps 60 --output episodes\<id>\render\draft.mp4`; `.venv\Scripts\cog-spec.exe episodes\<id>\render\draft.mp4 --draft` must pass.
8. **Frame review:** launch the `frame-reviewer` agent on the episode. Fix every blocker and major in the composition it names, and confirm each with `hf snapshot --at <its time>`; fix minors too, without a re-check. Never rebuild the video to fix a detail. Re-render the draft, then one fresh `frame-reviewer` re-check of blockers and majors. Still open after round 2: take it to the owner.
9. **Record:** `cog visual set <id> --summary "<the subject, set pieces and signature shot, one paragraph>" --frames <4–6 key frame PNGs>`. Anything you built that would serve future Shorts goes into the kit (`render/lib/`), noted in `notes.md`.
10. `cog stage finish <id> 6`. The delivery render happens once, in QA.

## Done when

`cog validate <id> 6` passes; `hf check` shows 0 errors; `frame_review.json` says `pass`, or the owner accepted what is open; the draft passes `cog-spec --draft`; nothing on screen shows the narrator, a logo or a mascot, and every pixel is made in code.
