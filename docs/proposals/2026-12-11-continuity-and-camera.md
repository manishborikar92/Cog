# v5 consolidated recommendation: continuity, camera and the whole pipeline

**Status:** proposal, for the owner's decision. Nothing has been implemented, and the pilot script is not locked.
**Date:** 2026-12-11.
**Amends:** [animation architecture](2026-12-11-animation-architecture.md) (approved) and [production workflow](2026-12-11-production-workflow.md) (approved). Where this doc and those two disagree, this doc is the proposal.
**Evidence:**
- the pilot animatic (`episodes/2026-12-11-dry001-v5-pilot/04b_animatic/animatic.mp4`), measured with the kit's own checkers;
- the Cartoon Shorts Kit references (`camera.md` with 813 logged framings, `animation.md`, `research.md`, `SKILL.md` rules 14-18 and its list of failures already paid for);
- the two frame reviews and the Gemini watch of the pilot.

---

## 1. Short answers

**2D or 3D?** Both, chosen per scene, in **one world seen by one camera**:
- The 3D world (sets, light, weather, camera) is the stage for every story scene.
- Characters are drawn 2D, either as flat cards lit by the 3D scene or as a 3D body with a drawn 2D face. The bake-off decides which.
- 2D graphics (maps, documents, diagrams, formulas, labels) live on surfaces inside that world, or are reached by a camera move into a surface and back out. They are not a separate screen that the film cuts away to.

The pilot used plain 3D toy figures only because the character bake-off has not happened yet. That was a stand-in, not the decision (section 6).

**Were you right about the cuts and the static camera?** Yes, and the measurements say so (section 2). It was not mainly a technology problem. It came from how the shots were planned (section 3), so the fix is mostly in the workflow, with the engine and the gates enforcing it.

**Should we lock the script now?** Not yet. The words passed the viewer and Gemini, but I recommend first rebuilding the same story's animatic with the new scene and camera plan. Then you can compare old and new on the same script, which is the cleanest test of this proposal, and lock after you've seen it. No credits have been spent and none will be spent before the lock.

---

## 2. What went wrong, measured

The measurements were made on the 52.8 s animatic, with the kit's `cuts.py` and `motion_check.py` run locally.

| Measure | Pilot animatic | Kit's reference (Rick's Clips, 31 Shorts) |
|---|---|---|
| Hard cuts | **10**, one at every beat boundary | hard cuts are rare; framings start 39% as a continuous move from the last subject, 27% dissolve, 26% cut on an action |
| Framing changes per minute | about 11 | **24** (21.6-26.7); median framing 2.1 s |
| Camera speed, median | **≈ 0 frame widths/s** | 0.065 (0.04-0.08) |
| Camera speed, 90th percentile | 0.018 | ≥ 0.35 |
| Frames where the camera is effectively still | **84%** | the camera is never frozen for more than 12 frames; holds keep a slow creep |
| Dead-still stretches (whole image frozen for 0.2 s or more) | 3; motion checker verdict **FIX** | 0 |
| Speech rate | 2.1 words/s | 3.7 words/s (the kit's own Short: 2.74) |

What this means, in plain words:
- The film did not have too many framing changes. It had too few: about half the reference rate.
- But almost every change it did have was a hard cut, and between cuts the camera barely moved.
- Rick changes the picture every 2 seconds, yet it feels continuous, because most changes are camera moves that glide from one subject to the next and land on it.

So the target is **more framing changes, delivered as purposeful moves, with very few cuts.**

---

## 3. Root causes (why it happened, stage by stage)

| # | Root cause | Where it lives | Evidence in the pilot |
|---|---|---|---|
| R1 | **The shot script is built beat by beat, with one camera block per beat.** Every beat boundary therefore becomes a cut. The format came from the v4 motion-graphics pipeline, where each beat was a new card. | `script.md` VISUAL lines, `shots.yaml`, the animatic's `camAt()` | 10 beats, 10 cuts |
| R2 | **The camera moves were written as tiny "safe" drifts** (1-2 m over 5 s at 15-25 m away), and no speed target existed. | Producer's camera keys (my choice) | 84% still frames |
| R3 | **Nothing measured motion.** Every check (my snapshots, the frame reviewer, Gemini at 1 frame/s) judged still frames, so none of them could see cut rhythm, a static camera or dead holds. | Review design | Neither review named the cut count or the static camera; you did |
| R4 | **No scene structure or spatial plan.** There was no top-down map, no character marks, no screen direction and no line of action, so each beat placed people and cameras ad hoc. | Missing stage | Randall stands in a different spot each beat; the rival appears from nowhere; the camera jumps sides of the action |
| R5 | **Time and place changes had no designed transition.** The story jumps from the finished house to the past, to night, to morning and to today; each jump defaulted to a cut, and the night build used a flying orbit during a time-lapse. | Script and direction | Cuts at 4.6, 19.2, 33.2 and 37.6 s; the orbit breaks the kit's rule 3 |
| R6 | **The characters can't act.** Placeholder figures with fixed faces and a small clip library meant the story was carried by cutting to them, not by performance inside a continuous shot. | Character tech (bake-off pending) | The double take read as a stumble |
| R7 | **The animatic had no sound but the voice.** Sound carries continuity across picture changes: the music bed runs on, ambience bridges ahead of a cut, a hit lands on an action. The animatic was judged without it. | Animatic spec | Every cut is bare |
| R8 | **The pacing rules are inherited from v4.** A 130 words/min cap (2.2 words/s) plus a static camera makes beats feel long. | Creative bible, `cog-script` | 2.1 words/s against the reference's 3.7 |

R1 to R5 are workflow causes, and R6 to R8 are craft and specification causes. None needs a different renderer.

---

## 4. What we adopt from the kit

| Kit practice | Decision | How we use it |
|---|---|---|
| **Phase 2 "beat sheet and camera plan" before building**: per sentence the subject, end framing size, hold, and how the camera gets there | **Adopt**; it becomes our stage 4b | the scene and camera plan (section 5.3) |
| **Move, land, hold**: pushes land on a readable size 6-12 frames before the word they illustrate and hold 0.5-3.5 s; eased, C1 continuous | **Adopt** | the camera grammar and engine moves |
| **One continuous camera path per beat, built as a spline**, so moves are never chained stop-start | **Adopt, and extend to a whole scene** | one spline per scene |
| **Speed bands**: drift 0.02-0.08, normal ≤ 0.3, swoop ≤ 0.6 frame widths/s; zoom ≤ 8%/s; never fully frozen | **Adopt as gates** | the motion gate |
| **Time passes in a locked shot that is relit** (clouds race, then settle); the camera does not fly during it | **Adopt** | the transition library |
| **Out-and-back reveal**: crane off the subject on the big noun, hold, come back | **Adopt** | a camera preset; our signature shot already does it |
| **Push through a texture as a doorway** (1-2 frames), only as a way out to a new place | **Adopt** | the transition library; also how 2D inserts are entered |
| **Wipe by a foreground object** to change place or time | **Adopt, sparingly** | the transition library |
| **Dissolves**: Rick uses 6-8-frame dissolves on place changes; the kit's owner banned them | **Adapt**: only a short (6-8 frame) dissolve, only on a place change where no move, cut on action or wipe fits | the transition library |
| **Whip-pan smears, swish sounds, fog pull-outs, long crossfades** | **Reject**, as the kit's failures list says | banned |
| **`motion_check.py` and `cuts.py`** | **Adopt** (already planned); the measurements above came from them | the motion gate on the animatic and the draft |
| **Acting numbers**: double take, take timings, moving holds, gag setup ≥ 1 s, 6-12 f beat, 4-10 f payoff, 18-36 f reaction | **Adopt** | acting presets |
| **No dead frames**: something alive every frame (breath, blinks, drift) | **Adopt** | an engine idle layer; the motion gate |
| **Props never pop in**: present, enter from off-frame, or scale in with anticipation | **Adopt** | the continuity check |
| **Real recorded SFX, one per visible action, one calm music bed, no risers or whooshes** | **Adopt** (CC0 human-made is already approved) | sound library and mix rules |
| **Story labels painted into the world, 1-2-word captions** | **Adopt the in-world labels**; keep our caption style until the pacing test (section 5.10) | |
| **Blender and Cycles** | **Reject** (no NVIDIA GPU; one renderer is already decided) | |

---

## 5. Consolidated recommendations, discipline by discipline

### 5.1 Story selection (stage 3)
Keep the approved hard filters (a real person, a strange showable act, a hidden reason, the picture test, at most one number, 2+ sources). Add two:
- **A scene budget:** list the places and times the story needs. Every jump in place or time must have a designed transition. More than about 5 jumps in 60 s is a warning, so pitches show their scene count.
- **The signature move:** the pitch names not only the signature shot but the camera move that delivers it (for example "crane off the porch to the aerial of the bent road").

### 5.2 Script (stage 4a)
- Write the script in **scenes** (one place and time, one continuous camera unit), each holding several narration beats. A beat is a unit of meaning, not a shot.
- Every place or time change in the words carries its transition ("That night," → locked relight). The writer chooses it then, not the animator later.
- **Pacing test:** the 130 words/min cap is replaced by a range to test, 150-165 words/min (2.5-2.75 words/s), about 150 words for 60 s. This costs about 150-250 more credits per Short. Its value is measured in the A/B already planned (architecture decision 8) before it becomes a rule.

### 5.3 The scene and camera plan (new stage 4b, the spine of the picture)
For each scene, one page of data plus a top-down map:
1. **Set map:** fixed coordinates for every building, prop and road, the same in every scene that uses the place.
2. **Blocking:** each character's marks over time, their entrances and exits, and where each faces. A character's position is one timeline through the whole film, so nobody can jump between shots.
3. **Line of action:** the side the camera stays on in that scene, so screen direction holds (the rival always arrives from the same side).
4. **World state timeline:** what exists when (stakes, fence, house stage, roads, lanterns), with each change caused on screen or happening off screen.
5. **One camera path:** waypoints, each with a subject, framing size (wide, medium, insert, close), the word it lands on (6-12 frames early) and its hold. Built as one smooth spline.
6. **Transitions in and out**, from the allowed list (5.5).
7. **Light:** the time-of-day state, and where it changes (only inside a locked shot or across a designed transition).

The engine validates the plan before anything is built: cuts inside a scene = 0, every framing change lands before its word, speeds in band, the subject in frame and big enough when named, no camera move during a time-lapse, the line of action held, no character jumps, no prop pop-ins.

### 5.4 Camera grammar (engine presets, tuned per scene)
Presets are tracking follow, push-in-land-hold, pull-out reveal, crane up or down, out-and-back reveal, pan with a subject, slow orbit (story moments only, never during a time-lapse) and locked hold with a creep.

Rules:
- Eye level by default (lens about 0.8× character height), never a low angle looking up unless the story calls for it.
- Every move is motivated: it follows, reveals, emphasises or gives scale.
- The camera lands before payoffs and stays put during them; the characters change the framing then, not the camera.
- Fast moves happen between beats and land composed.

Measured targets per Short:
- 18-28 framing changes per minute, most of them moves;
- median camera speed 0.04-0.08 frame widths/s;
- no frozen frame (the camera always creeps at least 0.01 frame widths/s);
- longest framing ≤ 6 s.

### 5.5 Transitions (an allowed list; everything else is refused by the validator)

| Transition | Use for | Rule |
|---|---|---|
| Continuous move to the next subject | the default inside a scene | lands 6-12 frames before the word |
| Cut on an action | a change of scene where the action carries across | the action starts in shot A and completes in shot B; sound bridges it |
| Locked relight (time-lapse) | time passing at one place | the camera is locked; sky, light and shadows race, then settle |
| Push-through doorway | into a 2D insert, a memory, or a new place | 1-2 frames of texture (a window, an eye, a map, a document), then out |
| Foreground wipe | a place or time change | a real object in the scene crosses the lens |
| Match cut | then and now, or map and place | shape, position and size line up across the cut |
| Short dissolve (6-8 frames) | a place change when none of the above fits | at most 2 per Short |
| Rewind | a flash-forward hook returning to the start of the story | the world plays backwards while the camera moves continuously |

Banned: whip-pan smears, swish or riser sounds, fog pull-outs, long crossfades, hard cuts inside a scene, and cuts that interrupt a pull-out.

**Sound bridges:**
- the music bed runs through every transition;
- the next scene's ambience starts 0.3-0.5 s before its picture (a J-cut);
- a cut on an action carries the action's sound across the cut.

### 5.6 Continuity (enforced by the engine, not by memory)
- One set per place, built in full, so a continuous move never reveals a hole.
- Positions come from the blocking timeline, never typed per shot. A **jump check** flags any character or prop that moves farther in one frame than it could walk.
- The world state timeline drives props and buildings. A **pop check** flags any visibility change on screen without an entrance, a cause or an anticipation scale-in.
- A **line-of-action check** flags a camera that crosses the line inside a scene, unless the crossing is shown as a move.
- Wardrobe and props are attached to the character rig, so they stay the same from shot to shot.

### 5.7 Characters and acting
- The bake-off (2D cards against a 3D body with a drawn face) goes ahead as planned. It now adds one test: **the same 6-second double take, acted in a continuous shot.** The winner must make that read without a cut.
- Acting presets use the kit's timings (take, double take, held accent, moving hold, gag timing), plus lip sync from the word alignment, blinks, breath and overlap.
- Faces are drawn 2D with an expression library in either option, because the face carries the acting.

### 5.8 Environments and light
- One key light (sun or moon), soft fill, practical lights that really light their surroundings (lanterns, windows), and night lit enough to read.
- At least 2 light states per Short, and the light change carries the story turn.
- Busy, specific sets: background people doing things, real props, a sky that is never flat. Story text is painted onto objects where possible (signs, labels on the ground).

### 5.9 VFX
- VFX live in the world: dust in light, rain, smoke, lantern glow, time-lapse skies, construction debris. They have causes and cast light.
- Screen-space effects are limited to grain, vignette and depth of field.
- One big VFX moment per Short, on the signature shot or the payoff.

### 5.10 Text on screen
- Captions stay at the house position. The 1-2 word kit style is tested in the same A/B as pacing.
- Labels are projected onto the world beside what they name (as the pilot's street labels were), never a floating chip that names two things.
- On-screen chips only for a number or date the voice also says.

### 5.11 Sound and music (now part of the animatic)
- **The animatic has temp sound:** a music bed cut to length, ambience per scene, and the key SFX placed from the plan's events. Rhythm and transitions are judged with sound, at no extra cost.
- The final mix keeps the existing targets (−14 LUFS, voice on top, ducking ≥ 8 dB), plus one music bed carried throughout, one real SFX per visible action, ambience bridges at transitions, and a swell only at the turn or reveal.

### 5.12 Reviews and gates
- **The motion gate** (the ported `motion_check.py` and `cuts.py`) runs automatically on the animatic and on the draft. It reports cuts, framing changes per minute, speed distribution, frozen stretches and landing jerks. A fail is fixed before any human or agent review.
- **The frame reviewer** gets the motion report and motion strips around every transition, not just contact sheets.
- **The Gemini watch** stays advisory (it sees about 1 frame/s and no sound).
- **You watch the animatic with temp sound.** Your approval is the script lock.

---

## 6. The final 2D/3D approach

| Layer | Method | Why |
|---|---|---|
| World (sets, light, weather, camera) | **3D** in Three.js, inside HyperFrames | continuous camera moves, real light and shadow, time-of-day relighting, one coherent space; the phase 0 spike proved it renders on this laptop |
| Characters | **Drawn 2D**, either as lit cards or as a 3D body with a drawn 2D face (the bake-off decides) | faces and acting read best drawn, and the kit's look is drawn characters in a lit 3D world |
| Explanations (maps, documents, diagrams, formulas) | **2D** on surfaces in the world (a map on a table, a plan on the ground, a sign), reached by a camera move or a push-through doorway | keeps continuity: the camera travels to the explanation instead of cutting to a different film |
| Text | captions in screen space; labels projected into the world | readable on a phone, and tied to what they name |
| Rare full-2D scenes | allowed when a story is abstract (an inside view, a cross-section), entered and left with a doorway or match transition | the method table chooses per scene, with one camera language throughout |

Every scene has one camera and one light rig, whatever the method. That is what makes a mixed 2D/3D film feel like one film.

---

## 7. The complete production workflow (updated)

The three owner touchpoints are unchanged. Changes from the approved workflow are in **bold**.

| Stage | What happens | Who | Gate or check | Paid? |
|---|---|---|---|---|
| 1-2 | Channel brief, pillar | conductor | — | no |
| 3a | Research candidates, with the hard filters **plus scene budget and signature move** | Antigravity | filters | no |
| 3b | Three pitches: sentence, signature shot and **signature move** | producer | — | no |
| ★1 | **You pick the story** (about 1 min) | owner | `topic_pick` | |
| 3c | Sourced dossier | Antigravity | claims ≥ 2 sources | no |
| 4a | Story and script **written in scenes**, with transitions named in the words | producer | `cog-script`; viewer agent cold read (≤ 2 rounds) | no |
| **4b** | **Scene and camera plan**: set maps, blocking, line of action, world state timeline, one camera path per scene, transitions, light | producer | **plan validator**: 0 cuts in a scene, landings before words, speed bands, subject size, no jumps or pops, allowed transitions only | no |
| 4c | Animatic (540×960) with the stand-in voice **and temp music, ambience and key SFX** | producer + engine | **motion gate** (cuts, framing rate, speed, frozen frames); frame reviewer with motion strips (≤ 2 rounds); Gemini watch (advisory) | no |
| ★2 | **You watch the animatic** (about 2 min); your yes = `script_lock` | owner | `script_lock` | |
| 5a | Voice, generated once from the locked script | producer | voice preflight; transcript check | **yes, once** |
| 5b | Word alignment; **the camera plan is retimed to the real voice** (waypoints follow their words) | engine | lip-sync score | no |
| 5c | Sound: SFX from plan events, music cut on bars, ambience with bridges, mix | producer + engine | mix report | no |
| 6a | Full build; the producer polishes the signature move and key acting | producer | `hf check`; plan validator again | no |
| 6b | Draft render and review | producer | **motion gate**; frame reviewer (≤ 2 rounds); Gemini watch | no |
| 7 | Thumbnail | Antigravity | `cog-thumb check` | no |
| 8 | QA and the one delivery render | producer | `cog-qa` **plus the motion gate** | no |
| 9a | Metadata and approval packet | Antigravity, then producer | every claim checked | no |
| ★3 | **You approve the final video** (about 2 min) | owner | `final_approval` | |
| 9b | Scheduled upload, once | producer | — | public |
| 10 | Retros (48 h, 7 d): retention mapped to scenes and transitions | Antigravity | feeds the filters, pacing and camera targets | no |

---

## 8. How the pipeline prevents these problems from coming back

| Problem | Prevented by | Stage | Fails when |
|---|---|---|---|
| Cut at every beat | script in scenes; the plan validator | 4a, 4b | any cut inside a scene; more than about 1 hard cut per 10 s overall |
| Static camera | camera presets with speed targets; the motion gate | 4b, 4c, 6b, 8 | median speed outside 0.04-0.08 frame widths/s; frozen stretch ≥ 0.2 s; fewer than 18 framing changes/min |
| Jerky moves and landings | one spline per scene; the motion gate's acceleration and hard-stop flags | 4b, 4c, 6b | `motion_check` verdict FIX |
| Disconnected scenes | named transitions from the allowed list; sound bridges | 4a, 4b, 5c | a transition not on the list; a bare cut without an action or a sound bridge |
| Characters jumping, props popping | one blocking timeline; the world state timeline; jump and pop checks | 4b, 6a | any jump or pop flag |
| Screen direction flips | line of action per scene | 4b | a line crossing without a visible move |
| Time-lapse with a flying camera | transition rule | 4b | the camera moves during a relight |
| Acting that doesn't read | bake-off test (double take in one shot); acting presets with kit timings | bake-off, 6a | the frame reviewer can't read the beat from motion strips |
| Judging motion from stills | the motion report in every review | 4c, 6b | — |
| Rhythm judged without sound | temp sound in the animatic | 4c | — |

Every one of these checks is automatic and free (local scripts), so they run on every Short without your involvement.

---

## 9. What this changes in the approved decisions
- **Kept:** one renderer (HyperFrames with Three.js); the method table; drawn faces; the bake-off and then phase 1; lip sync from alignment; CC0 human-made assets; the three touchpoints; the voice generated once; the viewer and frame-reviewer agents; Gemini advisory; the budgets.
- **Added:**
  - stage 4b, the scene and camera plan with its validator;
  - the transition library and sound bridges;
  - the continuity checks;
  - the motion gate moves forward from phase 1 to the animatic;
  - temp sound in the animatic;
  - the double-take test in the bake-off;
  - the scene budget in story selection;
  - the pacing range under test.
- **Changed:** the creative bible's 130 words/min cap becomes a tested range, and the shot script format becomes scene-based.

---

## 10. What to do next (in order)

1. **Your decision on this proposal.** One yes covers sections 4-9.
2. **Port the measuring tools into the repo** (half a day, free): `motion_check` and `cuts` as one `cog-motion` command, plus the plan validator's first checks.
3. **Re-plan the pilot as scenes** (about a day, free): the same script, rebuilt to the new plan. Expected structure:
   - Scene 1: the dawn house, then a **rewind** to the empty lot by day, with the camera moving continuously throughout.
   - Scene 2: day. Randall on his lot, the rival and the stakes arriving, the band across the lot, the push in on "worthless". One camera path.
   - Scene 3: a locked relight from day to night on Randall, the idea, then a locked wide while the house builds and the night turns to morning.
   - Scene 4: morning. Cut on the rival's arrival, his double take, then an out-and-back crane to the aerial of the bent road and back down to the opening frame.

   That is about 3 cuts instead of 10, with temp sound and the motion gate passing. You watch old and new side by side.
4. **Lock the script on your yes** (no voice is generated in the pilot).
5. **Art sheets and the character bake-off**, including the continuous double-take test.
6. **Phase 1** (3-4 weeks): the library (cast, sets, acting, camera and transition presets, sound), then the acceptance Short.

Cost: no paid credits for steps 2-5. The only paid step remains one voice generation per Short after its lock, about 700-900 credits (about 150-250 more if the faster pacing wins the A/B).
