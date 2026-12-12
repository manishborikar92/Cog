# Pipeline v5: a small animation studio, not a code generator

**Status:** proposal for the owner's review, 2026-12-11. Nothing in it is built. It follows the [root-cause investigation](2026-12-11-why-the-videos-fail.md) and answers the owner's brief: story and voices first, animation as our strongest area, minimum human intervention and minimum AI cost.
**Evidence:** the three Shorts so far, the current kit and skills, this machine's hardware, and web research (sources at the end). Figures marked *estimate* are unmeasured; phase 0 measures them before anything else is built.

## 1. The decision in one paragraph

Stop asking an AI to **draw** every video from scratch, and start running the pipeline like a small animation studio: **a library of characters, sets, motion, sound and music, built once from human-made, permissively licensed assets, then directed per episode.** The AI writes the story, the script and a short **shot script** (who stands where, what they do, what the camera does, what we hear). A deterministic engine turns that shot script into cinematic 3D animation, rendered locally in HyperFrames with Three.js. The owner makes three quick decisions per Short: pick the story, **watch a rough moving cut** instead of reading a script, and approve the final video. This raises the quality ceiling from "what one AI session can draw with rectangles" to "a lit, art-directed world with real characters", and it cuts AI usage, because the most expensive work today (hand-coding and debugging the picture) becomes data.

## 2. What is fundamentally wrong today

The [investigation](2026-12-11-why-the-videos-fail.md) found five causes: nobody watches the video before the owner, puzzle topics, explanation instead of story, a picture that can only draw diagrams, and words locked before pictures. Underneath them sit four architectural faults:

| Fault | What it does | Evidence |
| --- | --- | --- |
| **The AI is the animator** | Every episode's world is drawn from primitives in new code by a model that can't watch the result. The ceiling is low and the cost is high: most of each run goes into geometry, draw order and overlapping labels. | ep002: about 2,000 lines of scene code; ep003: 600 lines plus hours of fixes; 18 frame-review findings, almost all about legibility |
| **No assets at all** | Professional animation is characters, environments and motion made by artists, then directed. We have none, so a city becomes a diamond of lines and a person becomes a pill. The character rig in the kit has never been used. | the asset policy: "Visuals … 100% code"; "stock footage or photos" banned |
| **A fact engine, not a story engine** | Research produces claims and a numbers table, and the script is assembled from them. A tidy explanation passes every check; nothing builds a character, a want or a scene. | `claims` per line, numbers table, checks on wpm, hook length and loudness |
| **Quality control that can't see or hear** | AI reviewers read text and still frames; the owner is the first real viewer, at the end. The pipeline measures compliance (about 80 automated checks), never comprehension. | the viewer agent passed ep003; the frame-reviewer judged stills |

The two earlier rewrites changed *who* does the work. v5 changes *what* the work is.

## 3. Options considered

| Option | Quality ceiling | AI cost per Short | Fits this laptop | Verdict |
| --- | --- | --- | --- | --- |
| **A. 3D studio in Three.js on HyperFrames, with licensed human-made assets** | High for a stylised look: lit sets, rigged characters with real motion, depth of field, particles | Low (the AI writes data, not drawing code) | Yes: WebGL in headless Chrome on the Iris Xe; render time to be measured | **Recommended** |
| B. Stay code-only, in 2D vector style with SVG character rigs | Medium; characters remain hand-drawn by the AI | High: bespoke drawing code every episode | Yes | Fallback if the owner keeps the "100 % code" rule |
| C. Generative AI video and images | Inconsistent characters between shots; hard to direct | Very high per clip, with retries | n/a | Rejected: cost, consistency, the zero-AI identity and YouTube's inauthentic-content risk |
| D. Blender | The highest (the tool real studios use) | Low | **No:** Intel Iris Xe, 4 cores, 16 GB. Eevee on Intel iGPUs has documented crashes, and Cycles would take hours per Short | Revisit with a discrete GPU or a render farm; option A's assets (glTF) carry over |

The dominant format for animated explainer Shorts (Zack D. Films and its many imitators) is stylised 3D characters in simple, well-lit sets, with a narrator, constant motion and one clear premise. Creators make it from asset libraries, rigged characters and motion clips, not by modelling everything. Option A is that recipe, made automatable.

## 4. The architecture

```
 ┌────────────── built once, grows with every Short ───────────────┐
 │  STUDIO LIBRARY                                                  │
 │  cast · sets · props · motion clips · faces & lip sync           │
 │  camera grammar · lighting & post look · VFX · transitions       │
 │  SFX library · music library · ambiences · overlays (2D)         │
 └──────────────────────────────────────────────────────────────────┘
                 ▲ used by
 per Short:  STORY ─► SCRIPT + SHOT SCRIPT ─► ANIMATIC ─► VOICES ─► FINAL RENDER ─► QA ─► PUBLISH
             (AI)        (AI, one pass)       (engine,    (paid,     (engine)    (auto +
                                               free voice) once)                  AI watch)
 owner:      pick 1 of 3                       watch 60 s                         watch final
```

### 4.1 The studio library (one-time build, then reused)

| Part | What it is | Source (licence) |
| --- | --- | --- |
| **Cast** | 4–6 recurring characters in one consistent stylised look, each with a name, personality and voice; faces with blinks, 5–6 expressions and mouth shapes for lip sync | Quaternius Universal Base Characters and Kenney character packs (CC0), restyled with our own materials; faces drawn by us as textures |
| **Motion** | Walk, run, idle, talk, point, react, sit, carry, fall… blended and retargeted to the cast | Quaternius and Kenney animation sets (CC0); optionally Mixamo's free mocap library (human-recorded; needs an Adobe account) |
| **Sets** | 6–10 dressed environments: street and city, home interior, office or lab, factory, aerial city, sea and sky, historic room, space. Each has named actor marks and camera marks | Kenney City, Suburban, Industrial and Roads kits, furniture and more (CC0); Quaternius nature and buildings (CC0); Poly Haven HDRI skies and PBR textures (CC0) |
| **Look** | One house lighting and post stack: HDRI image-based light, soft shadows, ACES tone mapping, bloom, depth of field, colour grade, grain and vignette. Every pass is a pure function of time, so renders stay deterministic | our code on Three.js; it replaces the "night workshop" product-shot style as the default |
| **Camera grammar** | Named, parameterised moves: push in, pull out, dolly, crane, orbit, tracking shot, whip pan, rack focus, dolly zoom, handheld drift, impact shake | our code (`render/lib/camera.js` and `hero3d.mjs` already cover part of it) |
| **VFX** | Seeded GPU particles (dust, sparks, smoke, rain, snow, fire), shatter, glow, speed lines, impact frames, light shafts | our code (`fracture`, `atmosphere` and `light` exist in 2D; ported to 3D) |
| **Transitions** | Match cut, whip pan, push-through, light flash, iris; chosen per shot change | our code plus HyperFrames registry blocks |
| **Explainer overlays** | The "how it works" moment: an X-ray cutaway, a callout, one number. Used once or twice per Short, never as the whole video | the existing 2D kit and captions |
| **SFX library** | A tagged library (footsteps by surface, doors, machines, impacts, whooshes, crowds, nature) plus our procedural hits and risers | Kenney audio packs and curated Freesound CC0 sounds; our procedural engine |
| **Ambiences** | One room tone per set (city hum, office air, wind, sea) | CC0 recordings |
| **Music library** | 40–80 human-composed tracks tagged by mood, energy and tempo, with marked sections and hit points | the YouTube Audio Library (free for monetised YouTube videos; never claimed by Content ID); tracks that need no attribution first, and CC0 |
| **Voices** | A fixed voice cast: the narrator plus one voice per recurring character | the ElevenLabs Voice Library (as today) |

Every file is registered with its source and licence, as now; the provenance check gains new origin types (`cc0_model`, `cc0_texture`, `mixamo_anim`, `yt_audio_library`). **Generative-AI media stays banned.** Only human-made, licensed assets are added.

### 4.2 Each Short is data, not drawing code

The producer writes a **shot script** of about 60–120 lines, beside the script and in the same pass, so picture and words are designed together:

```yaml
- shot: 3
  line: L04                 # the narration or dialogue it covers; timing follows the voice
  set: city_street_night
  actors:
    - { who: maya, at: mark.crosswalk, do: walk_hurried, look: camera, face: worried }
    - { who: extras_crowd, density: 0.6, do: walk }
  props: [ { add: delivery_bike, at: mark.curb } ]
  camera: { move: tracking, from: mark.cam_low_left, lens: 35, follow: maya, end_push: 0.2 }
  light: { cue: streetlamp_flicker }
  vfx: [ { rain: light } ]
  sfx: auto                 # footsteps, rain and traffic come from the actions and the set
  transition_out: whip_pan_right
  overlay: none
```

A **director engine** (Three.js inside HyperFrames) compiles it into frames: it places actors on marks, blends their motion clips, drives lip sync from the voice, runs the camera move, applies the light cue and VFX, and cuts with the transition. It also **checks the frame mathematically, without looking at pictures:** is the subject in frame, is anything blocking the face, is text in the safe zones, does each shot line up with its line. Only the one signature set piece per Short gets custom code.

This is where the AI savings come from. Today the producer writes and debugs hundreds to thousands of lines of drawing code and judges stills in long loops. In v5 it writes about 100 lines of data that the engine validates instantly.

### 4.3 Sound is designed from the shot script

- **SFX are automatic first:** footsteps come from walk-clip contacts, impacts from collisions and prop events, whooshes from camera whips. A hit on screen always has a sound, and a sound always has something on screen. The producer adds story SFX by hand.
- **Ambience** comes from the set, so every world has air.
- **Music:** the producer picks a track by mood and energy curve. The engine edits it to the picture: cuts on downbeats, a drop before the turn, the final hit on the payoff, and ducking under voices (the existing mixer does the loudness, masking and stereo work).
- **The procedural layer** stays for risers, hits and the channel motif.

## 5. The story engine

### 5.1 Selection: stories, not puzzles

Candidates (from Antigravity, as now) must pass four **hard filters** before any scoring:

1. **A protagonist with a want:** a real person, or "you" in a vivid situation.
2. **It is a scene, not a diagram:** it can be told in one or two of our sets with our cast.
3. **One picture explains it:** at most one number to remember, and no chain of reasoning longer than two steps.
4. **A turn:** an expectation that breaks, with a payoff the viewer can retell.

Then the rubric weights story and emotion highest. The owner picks one of three pitches, each with a single sentence and its key image described in words.

*Examples of what passes:* the engineer whose fix made the flood worse; the delivery rider who finds the hidden trick in their app's routing; the jail designer outwitted by one inmate. *What fails:* Braess's paradox as a network puzzle, register overflow in hex, two stories in one Short.

### 5.2 Writing: a mini-film with characters

- **The shape:** cold open in the middle of the action, the want, the obstacle, the turn (the hidden mechanism, shown), the payoff, the loop. "But… therefore…" between beats, never "and then".
- **Character voices:** 2–4 short character lines plus the narrator. The narrator stays heard and never seen. Characters speak, react and carry the emotion.
- **Action, not explanation:** each beat is written as what we *see happen*. The mechanism gets one explainer overlay at the turn.
- **Voices with performance:** ElevenLabs v3 audio tags for emotion and delivery; text-to-dialogue for natural back-and-forth between characters. Credits are per character of text, so dialogue costs nothing extra over narration.

### 5.3 Facts stay honest, but serve the story

Every factual claim still traces to a sourced claim in the database. Dramatised moments are framed as dramatisation ("imagine you're…", "the story goes…"). The rule is "no false claims", no longer "every line is a claim".

## 6. Quality control that watches and listens

| Check | Who | When | Cost |
| --- | --- | --- | --- |
| Topic filters (5.1) | producer, against the rubric | before pitches | small |
| **The animatic** (the key change) | the engine renders a fast 540×960 preview of the real shot script with a **free local stand-in voice** (Windows speech, or offline Piper TTS); **the owner watches it** | before any paid voice | **0 credits**, minutes of render time |
| **AI watch-through** | Gemini watches the actual video with its sound (it accepts video and audio natively) and answers a fixed protocol: retell it, timestamps where it got confused, dead moments, sync problems, whether the characters read | the animatic and the final render | about 17k Gemini tokens per minute of video (*estimate*: about 258 video + 25 audio tokens per second) |
| Engine checks | framing, occlusion, safe zones, line sync, holds (computed from the 3D scene) | every render | free |
| Technical QA | the existing spec, loudness, masking and provenance checks | final | free |
| Retro | real retention curves mapped to shots | 48 h and 7 d | as now |

The AI watch-through is a filter, not the judge. It still knows most topics, so it can't prove that a newcomer understands. That is why the owner watches the animatic: it is the one human check that matters, and it takes 60 seconds. The `viewer` and `frame-reviewer` agents are retired: they judged text and stills, and they missed exactly what the owner saw.

## 7. The workflow and the human touchpoints

| # | Step | Who | Owner time |
| --- | --- | --- | --- |
| 1 | Plan, preflight | producer | |
| 2 | 6–8 candidate stories that pass the filters | Antigravity | |
| 3 | **Pick one of three pitches** | **owner** | 1 min |
| 4 | Dossier and claims | Antigravity | |
| 5 | Story, script and shot script, one pass | producer (Opus) | |
| 6 | Animatic with the stand-in voice, plus an AI watch-through and one fix pass | engine, Gemini, producer | |
| 7 | **Watch the animatic:** approve, or one line of notes (one revision at most) | **owner** | 2 min |
| 8 | Voices: one paid run, with a transcript check | producer | |
| 9 | Final render retimed to the real voices; music edit, SFX and mix | engine, mixer | |
| 10 | Thumbnail from a posed 3D frame of the cast and set (designed, not a video frame) | Antigravity | |
| 11 | QA: automated, plus an AI watch-through | automated, Gemini | |
| 12 | Metadata and packet | Antigravity | |
| 13 | **Watch the final and approve the slot** | **owner** | 2 min |
| 14 | Upload once; retros later | producer, Antigravity | |

That is three decisions and about five minutes of owner time per Short, the same number of gates as now. The script lock becomes "watch the animatic", which is both faster and the check that actually works. One-time owner decisions: approve the cast, the sets and the look once, from the phase 0 and phase 2 samples.

## 8. AI cost

| | Today (ep003, from its notes) | v5 per Short (*estimate*) |
| --- | --- | --- |
| Claude producer | One very long session: story, mix building, hours of drawing code and still-image fix loops | Story, script and shot script in one pass, plus small fixes. The build is the engine's job. Likely a fraction of today's tokens |
| Claude subagents | viewer ×2 (about 33k), frame-reviewer ×2 (about 200k) | none |
| Gemini (Antigravity) | about 670k tokens (research, with one failed retry), plus the thumbnail and metadata | research, thumbnail, metadata, plus two watch-throughs (about 35k) |
| ElevenLabs | 693 credits | about 700–1,000 credits; dialogue costs the same per character |
| Render | local, free | local, free (3D is slower: measured in phase 0) |

ElevenLabs is not the limit: the plan shows about 30,000 credits remaining this cycle, enough for about 30 Shorts. Claude tokens are, and the biggest Claude cost today, the hand-drawn picture, goes away. The library build is a one-time investment of several sessions. After it, each Short gets cheaper and better, because every improvement to a set, a character or a camera move carries over.

## 9. What changes in the current system

**Keep:** HyperFrames (pinned) as the renderer; the captions engine; the audio mixer, loudness and masking checks; the voice CLI and the one-run rule; the database, gates, provenance and claims; scheduled publishing; Antigravity for research, thumbnails, metadata and retros; retros; the narrator heard and never seen; no generative-AI media.

**Change:**
- the asset policy, to allow human-made, licensed assets (owner decision 1);
- the researcher and writer skills, to the story engine in section 5;
- the script lock, replaced by the animatic gate;
- the export frame rate for 3D, 60 to 30 fps (owner decision 5);
- the creative bible: section 4 becomes the studio look; the rest gets shorter.

**Add:** the studio library, the director engine with its shot-script schema and checks, the music and SFX libraries, the stand-in voice, lip sync, and the Gemini watch-through.

**Retire:** the per-episode drawing code as the norm, the "night workshop" product-shot style as the default look, the `viewer` and `frame-reviewer` agents, and the numeric creative bars as rules (the engine measures them).

## 10. Rollout, with proof before each investment

| Phase | Work | Done when |
| --- | --- | --- |
| **0. Spike** (1 session, no credits) | One Kenney set, one Quaternius character with three motion clips, the post stack and three camera moves, as a 10 s HyperFrames render at 1080×1920. Time the render. Test one Gemini watch-through, through Antigravity if it accepts a video file. | **The owner looks at the 10 s and says go or no-go.** Render time is known; the watch-through works or has a fallback. |
| 1. Engine | The shot-script schema and compiler, actors and marks, clip blending, the camera grammar, the transition set, lip sync from the voice timeline, engine checks, stand-in voice animatics | A 30 s test scene renders from about 40 lines of YAML; checks catch a deliberately blocked face |
| 2. Library | The cast (4), sets (6), VFX in 3D, the SFX and ambience libraries, the music library with tags and sections, the voice cast | The owner approves the cast, sets and look from a one-page sample sheet and a 20 s reel |
| 3. Story engine and docs | Topic filters, the writer and researcher rewrites, the animatic gate in `cog`, the asset-policy and bible edits; delete what section 9 retires | The test suite passes; a dry-run pitch round passes the filters |
| 4. Pilot Short | One Short made slowly on v5, judged by the owner | **The owner rates the story and animation 8/10 or better.** Only then does the cadence resume. |

If phase 0 disappoints, we stop there and decide between option B and better assets (paid packs, a discrete GPU for Blender) before spending more.

## 11. Risks and honest limits

- **The look will be stylised, not Pixar.** Free CC0 packs are low-poly game assets. Lighting, materials, depth of field and camera work lift them a long way, but phase 0 must show whether it is good enough. Affordable paid packs are the next step up, with their licences checked for video use first.
- **Render time on this laptop is unknown.** 3D with shadows and post at 1080×1920 may take tens of minutes per Short (*estimate*). Overnight renders are fine; a discrete GPU would remove the limit.
- **Shared sets could feel repetitive.** We rotate the sets, add new ones over time, and let the story drive. YouTube's policy targets mass-produced, repetitive and reused content, not licensed assets in original stories, but the channel's variety still has to be real.
- **The AI watch-through can't fully replace a newcomer.** That is why the owner's 60-second animatic watch stays.
- **Gemini through Antigravity may not accept video.** The fallback is a Gemini API key (owner decision 4).

## 12. Decisions for the owner

1. **Assets:** allow human-made, permissively licensed assets (CC0 3D models, HDRIs and textures; CC0 and YouTube Audio Library music and SFX; optionally Mixamo motion), while generative-AI media stays banned?
2. **Characters:** a recurring on-screen cast with their own voices? The narrator stays unseen.
3. **The animatic gate:** watch a 60 s rough cut with a free stand-in voice in place of reading the script?
4. **The AI watch-through:** Gemini through Antigravity, or, if Antigravity can't take video, a Gemini API key?
5. **Frame rate:** 30 fps for 3D Shorts, instead of 60?
6. **Go-ahead for phase 0 only:** a 10 s test, no credits, judged by you before anything else is built?
7. **Cadence:** no new Shorts until the pilot reaches 8/10?

## Sources

- Zack D. Films-style process (third-party recreations): [Recapio digest](https://recapio.com/digest/animating-a-zack-d-films-style-youtube-short-complete-process-by-osasart-1), [The 3D Shortcut community](https://www.skool.com/the-3d-shortcut-6963), [Skillshare course](https://www.skillshare.com/en/classes/master-viral-3d-short-form-content-in-blender/2062676702)
- Character assets: [Quaternius Universal Base Characters (CC0)](https://quaternius.com/packs/universalbasecharacters.html), [Quaternius CC0 on OpenGameArt](https://opengameart.org/content/all-cc0-uploader-quaternius), [Kenney City Kit (Commercial)](https://kenney.nl/assets/city-kit-commercial), [Kenney City Kit (Suburban)](https://kenney.nl/assets/city-kit-suburban)
- Textures and skies: [Poly Haven licence (CC0)](https://polyhaven.com/license)
- Music: [YouTube Audio Library help](https://support.google.com/youtube/answer/3376882)
- Lip sync: [Rhubarb Lip Sync](https://github.com/DanielSWolf/rhubarb-lip-sync) (and its [WebAssembly port](https://unpkg.com/rhubarb-lip-sync-wasm@0.1.8/README.md))
- Deterministic Three.js animation: [three.js `AnimationMixer.setTime`](https://jsr.io/@3d/three/doc/~/AnimationMixer.prototype.setTime), [HyperFrames Three.js skill](https://skills.sh/heygen-com/hyperframes/three)
- Voices: [ElevenLabs Eleven v3 cost](https://help.elevenlabs.io/hc/en-us/articles/35869113958801-How-much-does-it-cost-to-generate-using-Eleven-v3), [ElevenLabs API pricing](https://elevenlabs.io/pricing/api)
- Video understanding cost: [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing), [Vertex AI pricing](https://cloud.google.com/vertex-ai/generative-ai/pricing)
- Blender on Intel iGPUs: [Eevee crashes on Intel integrated graphics (T67330)](https://developer.blender.org/T67330)
- YouTube policy: [YPP policies](https://support.google.com/youtube/answer/1311392), [TechCrunch on the July 2026 clarification](https://techcrunch.com/2026/07/20/youtube-clarifies-policies-around-ai-slop-and-upsetting-videos/), [Tubefilter on the inauthentic-content update](https://www.tubefilter.com/2026/07/13/youtube-inauthentic-content-monetization-policy-update/)
- Shorts storytelling (practitioner advice, not studies): [Jenny Hoyos on Creator Science](https://podcast.creatorscience.com/jenny-hoyos/), [Tubefilter, Cracking the code](https://www.tubefilter.com/2022/12/07/cracking-the-code-youtube-shorts/amp/)
