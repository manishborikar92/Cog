# Camera and continuity

The camera grammar, the transitions and the continuity rules every Short follows. The [creative bible](creative-bible.md) says what the film should feel like; this says how the plan achieves it. The measured bars are in [architecture](../architecture.md#3-quality-bars-each-one-is-measured).

## Story selection (stage 3)

The hard filters are a real person, a strange showable act, a hidden reason, the picture test, at most one number, and 2+ sources. Two more apply to pitches:
- **A scene budget:** list the places and times the story needs. Every jump has a designed transition; more than about 5 jumps in 60 s is a warning, so pitches show their scene count.
- **The signature move:** the pitch names the camera move that delivers the signature shot (for example "crane off the porch to the aerial of the bent road").

## Script (stage 4a)

- Write in **scenes**: one place and time, one continuous camera unit, holding several narration beats. A beat is a unit of meaning, not a shot.
- Every place or time change in the words carries its transition ("That night," becomes a locked relight). The writer chooses it then, not the animator later.
- Pacing is an A/B test: `pace: current` (at most 130 words a minute) against `pace: fast` (150–165).

## The scene and camera plan (stage 4b)

For each scene, data plus a top-down map:
1. **Set map:** fixed coordinates for every building, prop and road, the same in every scene that uses the place.
2. **Blocking:** each character's marks over time, entrances, exits and facing. A character's position is one timeline through the whole film, so nobody jumps between shots.
3. **Line of action:** the side the camera stays on, so screen direction holds.
4. **World-state timeline:** what exists when, each change caused on screen or off screen.
5. **One camera path:** waypoints with a subject, a framing size (wide, medium, insert, close), the word each lands on (6–12 frames early) and its hold, built as one smooth spline.
6. **Transitions** in and out, from the allowed list.
7. **Light:** the time-of-day state, changing only inside a locked shot or across a designed transition.

`plan_check` validates the plan before anything is built: no cuts inside a scene, every framing change landing before its word, speeds in band, the named subject in frame and big enough, no camera move during a time-lapse, the line of action held, no character jumps, no prop pop-ins.

## Camera grammar

Presets: tracking follow, push-in-land-hold, pull-out reveal, crane up or down, out-and-back reveal, pan with a subject, slow orbit (story moments only, never during a time-lapse), and a locked hold with a creep.

- Eye level by default (lens about 0.8× character height); no low angle looking up unless the story calls for it.
- Every move is motivated: it follows, reveals, emphasises or gives scale.
- The camera lands before payoffs and stays put during them; the characters change the framing then.
- Fast moves happen between beats and land composed.

## Transitions

Only these are allowed; the validator refuses everything else.

| Transition | Use for | Rule |
| --- | --- | --- |
| Continuous move to the next subject | the default inside a scene | lands 6–12 frames before the word |
| Cut on an action | a change of scene where the action carries across | the action starts in shot A and completes in shot B; sound bridges it |
| Locked relight (time-lapse) | time passing at one place | the camera is locked; sky, light and shadows race, then settle |
| Push-through doorway | into a 2D insert, a memory or a new place | 1–2 frames of texture (a window, an eye, a map, a document), then out |
| Foreground wipe | a place or time change | a real object in the scene crosses the lens |
| Match cut | then and now, or map and place | shape, position and size line up across the cut |
| Short dissolve (6–8 frames) | a place change when none of the above fits | at most 2 per Short |
| Rewind | a flash-forward hook returning to the start | the world plays backwards while the camera moves continuously |

Banned: whip-pan smears, swish or riser sounds, fog pull-outs, long crossfades, hard cuts inside a scene, and cuts that interrupt a pull-out.

**Sound bridges:** the music bed runs through every transition; the next scene's ambience starts 0.3–0.5 s before its picture (a J-cut); a cut on an action carries the action's sound across.

## Continuity (enforced by the engine, not by memory)

- One set per place, built in full, so a continuous move never reveals a hole.
- Positions come from the blocking timeline, never typed per shot. The **jump check** flags any character or prop that moves farther in one frame than it could walk.
- The world-state timeline drives props and buildings. The **pop check** flags any visibility change on screen without an entrance, a cause or an anticipation scale-in.
- The **line-of-action check** flags a camera that crosses the line inside a scene unless the crossing is shown as a move.
- Wardrobe and props attach to the character rig, so they stay the same from shot to shot.

## Characters, environments, VFX, text, sound

- **Acting:** presets use fixed timings (take, double take, held accent, moving hold, gag setup ≥ 1 s, 6–12 f beat, 4–10 f payoff, 18–36 f reaction), with lip sync from the word alignment, blinks, breath and overlap. Something is alive in every frame. A beat such as a double take is acted in one continuous shot, never carried by cutting.
- **Environments and light:** one key light (sun or moon), soft fill, practical lights that really light their surroundings, night lit enough to read. At least 2 light states, the change carrying the turn. Busy, specific sets with real props and a sky that is never flat; story text painted onto objects where possible.
- **VFX:** in the world, with causes, casting light. One big moment per Short, on the signature shot or the payoff.
- **Text:** captions at the house position; labels projected onto the world beside what they name; chips only for a number or date the voice also says.
- **Sound:** the animatic has temp sound (a music bed, ambience per scene, key SFX placed from the plan's events) so rhythm and transitions are judged with sound. The final mix adds one music bed throughout, one real SFX per visible action, ambience bridges at transitions and a swell only at the turn or reveal.

## Reviews

- **The motion gate** (`cog-motion`) runs on the animatic and the draft: cuts, framing changes a minute, speed distribution, frozen stretches, landing jerks. A fail is fixed before any review.
- **The frame reviewer** gets the motion report and motion strips around every transition, not only contact sheets.
- **The Antigravity watch** is advisory (about 1 frame a second, no sound).
- **The owner watches the animatic with temp sound.** The approval is the script lock.

## What prevents each failure

| Problem | Prevented by | Stage | Fails when |
| --- | --- | --- | --- |
| Cut at every beat | script in scenes; `plan_check` | 4a, 4b | any cut inside a scene; more than about 1 hard cut per 10 s |
| Static camera | camera presets with speed targets; the motion gate | 4b, 4c, 6b, 8 | median speed outside 0.04–0.08 fw/s; a frozen stretch ≥ 0.2 s; under 18 framing changes a minute |
| Jerky moves and landings | one spline per scene; the gate's acceleration and hard-stop flags | 4b, 4c, 6b | `motion_check` verdict FIX |
| Disconnected scenes | named transitions; sound bridges | 4a, 4b, 5c | a transition not on the list; a bare cut with no action or sound bridge |
| Characters jumping, props popping | one blocking timeline; the world-state timeline; jump and pop checks | 4b, 6a | any jump or pop flag |
| Screen direction flips | line of action per scene | 4b | a line crossing without a visible move |
| Time-lapse with a flying camera | the transition rule | 4b | the camera moves during a relight |
| Acting that doesn't read | acting presets; the double take in one shot | 6a | the frame reviewer can't read the beat from motion strips |
| Motion judged from stills | the motion report in every review | 4c, 6b | — |
| Rhythm judged without sound | temp sound in the animatic | 4c | — |
