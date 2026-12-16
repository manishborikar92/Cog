# Creative bible: how a Cog & Code Short tells its story, looks and sounds 

**Status:** binding. This is the core creative craft guide for making a Short. Visuals are authored directly in HyperFrames code (HTML/CSS/SVG/Canvas/GSAP, plus Three.js when 3D perspective clarifies the mechanism) following `02_script/direction.md`. The technical quality gates live in [architecture](../architecture.md), motion/camera rules in [camera and continuity](camera-and-continuity.md), visual pattern notes in [visual playbook](visual-playbook.md), and parallel Stage 4 thumbnail craft in [thumbnail playbook](thumbnail-playbook.md).

## 1. Who we make it for

**Smart, curious adults with no background in the subject.** They enjoy a clever reveal and a good story, they scroll fast, and they leave the moment they feel lost or lectured.

- **Respect their intelligence, not their vocabulary.** Keep the depth; drop the jargon. One technical term at most, and only when it earns its place with a vivid everyday picture.
- **Mature, never childish.** Confident, witty, cinematic. Never cute, never talking down, never a lecture.
- **The dinner-table test:** a viewer can retell the Short to a friend in one sentence, and the friend leans in. That sentence tops `story.md`; the `viewer` agent checks it.

## 2. The story

**One idea, fully paid off.** A Short is one surprising truth, told through a story with people in it, with a twist an informed viewer still enjoys.

### Choosing it: the hard filters (Stage 1 research)

A candidate is pitched only if it passes all six:

1. A real person or group with stakes.
2. One concrete, strange, **showable act or object** ("he built a house overnight on the road's line").
3. A hidden reason that the ending reveals.
4. **The picture test:** the mechanism and core turn can be clearly animated in bespoke HyperFrames scenes (2D/SVG/GSAP or Three.js).
5. At most one number needed to understand it. No puzzles, paradoxes or textbook explanations.
6. At least 2 independent sources.

Each pitch also keeps transitions purposeful and names its **signature shot and signature move**: the memorable visual reveal and motion that delivers it.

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

- **Story-driven duration:** there is no fixed `40–60 s` target or floor. Keep the script as tight and vivid as the story needs—often `20–55 s`, or longer only when genuine reveals justify it, up to YouTube Shorts' `180 s` ceiling.
- **Natural conversational cadence:** write crisp spoken sentences anchored around clear beats (~140–170 WPM conversational pace, without rigid A/B word-count quotas). Silence (`[pause 0.2–0.4]`) gives twists weight.
- **Short spoken sentences.** Spell out what the voice must say ("nineteen-hundreds", "N-A-S-A"). Audio tags only where the current model's docs list them.
- **The narrator is an off-screen guide**, heard and never seen. Characters may speak a line or two in their fixed cast voices (`CHARACTER:<Name>:`). Real people appear only as stylised archetypes, never a likeness.

## 3. Directing (judge in this order)

1. **Sound:** the voice, the music and the effects carry the emotion. At least two real silences before the turn; let the twist breathe.
2. **Rhythm:** fast through setup, slow at the turn, a beat of stillness before the payoff. 18–28 framing changes a minute, most of them camera moves, not cuts.
3. **Camera:** one continuous, motivated path per scene, and **one signature move** a viewer would remember.
4. **Staging:** every moment shows exactly what the narration is saying, no earlier and no later; the characters act it.

### Camera & Scene Motion

Stage 4 (`04_animation/shot_plan.md`) maps camera and layer motion directly to the aligned voice beats (`data/timeline.js`):

- **Motivated motion:** follow an action, reveal hidden context, push in for detail, or pull out for scale. Ease transitions cleanly; never oscillate idly.
- **Land cleanly & stay alive:** arrive just ahead of key words so the eye reads before the explanation hits, keep ambient visual life (`motion_density >= 0.95`), and avoid dead holds over `1.0 s` (`max_hold`).
- **Clear transitions:** use continuous camera/world moves, action cuts, locked lighting shifts, push-throughs, match cuts, or physical wipes—never repetitive blurry swishes.
- **Visual continuity:** consistent object scale, screen direction, and spatial positions across cuts so the viewer never re-orients blindly.

## 4. The look

| Layer | The rule |
| --- | --- |
| **World** | Bespoke HTML/CSS/SVG/Canvas/GSAP stage (and Three.js where 3D depth serves the explanation). Rich, clear geometry, strong foreground/background hierarchy, textured atmospheric depth. |
| **Light** | Clear key-fill lighting separation; emissive accents where objects emit light (`finish.css` / SVG glow). **At least 2 light or palette mood states carrying the turn.** |
| **Characters & Props** | Bespoke code-drawn vector characters or tactile schematic objects tailored to the story—clean silhouettes readable at phone scale. |
| **Acting & Timing** | Expressive motion arcs with anticipation, follow-through, and settle timed directly to `words.json` / `data/timeline.js`. |
| **Explanations** | Animated cleanly in context on crisp visual surfaces or diagrams—never dense slides. |
| **VFX** | Grounded particles, light reveals, sweeps, or shader motion with narrative cause (`cc-finish` grain & subtle vignette optional). |
| **Colour** | Palette designed per episode in `02_script/direction.md` (`scenes/ep/look.css`), using one clear accent per beat for callouts and caption highlights. |
| **Text** | Captions pinned via `render/brand/captions.js`. Labels concise (<= 3 words), legible at phone size, clear of the caption band. |

`render/brand/` provides typography (`tokens.css`), `captions.js`, `finish.css`, and seeded determinism (`cc-runtime.js`).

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

- **The voice** is generated once from the locked script (`cog-voice cast`), verified via `cog-align`, and synced cleanly into `04_animation/scenes/data/timeline.js`.
- **One music bed carried through the whole Short**, designed in `03_audio/cues.json` (custom procedural score or licensed CC0 library track cut on bar lines), ducked `>= 8 dB` under voice.
- **SFX:** synced crisp sound impacts matched within `±80 ms` of visible animation hits, never masking spoken words.
- **Ambience & J-cuts:** `0.3–0.5 s` ambience leads across location shifts where applicable.
- **The channel motif** (`src/cogandcode/audio/identity.py`) lands cleanly on the turn or loop.
- **The mix:** `−14 LUFS` integrated, true peak `<= −1 dBTP`, zero masked spoken words.

## 7. What the checks measure

Automated QA measures technical reliability and engagement motion after the single delivery render ([architecture](../architecture.md#3-quality-bars-each-one-is-measured)):

| Area | Target | Tool |
| --- | --- | --- |
| Story & Clarity | One-sentence cold comprehension, crisp `<= 2.0 s` hook, zero unexplained jargon | `cog-script`, `viewer` (1 pass) |
| Voice & Alignment | Clean local `faster-whisper` transcript fidelity + accurate `words.json` timings | `cog-align` |
| Sound & Masking | `-14 LUFS`, `<= -1 dBTP`, healthy stereo width, zero masked words | `cog-audio render`, `cog-qa` |
| Engagement Motion | `max_hold` (no static hold `> 1.0 s`), `motion_density >= 0.95`, `sfx_visual_sync >= 80%` | `cog-qa` |
| Safe Zones & Caption Sync | `hf check` 0 errors, caption words within `40 ms`, zero remote URLs, all assets registered | `hf check`, `cog-qa` |
| Delivery Spec & Review | `1080×1920`, `30 fps`, no black/frozen frames, creative craft & dossier accuracy | `cog-spec`, `cog-qa`, `frame-reviewer` (1 pass) |

The human judgment no machine provides comes cleanly in **one cold pass** from `viewer`, `frame-reviewer`, and the owner's three touchpoints.
