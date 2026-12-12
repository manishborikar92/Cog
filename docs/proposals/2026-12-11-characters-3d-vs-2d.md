# Characters: improve the 3D, or switch to 2D?

Date: 2026-12-11, updated 2026-12-12 (§10). Status: **APPROVED and LOCKED by the owner on 2026-12-12**: 2D cut-out characters in the 3D world, built to the redesign spec in §10. The order of work is now in the [plan of record](2026-12-12-v5-plan-of-record.md).
Evidence: `episodes/2026-12-11-dry001-v5-pilot/04b_animatic/bakeoff_A_vs_B.mp4`. The test source is `render/spike/v5-bakeoff/` (`character.js`).

## 1. The answer

**Switch the characters to 2D cut-outs. Keep everything else in 3D.**

The 3D world, the camera, the light, the VFX and the continuity system all stay exactly as the pilot built them. Only the people change. They become drawn, rigged 2D characters standing in the 3D world as lit, shadow-casting cards, with a drawn face system and a library of acting moves.

Three reasons:

- **It is the only option that acts well.** It acts well with our constraints: no animators, no AI-generated media, everything driven by code, and minimal credits.
- **The test showed it.** On the hardest 8 seconds of the pilot, every emotion and every gesture read in 2D. In 3D, most of them didn't.
- **It holds over time.** A 2D cast is drawn once from a parts library, so it looks the same in episode 1 and episode 50. A new character costs minutes, not days.

The rest of this document shows the test, what "good 3D" would really take, the comparison, and how the system keeps the quality video after video.

## 2. The test

We took the hardest acting in the pilot (15.3-23.3 s) and made it twice. In that stretch Randall:

1. says his own line, angry: "A straight road makes my land worthless!";
2. points at the rival;
3. slams down on "worthless";
4. turns frustrated, then beaten as night falls;
5. picks up a lantern;
6. lights up with the idea, hops for joy and raises the lantern.

**Kept identical:** the set, camera, light, voice, captions, timing and one shared acting plan. The face drawing, the expressions, the blinks and the lip sync were shared as well. So the test isolates the body.

| | A: best-effort 3D | B: 2D cut-out in the 3D world |
|---|---|---|
| Body | The 3D toy rig with its 15-clip library (idle, walk, jump, emote, pick-up…), plus a pointing arm and a head jab added in code | Drawn parts (legs, torso, arms, head) on pivots, acted pose-to-pose with holds, squash and stretch, and 2-frame snaps |
| Face | The same drawn face, as a decal on the 3D head | The same drawn face, on the head card |
| In the world | Lit by the scene, casts shadows | Lit by the scene, casts shadows, always turned to the lens |
| Render time for 8 s | 54 s | 40 s |

### What it showed, moment by moment

| Moment | A: 3D body | B: 2D cut-out |
|---|---|---|
| Points at the rival on "straight road" | The arm moves but is lost in the silhouette | Clear: arm straight out, body leaning in |
| Slams down on "worthless" | Reads as a generic head shake (the "emote-no" clip) | Fists up (anticipation), then down hard with a squash: reads |
| Frustrated | No change in the body | Hands on hips |
| Beaten | A small nod; the cube head hides the face | Shoulders drop, head down, arms hang: reads |
| Picks up the lantern | A generic crouch | A bend and reach; the lantern goes into his hand |
| The idea, the hop, the lantern raised | A generic jump, barely visible | Squash, stretch, arms up, lantern high: reads |
| The face overall | Looks like a sticker on a box; the face can't turn with the head | Belongs to the head; the features slide to show where he looks |

Blind check: a fresh reviewer scored both clips without being told which was which (section 8).

## 3. Option 1 in full: what good 3D would actually take

A fair test of "better 3D" means better models, rigs and faces, not our toy figures. Here is what that needs.

| Need | What it takes | Problem for us |
|---|---|---|
| Expressive faces | A face rig with blendshapes (about 50 shapes per character), or bones, sculpted per character. The best free route is VRoid Studio characters (VRM format: built-in expressions, visemes, blinks), loaded with three-vrm. | Every character is authored by hand in a desktop app. Everything comes out in the anime look. These are new downloads, none approved yet. |
| Natural body movement | Motion capture or keyframed animation by an animator. Free libraries exist (the CMU motion-capture database, Mixamo). | They give generic moves (walk, idle, wave). Story acting such as "point at the rival, slam on 'worthless', double take" must be keyframed by a person or captured per episode. Code-generated 3D motion looks robotic; we saw it in the pilot, where one wrong rotation made Randall tumble. |
| Hands, props, contact | IK, finger rigs, contact solving | Weeks of engineering, and every failure reads as a broken rig |
| Many characters per story | A new 3D model per historical person | Days per character, or a generic look-alike cast |
| The uncanny valley | Better 3D is closer to real, so small errors look wrong | Hard to automate to a consistent standard |

Fully automated 3D character acting at professional quality needs animators or AI motion generation. Our rules ban AI motion generation, and animators are exactly the human work this pipeline is built to avoid. The cost would be high and the quality would vary from episode to episode. That is the opposite of what we want.

**Hybrid A** (a 3D body with a drawn face) is what the test showed. It is the cheap middle ground, and it has the weaknesses of both: the 3D body's limited gestures, and a face that can't turn with a 3D head.

## 4. Option 2 in full: 2D cut-outs in the 3D world

This is how much of today's most-watched animated short-form content is made: drawn characters, limited animation, strong poses, and expressions that snap. The kit we studied is one example. Its reference channel has drawn cards in a lit 3D world, with 300M views over 31 Shorts. Cut-out animation is also how a great deal of TV animation is made.

| Strength | Why it matters to us |
|---|---|
| Faces carry the acting | Drawn eyes, brows, lids and mouths read at phone size and change instantly. Lip sync is a mouth swap driven by the word timings we already have. |
| Poses read | One clear pose, held, beats ten small movements. Squash, stretch and 2-frame snaps give energy. Imperfection reads as style, not a broken rig. |
| Fully code-driven | Every move is a few numbers, so acting becomes a library of presets the producer picks per beat. No animator is needed. |
| Consistent | The same parts, the same line weight and the same palette every episode. |
| Cheap characters | A historical person is built from a parts grammar (body, face, hair, beard, clothes, hat, period costume) in minutes. Open Peeps (CC0, approved) is a second source of parts. |
| Zero credits | Nothing is generated. The only paid item stays the voice, once per Short. |
| Fits the world | The cards are lit by the scene's sun, lamps and lanterns, and they cast shadows, so the people belong in the place. |

**Limits, and how we handle each:**

- **The camera orbits a character.** A card always faces the lens. For big orbits the system switches between drawn views (front, three-quarter, profile, back), picked from the camera angle.
- **Characters walking in depth.** Feet are planted per step, a contact check catches foot sliding, and the camera language prefers side and three-quarter tracking.
- **Hands on props.** Hands are anchor points, which the lantern test already used, and hands come in drawn shapes: open, fist, point, hold.

## 5. Head-to-head

| Criterion | 3D, improved | 2D cut-out in 3D |
|---|---|---|
| Expression quality | Good only with a full face rig per character | Strong (shown in the test) |
| Gesture and acting clarity | Needs an animator or motion capture per story | Strong; code presets (shown) |
| Natural movement | High ceiling, but generic without an animator | Stylised; reads as intentional |
| Consistency over 50 episodes | Varies with each new model and rig | High: one parts library, one style |
| New character cost | Days | Minutes |
| Human work per Short | High (animation) | Low (the owner's 3 touchpoints) |
| AI credits | Unchanged, or more if motion generation were ever allowed | Unchanged: the voice only |
| Render time | Higher | Lower (40 s vs 54 s per 8 s) |
| Risk of looking broken | High (rigs, IK, the uncanny valley) | Low |
| Fits our 3D world and camera | Yes | Yes (shown) |

## 6. The architecture to lock

| Layer | Decision |
|---|---|
| World, sets, light, weather, VFX | 3D (Three.js in HyperFrames), as the pilot built them |
| Camera | 3D: the scene plan, the continuity rules, the motion gate |
| Characters | **2D cut-out rigs as lit, shadow-casting cards in the 3D world**, with drawn views, a procedural face, lip sync, and an acting-preset library |
| Explanations (maps, plans, documents) | 2D on surfaces in the world, reached by camera moves or push-throughs |
| Sound | The voice (ElevenLabs, once per Short), procedural music bed, ambience and SFX, all following the scene plan |
| Planning | The story, then the script, then the scene plan (blocking, camera, world timeline, acting) checked by `plan_check` before anything is built |
| Quality gates | plan_check, the motion gate, an acting check (new), the frame reviewer, the owner at 3 touchpoints |

## 7. How it stays good video after video

One good video comes from effort. Fifty come from a system that remembers. Each part of the goal has its own guard:

| The goal | What carries it | What enforces it |
|---|---|---|
| Exceptional storytelling, engaging scripts | The writer stage, the story rules in the creative bible, the cold viewer read | script_lock; viewer retelling; retros feed the learnings |
| Expressive characters | The face system, the expression library, the acting presets, every emotional beat given an expression and a gesture in the scene plan | plan_check fails a beat with no acting. A new acting check covers lip-sync offsets, foot contact and silhouette readability. The frame reviewer. |
| Professional animation | Pose-to-pose presets with anticipation, accent and settle; squash and stretch; holds | The motion gate; the acting check |
| Cinematic direction, smooth camera | The scene plan, continuity rules, transitions | plan_check; the motion gate (hard cuts, speed, stillness, jerk) |
| Immersive VFX, SFX, BGM | The world timeline drives light, weather and effects; the sound plan follows the scene plan | Mix loudness, ducking checks, frame reviewer |
| Minimal human time | 3 touchpoints: pitch, animatic, final | Gates in `cog` |
| Minimal credits | Everything procedural or CC0; the voice is generated once | Paid actions only after their gate |
| No regressions | Libraries (presets, characters, transitions) improve once and every episode gets the improvement | Retros at 48 h and 7 days; the pilot and test renders as regression references |

## 8. Blind check

A fresh reviewer saw both clips without labels (X = B, Y = A), with the slates masked. It judged them as a phone viewer would. It saw the frames but did not hear the audio, so lip sync was judged from mouth shapes at the word times.

| Score (1-10) | A: 3D body, drawn face | B: 2D cut-out |
|---|---|---|
| Expression readability | 5 | **8** |
| Body acting and gesture clarity | 3 | **7** |
| Lip sync | 5 | **6** |
| Appeal and polish | 3 | **7** |
| Style fits the world | **6** | 5 |
| Nothing broken or uncanny | 2 | **7** |

**Verdict: keep B.** "Every emotion and action reads at phone size and the character holds together in every frame."

A looked broken in two places:
- the face decal slides off the head on "worthless", showing the bare head;
- at the slump, the hat hides the whole face.

**B's weak spots, now phase 1 requirements:**
1. **The slam is only "both arms drop".** Presets need a clearer accent pose and a body hit.
2. **The pick-up has no visible grab, and the lantern floats beside his head during the hop.** Hands need drawn grip shapes, with props parented to the hand.
3. **The flat outlined style clashes a little with the shaded 3D set.** The cards need a shading pass that matches the world: a cel shadow side driven by the scene's sun, a rim light, and softer line colour.

The test's 2D character was drawn and rigged in about two hours of producer work, with no art library yet. The phase 1 system starts above that floor.

## 9. Next steps if approved

1. Lock the architecture (section 6) in `AGENTS.md` and the creative bible.
2. **Phase 1, the character system**, in about 3-4 weeks and 0 credits:
   1. an art sheet: our house character style and a parts grammar for any period cast (Open Peeps CC0 compared as a parts source), with a shading pass so the cards sit in the lit 3D world;
   2. drawn views (front, three-quarter, profile, back) with automatic view choice from the camera;
   3. the face system: 12 expressions, gaze, blinks, mouth shapes, lip sync from word timings;
   4. the body rig: two-bone arms and legs with hand and foot anchors, a hand set (open, fist, point, grip) with props parented to the hand, walk cycles with planted feet, secondary motion (hat, coat);
   5. the acting-preset library: point, slam, shrug, slump, pick up, hop, double take, nod, head shake, look, gasp, laugh, think, walk in and out, turn;
   6. the scene plan carries acting per blocking segment, and the acting check is automated.
3. Rebuild this pilot's animatic with the new cast as the acceptance test. You see it next to v2c.
4. Then the first real Short on the full v5 pipeline.

## 10. Owner feedback (2026-12-12) and the proportion spec

The owner judged the 2D design "mostly good". The characters were too short, with barely any neck: the head sat on the chest. Variant C (`render/spike/v5-bakeoff/character.js`, `VARIANT = "C"`) fixes this, keeping the style, the line weight, the palette and the face system. Comparison: `episodes/2026-12-11-dry001-v5-pilot/04b_animatic/character_v1_vs_v2.mp4`.

| | Before (B) | After (C), the phase 1 spec for an adult |
|---|---|---|
| Height | about 1.7 m, about 2.7 heads | about 1.8 m to the crown (plus hat), **about 4.6 heads** |
| Neck | none visible | about 8 cm between collar and chin; the beard stops at the jaw |
| Head | a wide rounded box | an oval with a jaw, about 0.39 m tall; the face features unchanged |
| Torso | a rectangle | shoulders wider than the waist, a collar, the belt at the hip (about 0.80 m) |
| Arms | one piece each | upper arm and forearm with an elbow; the hand reaches mid-thigh; drawn **in front of** the head, so a raised arm never hides |
| Legs | one piece, squashed to crouch | thigh and shin with a knee (hip at about 0.80 m); a crouch bends the knees and the feet stay planted |
| Hands | a circle | a fist with a thumb; props hang from the hand anchor |

These measurements fix the scale. Phase 1 varies them by type: children, the elderly, heavier and thinner builds, women and men. It keeps the neck, the joints and the arm layering.

**Consequences found during the redesign:**
1. Every camera key must be composed against the real character heights (with the frame probe). The pilot's close-up, framed for the short toy, cropped the taller head until it was re-aimed.
2. A lantern must glow by itself, not only light what is near it. The bake-off scene now brightens the lantern body when lit; the engine needs the same.
3. A smaller head means the faces need close and medium shots at the emotional beats. Wide shots carry gesture and silhouette, which the jointed rig now supports.
