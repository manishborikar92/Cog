# render/v5/cast: the v5 character system (phase 1a)

This library holds the 2D cut-out characters that act inside the v5 Three.js world. Each character is a set of lit cards on a 3D skeleton, and each card casts a shadow.

Everything is a pure function of time t, so a snapshot seeks to any frame and gets the same image as the render. The pure modules have no DOM and no Three.js, so Node can import them and write the acting log.

## The modules

| Module | What it does | Pure |
| --- | --- | --- |
| `util.js` | eases, a seeded random, wobble, monotone curves, small vector helpers | yes |
| `rig.js` | proportions from a body spec (height, heads, build, legs, stoop); the rest pose and its channels; two-bone IK; landmarks for hands; `solve()` builds the skeleton in the world; `project()` puts each joint on the card plane by an exact ray-plane intersection | yes |
| `views.js` | picks the drawing: front, 3/4, profile or back, mirrored by direction | yes |
| `face.js` | 18 expressions, 11 mouth shapes, lip sync from whisperx letter timing (1-frame lead, m/b/p held for at least 2 frames), seeded blinks, gaze, the "take"; draws the features | yes, except the drawing |
| `hands.js` | 5 hand shapes plus the grip's front layer; props: lantern, hammer, cane, paper, stake | the drawing needs a canvas |
| `walk.js` | walks along a path. The feet are placed first at fixed distances; the body follows a monotone curve; heel-off pivots on the toe, so a planted foot never slides | yes |
| `acting/presets.js` | 48 acting presets. Each has anticipation, an accent and a settle, and the log reports its phase on every frame | yes |
| `acting/perform.js` | `makeActor(cast, performance)`: places, walks, turns, clips, face, lines, props. It evaluates every channel fresh each frame in this order: rest, clips, oscillators, walk, living hold. `logLine()` writes one acting-log row | yes |
| `parts/` | the drawings: heads (7 hair styles, 5 beards, 5 hats, 3 noses, age lines), torsos and clothes (shirt, vest, coat in 3 cuts, overalls, apron, dress, suspenders, ties), limbs, feet. `index.js` holds the parts grammar and the period palette | needs a canvas |
| `shade.js` | cel shading: a normal map grown from each drawing's alpha, a 2-tone gradient map, `MeshToonMaterial` | Three.js |
| `character.js` | `buildCharacter(scene, cast, actor)`: builds each cast member's drawings once (shared by every instance), then on each frame places the cards on the projected joints, swaps drawings when the view changes, orders the cards by depth and redraws the face only when it changes | Three.js |
| `cast/*.json` | the pilot's cast: randall, rival, carpenter, surveyor, townswoman, elder, child | data |

## Using it in a scene

```js
import { makeActor } from "./cast/acting/perform.js";
import { buildCharacter } from "./cast/character.js";
const actor = makeActor(castJson, {
  walks: [{ t0: 0.5, path: [[-2, 0], [2, 0]], speed: 1.1 }],
  clips: [{ t: 5, preset: "hands_on_hips", opts: { hold: true } }],
  expr: [[0, "neutral"], [5, "proud"]],
  lines: [{ offset: 6, words, chars }],   // whisperx word and letter times
});
const ch = buildCharacter(scene, castJson, actor);
// each frame, on hf-seek:
ch.update(t, [camera.position.x, camera.position.y, camera.position.z]);
```

A scene project copies this folder into its own `kit/`, because HyperFrames serves only the project folder. `sheet/sync.mjs` shows how.

## The sheet and the test reel

`sheet/` is a HyperFrames project that renders the character sheet and a test reel; `sheet/REEL.md` lists what is in it. Run it like this:

```powershell
node render/v5/cast/sheet/sync.mjs
```

```powershell
node render/v5/cast/sheet/tools/acting_log.mjs r1
```

The second command writes `out/acting_log_r1.jsonl` and its summary, which holds planted-foot slide, rig faults, m/b/p frames, lip lead, the expression at each gesture's accent, and blinks.

## Rules this code keeps

- No accumulation: every frame starts from the rest pose.
- No `Math.random`: randomness is seeded.
- No network fetch: the cast data becomes a generated JS module.
- No AI-made media: every drawing is code in `parts/`, `face.js` and `hands.js`.
- Open Peeps (CC0) was compared and not used; see `parts/OPEN_PEEPS.md`.
