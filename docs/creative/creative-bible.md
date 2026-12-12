# Creative bible: how a Cog & Code Short tells its story, looks and sounds (v5)

**Status:** binding. This is the one creative document the producer reads before making a Short. It is written for pipeline v5, locked by the owner on 2026-12-12: a lit 3D world, 2D cut-out characters standing in it, one moving camera per scene. The measured bars come from the [plan of record](../proposals/2026-12-12-v5-plan-of-record.md) §3, which wins any disagreement. The reasoning lives in the [continuity and camera](../proposals/2026-12-11-continuity-and-camera.md) and [characters](../proposals/2026-12-11-characters-3d-vs-2d.md) documents. The [visual playbook](visual-playbook.md) keeps the research notes, and the [thumbnail playbook](thumbnail-playbook.md) covers stage 7.

## 1. Who we make it for

**Smart, curious adults with no background in the subject.** They enjoy a clever reveal and a good story, they scroll fast, and they leave the moment they feel lost or lectured.

- **Respect their intelligence, not their vocabulary.** Keep the depth; drop the jargon. One technical term at most, and only when it earns its place with a vivid everyday picture.
- **Mature, never childish.** Confident, witty, cinematic. Never cute, never talking down, never a lecture.
- **The dinner-table test:** a viewer can retell the Short to a friend in one sentence, and the friend leans in. That sentence tops `story.md`; the `viewer` agent checks it.

## 2. The story

**One idea, fully paid off.** A Short is one surprising truth, told through a story with people in it, with a twist an informed viewer still enjoys.

### Choosing it: the hard filters (stage 3)

A candidate is pitched only if it passes all six:

1. A real person or group with stakes.
2. One concrete, strange, **showable act or object** ("he built a house overnight on the road's line").
3. A hidden reason that the ending reveals.
4. **The picture test:** its signature shot can be staged from the studio library, or built in a day at most.
5. At most one number needed to understand it. No puzzles, paradoxes or textbook explanations.
6. At least 2 independent sources.

Each pitch also shows its **scene budget** (the places and times it needs; more than about 5 jumps in 60 s is a warning) and names its **signature shot and signature move**: the image a viewer remembers and the camera move that delivers it ("crane off the porch to the aerial of the bent road").

### Telling it

- **Lead with people who want something:** the landowner, the rival, the engineer who made the mistake. The mechanism serves the story; it is never the story by itself.
- **Explain by picture, not by term.** Find the everyday analogy that makes the mechanism click, then show it in the world. If the explanation needs a labelled diagram, the idea isn't simple enough yet.
- **Numbers only when they hit.** At most one number the viewer must remember, said in a way that lands.
- **What should have happened, then what did.** A twist needs the expectation set first.
- **Dramatise honestly.** Where sources disagree, hedge ("early 1900s"). Nothing on screen claims more than the dossier supports.

### The shape (six beats)

| Beat | Job |
| --- | --- |
| **Hook** (≤ 2 s) | The most surprising image plus a question, in sound and picture together. No greeting, intro or title card. |
| **Stakes** (by 5 s) | Why the viewer should care, in their own terms. |
| **Obstacle** | The rule, constraint or "impossible" thing. |
| **Twist** | The hidden truth. The biggest visual moment usually lands here. |
| **Payoff** | The clear, satisfying picture of why, delivered on the last word. |
| **Loop** | The last line and image flow back into frame 1. |

Each beat opens a new question before it closes the last. One protagonist, one throughline, no detours, and never a teaser: the payoff is delivered in this Short.

### Written in scenes

A **scene** is one place and one time, filmed as one continuous camera unit. It holds several beats: a beat is a unit of meaning, not a shot. The script is written knowing its scenes:

- `story.md` lists the scenes (place, time of day, beats, how the scene is entered) before `script.md` is written.
- **Every change of place or time in the words carries its transition**, chosen by the writer, not later by the animator ("That night," → a locked relight; "By morning," → a time-lapse in a held wide).
- Aim for 3–5 scenes in 60 s.

### Length, pace and voice

- **40–60 s** by default; longer only with two or more real reveals, a re-hook every 15–20 s and a written retention plan.
- **Pacing is an A/B test** (D13). The script header's `pace:` names the arm: `current` keeps at most 130 words per planned minute; `fast` allows 150–165 (about 150 words for 60 s). Arms alternate Short by Short, starting with `fast`; `cog-script` enforces the arm's budget; the retros decide which becomes the rule.
- Silence is written in: `[pause 0.2–0.4]` before and after the big moments.
- **Short spoken sentences.** Spell out what the voice must say ("nineteen-hundreds", "N-A-S-A"). Audio tags only where the current model's docs list them.
- **The narrator is an off-screen guide**, heard and never seen. Characters may speak a line or two in their fixed cast voices (`CHARACTER:<Name>:`). Real people appear only as stylised archetypes, never a likeness.

## 3. Directing (judge in this order)

1. **Sound:** the voice, the music and the effects carry the emotion. At least two real silences before the turn; let the twist breathe.
2. **Rhythm:** fast through setup, slow at the turn, a beat of stillness before the payoff. 18–28 framing changes a minute, most of them camera moves, not cuts.
3. **Camera:** one continuous, motivated path per scene, and **one signature move** a viewer would remember.
4. **Staging:** every moment shows exactly what the narration is saying, no earlier and no later; the characters act it.

### The camera

Every scene is planned in `scene_plan.json` (stage 4b) as one camera path: waypoints, each with a subject, a framing size (wide, medium, close, insert), the word it lands on and its hold, built as one smooth spline.

- **Presets:** tracking follow, push-in-land-hold, pull-out reveal, crane up or down, out-and-back reveal, pan with a subject, slow orbit (story moments only), locked hold with a creep.
- **Eye level by default** (the lens at about 0.8× character height); a low angle only when the story calls for it.
- **Every move is motivated:** it follows, reveals, emphasises or gives scale.
- **Land before the word** (0.2–1.5 s early; 6–12 frames is the aim) and **hold still during payoffs**: the characters change the picture then, not the camera.
- **Always alive:** the camera creeps at least 0.01 frame widths a second; no framing lasts longer than 6 s.
- **Speeds:** median 0.04–0.08 frame widths a second; a whip over 1.2 fields of view a second fails, over 0.6 warns. Fast moves happen between beats and land composed.
- **Line of action:** each scene has a side; the camera stays on it unless it visibly travels across.

### Transitions (the allowed list)

| Transition | Use for | Rule |
| --- | --- | --- |
| Continuous move to the next subject | the default inside a scene | lands 6–12 frames before its word |
| Cut on an action | a change of scene where the action carries across | the action starts in shot A and completes in shot B; its sound bridges the cut |
| Locked relight (time-lapse) | time passing at one place | the camera is locked; sky, light and shadows race, then settle |
| Push-through | into a 2D explanation, a memory or a new place | through a window, an eye, a map or a document, then out |
| Foreground wipe | a place or time change | a real object in the scene crosses the lens |
| Match cut | then and now, or map and place | shape, position and size line up across the cut |
| Short dissolve (6–8 frames) | a place change when nothing above fits | at most 2 per Short |
| Rewind | a flash-forward hook returning to the start | the world plays backwards while the camera moves continuously |

**Never:** a hard cut inside a scene, more than about 1 cut per 10 s overall, whip-pan smears, swish or riser sounds, fog pull-outs, long crossfades, a cut that interrupts a pull-out, a camera move during a time-lapse.

### Continuity

- **One set per place, built in full**, with fixed coordinates, so a continuous move never reveals a hole and every scene at that place matches.
- **Positions come from one blocking timeline** through the whole film; nobody is placed per shot. Walking is at most 2.6 m/s; entrances and exits are declared.
- **The world-state timeline** decides what exists when (stakes, fences, a half-built house, lanterns). Nothing pops in or out on screen without an entrance, a cause or an anticipation.
- **Wardrobe and props are attached to the character rig**, so they never change between shots.

## 4. The look

| Layer | The rule |
| --- | --- |
| **World** | 3D in Three.js inside HyperFrames. Busy, specific sets: background people doing things, real props, a sky that is never flat, textured ground so camera motion reads. |
| **Light** | One key (sun or moon), soft fill, and practical lights that really light their surroundings and glow themselves (lanterns, windows). Night is lit enough to read. **At least 2 light states per Short, and the light change carries the story turn.** |
| **Characters** | 2D cut-outs, lit and shadow-casting, in the house character style (built in phase 1a): about 4.6 heads tall, a visible neck, a jaw, elbows and knees, arms layered in front of the head, hands with a thumb and drawn grips ([characters doc §10](../proposals/2026-12-11-characters-3d-vs-2d.md)). The drawn view (front, three-quarter, profile, back) follows the camera angle. |
| **Faces and acting** | The face carries the acting: 12+ expressions, gaze, blinks, breathing, lip sync from the word alignment. **Every emotional beat has an expression and a gesture.** The expression changes just before its word. Actions have anticipation, accent and settle, and holds stay alive. Faces read at phone size. |
| **Explanations** | 2D on surfaces in the world (a map on a table, a plan painted on the ground, a sign), reached by a camera move or a push-through, never a cut to a different film. |
| **VFX** | In the world, with causes: dust in light, rain, smoke, lantern glow, time-lapse skies, debris. **One big VFX moment per Short**, on the signature shot or the payoff. Screen-space effects are only grain, vignette and depth of field. |
| **Colour** | Natural, readable light. One accent colour per Short for labels and the caption highlight; red only for what goes wrong. |
| **Text** | Captions in screen space at the house position. Labels projected onto the world beside what they name, never a floating chip naming two things. A chip only for a number or date the voice also says. Text 28 px or larger, held 1.0 s + 0.3 s a word. |

The pilot's accepted animatic (`episodes/2026-12-11-dry001-v5-pilot/04b_animatic/animatic_v2c.mp4`) and bake-off variant C are the reference until the studio library replaces them. The owner approves any change to the house character style.

## 5. Picture craft

- **Clarity:** one focal point at a time. Big shapes and clear silhouettes; the eye knows where to look within half a second. The named subject is in frame and big enough when it is named.
- **Every moment is alive:** primary motion (a character acts), secondary motion (something reacts: dust, cloth, a lantern sway) and camera motion. Nothing is ever frozen.
- **Motion with weight:** anticipation, follow-through and settle on every significant move; eased, never linear unless mechanical motion is the point.
- **One sound per visible action**, and every hit has its visible cause.

### Identity rules (hard)

- **The narrator is heard, never seen:** no frog, monocle, gear-monocle mark, wordmark, mascot or logo in any frame. The mascot art in `assets/branding/` is for the channel profile only.
- **Zero AI-generated media.** Everything is drawn in code or comes from a licensed human-made asset with its licence recorded; ElevenLabs is the voice only.
- **One narrator voice** (the active one in `cog voice list`) and a fixed voice per cast member.

### Captions and safe zones

Captions sit at the house position: the band from y = 0.64 to 0.78 of the frame (about 1230–1500 px of 1920). Nothing important (a face, a prop being named, a label) sits in that band. Subjects are composed between y = 0.22 and 0.60 (the frame probe checks camera keys against the real character heights). Keep every critical visual clear of these strips (1080×1920):

| Edge | Clear strip | Covered by |
| --- | --- | --- |
| Top | 200 px | search bar, status bar |
| Bottom | 420 px | title, handle, music row |
| Right | 140 px | action icons |
| Left | 60 px | edge cut-off |

## 6. Sound

- **The voice** is generated once from the locked script and never regenerated; voice issues are fixed in the mix.
- **One music bed carried through the whole Short**, from the curated human-made library (cut to length on bar lines, the reveal on a downbeat) or the procedural score as a fallback. It ducks under the voice by 8 dB or more. **A swell only at the turn or the reveal.**
- **SFX:** one real sound per visible action, placed from the plan's events (footsteps per surface, doors, tools, impacts). Never over a key word.
- **Ambience comes with the set** (birds, crickets, city, room tone). At a transition the next scene's ambience starts 0.3–0.5 s before its picture (a J-cut); a cut on an action carries the action's sound across.
- **The channel motif** (about 1 s, four notes, `src/cogandcode/audio/identity.py`) lands on the loop beat.
- **The mix:** −14 LUFS integrated, true peak ≤ −1 dBTP, no SFX masking a word.
- The animatic has temp sound (the stand-in voice, a music bed, ambience and key SFX), so rhythm and transitions are judged with sound before the lock.

## 7. What the checks measure

These are feedback, not rules to memorise: the tools measure them and the producer fixes what they report. The full list is the plan of record's §3.

| Area | Target | Tool |
| --- | --- | --- |
| Cuts | 0 hard cuts inside a scene; about 1 per 10 s overall (FAIL above 6 a minute); allowed transitions only; at most 2 dissolves | `plan_check`, `cog-motion` |
| Camera | 18–28 framing changes a minute; median 0.04–0.08 frame widths/s (FAIL outside 0.03–0.12); stillness ≤ 30%; creep ≥ 0.01 fw/s; no framing over 6 s; `motion_check` never FIX | `plan_check`, `cog-motion` |
| Landings | each framing lands 0.2–1.5 s before its word; still during payoffs | `plan_check` |
| Continuity | no jumps (≤ 2.6 m/s), no unexplained pops, the line of action held, no move during a time-lapse | `plan_check` |
| Framing | the named subject in frame and big enough; nothing important in the caption band | frame probe, framing check (phase 1) |
| Characters and acting | the proportion spec; an expression and a gesture per emotional beat; drawn grips; no rig breaks | acting check (phase 1), `frame-reviewer` |
| Lip sync | lead ≤ 45 ms, lag ≤ 125 ms; lips closed ≥ 2 frames on m, b, p | lip-sync score against the whisperx alignment (phase 1) |
| Pace | within the script's `pace` arm | `cog-script` |
| Sound | −14 LUFS, −1 dBTP, ducking ≥ 8 dB, no masked word | the mix report |
| Delivery | 1080×1920, 30 fps constant, the export spec, no black or frozen frames | `cog-spec`, `cog-qa`, `cog-motion` |

The judgment no tool can make (is it clear, is it gripping, is it beautiful, do the characters feel alive) comes from the `viewer`, the `frame-reviewer` and the owner.
