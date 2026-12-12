# The production workflow after the changes (v5)

Date: 2026-12-11. Status: **the defined workflow, before implementation.** It puts the approved
[animation architecture](2026-12-11-animation-architecture.md) and the [v5 studio proposal](2026-12-11-pipeline-v5-studio.md) into practice, and fixes
the causes in [why the videos fail](2026-12-11-why-the-videos-fail.md). Nothing here is built yet. §9 gives the build order.

## 1. The idea in four sentences

1. There are two lines of work:
   - the **studio**: a library of cast, sets, motion, sound and tools, built once and improved with every Short;
   - the **episode line**: one Short at a time, assembled mostly from that library.
2. Every Short is written twice: once as words (the script) and once as pictures (a **shot script**, a short data file that
   says, beat by beat, who is where, doing what, from which camera, with which sound).
3. The picture is **watched as a rough animatic with a free stand-in voice before anything is locked or paid for**. That is
   the step whose absence sank ep003.
4. You touch each Short **three times, for about 5 minutes in all**: pick a pitch, watch the animatic, approve the final.
   Everything else is done by the AI producer, checked by machines and by reviewers who come to it cold.

## 2. Who does what

| Role | Who | Does |
|---|---|---|
| **Producer** | Claude Code main session, one per Short | Story, script, shot script, animatic, sound plan, animation polish, fixes, every gate, every paid or public action, `notes.md` |
| **Director engine** | Code (built in phase 1) | Compiles the shot script into HyperFrames scenes: places the cast and sets, plays acting presets, moves the camera, triggers VFX and SFX, times the mouths |
| **Researcher** | Antigravity (Gemini) | Gathers candidate true stories and the evidence dossier |
| **Viewer agent** | Claude subagent, starts cold | Reads the script as a newcomer: retells it, marks where it gets lost or bored |
| **Frame reviewer** | Claude subagent, starts cold | Reviews the draft render frame by frame, with a time and a fix for each issue |
| **Gemini watch** | Antigravity, advisory only | Watches the animatic and the draft (pictures at about 1 frame/s) and says what it understood and where it got confused. It has no vote at any gate. |
| **Machine checks** | Code | Structure, motion, lip sync, framing, loudness, captions, facts, licences |
| **Thumbnail, metadata, retro** | Antigravity | As today |
| **You** | Owner | 3 touchpoints per Short; spending or public decisions outside the plan |

## 3. The studio (built once, grows with every Short)

| Library | What is in it | Where it comes from |
|---|---|---|
| **Look bible** | Palette, light recipes (dawn, day, dusk, night, interior), lens and post settings, caption style | Ours, extended from phase 0 and the house style |
| **Cast** | 4–6 recurring characters, plus a generator for extras (ages, eras, jobs, clothes). Each has a face system (14+ expressions), a body rig, walk and gesture sets, and **a fixed voice** | Art from the source chosen in step B; voices made once with ElevenLabs Voice Design |
| **Sets** | Streets, a city and aerial view, interiors (home, office, lab, workshop, factory), period dressings, nature | Kenney, Quaternius and Poly Haven CC0 kits, assembled by us |
| **Acting presets** | About 40 named actions: walk to a mark, stop, turn to camera, point, shrug, double take, laugh, panic, think, explain, sit, pick up, give, fall, celebrate. Each is timed with the animation numbers (anticipation, overlap, holds) | Quaternius UAL motion (CC0) and/or our 2D rig, per the bake-off winner |
| **Camera presets** | Track, push-in, pull-out reveal, crane, out-and-back, locked-off with drift, insert, whip. Each obeys the speed bands and "lands before the word" | Phase 0 camera engine plus the kit's measured numbers, as defaults |
| **VFX presets** | Rain, snow, dust, smoke, sparks, fire glow, light shafts, depth of field, bloom, speed lines, impact frames, screen shake, glints, paper and ink transitions | Code (Three.js particles and shaders; GSAP and canvas for 2D) |
| **Insert toolkit** | The 2D house style for "how it works" cutaways; LaTeX → SVG → GSAP for formulas; count-ups and one-number reveals; Manim for rare cases | Existing house style, MiKTeX and GSAP plugins (installed) |
| **Sound** | **SFX:** human-recorded CC0 and royalty-free libraries, tagged (footsteps per surface, cloth, doors, impacts, crowd, city, rain, room tones), plus the existing procedural kit. **Music:** a curated set of human-composed tracks tagged by mood and tempo, with the existing procedural score kept for stings and as a fallback | Libraries curated once, each file's licence recorded; the YouTube Audio Library for music (you sign in once during phase 1) |

The library is why a Short can be made in about a day: most scenes are **arranged and acted**, not drawn from scratch.

## 4. The episode line, stage by stage

The stage numbers stay as they are today (1–10). The new steps sit inside stages 4 and 5.

| # | Stage | Who | Output | Gate / check | Paid? |
|---|---|---|---|---|---|
| 1–2 | Channel brief, pillar | automatic | the run plan | — | no |
| 3a | Candidate stories | Antigravity | 6–8 scored true stories with evidence | the hard story filters (§5) | no |
| 3b | Pitches | producer | 3 one-sentence pitches, each with its **signature shot** | — | no |
| ★ | **Touchpoint 1: pick a pitch** | **you, ~1 min** | `topic_pick` | | |
| 3c | Dossier | Antigravity | sourced claims (2+ independent sources) | the producer spot-checks the twist's claims | no |
| 4a | Story and script | producer | `story.md`, `script.md` | viewer agent, cold (≤2 rounds) | no |
| 4b | Shot script | producer | `shots.yaml`: every beat → method, set, cast, action, camera, VFX, SFX | engine validation: every beat showable from the library or flagged as a build | no |
| 4c | **Animatic** | producer + engine | 540×960 rough cut with the **local stand-in voice**, real sets, cast, blocking, camera, timing and temp captions | machine checks; Gemini watch (advisory); frame reviewer on the animatic (≤2 rounds) | no |
| ★ | **Touchpoint 2: watch the animatic** | **you, ~2 min** | approval = `script_lock` and the go-ahead for the paid voice | | |
| 5a | Voice | producer | narrator and character lines, **generated once** from the locked script (`cog-voice`) | voice preflight; local transcript check (faster-whisper) | **yes, once** |
| 5b | Alignment and retime | engine | word and phoneme times (whisperx); shots retimed to the real voice; mouth tracks | lip-sync score | no |
| 5c | Sound | producer + engine | SFX placed automatically from shot events; music cut to length on bar lines; ambience per set; mix | mix report: −14 LUFS, ducking ≥8 dB, no masked words | no |
| 6a | Build | engine + producer | scenes at full quality; the producer hand-polishes the signature shot and key acting beats | `hf check` | no |
| 6b | Draft render and review | producer | `draft.mp4` (1080×1920, 30 fps) | motion gate, framing check, lip-sync score; frame reviewer (≤2 rounds); Gemini watch | no |
| 7 | Thumbnail | Antigravity (alongside 6) | `thumbnail.jpg` from real frames | `cog-thumb check` | no |
| 8 | QA and delivery | producer, automated | one delivery render, `final.mp4` | `cog-qa`; a brief look at a contact sheet | no |
| 9a | Metadata and packet | Antigravity, then producer | title, description, tags, slot; every claim checked against the dossier | publish dry run | no |
| ★ | **Touchpoint 3: final approval** | **you, ~2 min** | `final_approval` | | |
| 9b | Upload | producer | scheduled private upload with `publishAt`, **once** | — | public action |
| 10 | Retro (48 h, 7 d) | Antigravity | metrics, the retention curve **mapped to shot IDs**, learnings | feeds the story filters and the pacing A/B | no |

## 5. How each part works

### 5.1 Research and story selection (stage 3)
Antigravity gathers candidates. Each one must pass **hard filters** before it can be pitched:
1. A real person (or group) with stakes.
2. One concrete, strange, **showable act or object** ("he poured oil on the sea").
3. A hidden reason that the ending reveals.
4. **A picture test**: its signature shot can be staged from the studio library, or built in at most a day.
5. At most one number needed to understand it. No puzzles, paradoxes or textbook explanations.
6. At least 2 independent sources.

The producer turns the top 3 into one-sentence pitches, each with its signature shot, and you pick one. If the run is set
to automatic, the producer picks the strongest; the default is to ask you, because story choice is where the most value
is decided and it costs you a minute.

### 5.2 Script and shot script (stage 4)
The producer writes `story.md` (the beats: hook act → stakes → escalation → turn → reveal → payoff on the last word) and
`script.md` (narration and character lines). The **viewer agent** reads the script cold and retells it. If it can't, the
script is rewritten (at most 2 rounds).

The producer then writes the **shot script**: about 100 lines of data. A short example:

```yaml
- beat: hook
  say: "In 1883, a captain poured oil onto a storm."
  method: characters-3d          # from the method table
  set: ship-deck-night           # VFX preset: storm-rain
  cast: [captain]
  act: captain.pour(barrel, sea) # acting preset
  camera: low-track -> push-in(captain.face) lands_before: "storm"
  sfx: auto                      # waves, rain, creak, pour
  music: tense-low
```

The engine checks that every beat can be built from the library. Anything it can't build is flagged as a custom build for
the producer, so gaps surface **before** time is spent.

### 5.3 The animatic: the new heart of the workflow (stage 4c)
- The engine compiles the shot script at preview quality (540×960, simple light). It takes a few minutes, not hours.
- A **free local stand-in voice** (Windows speech) reads the script, so the timing is real. It is never published.
- Machine checks run: every beat on screen, the subject in frame, captions inside the safe area, the camera in its speed bands.
- **Cold viewers**: the frame reviewer looks at the animatic as pictures, and Gemini watches it and retells the story. If either
  can't follow the story, the producer fixes the words or the shots now, while that is still free.
- **You watch it** (about 2 minutes). Your approval locks the script and authorises the one paid voice generation. Changes at
  this point cost nothing.

### 5.4 Voice and character voices (stage 5a–b)
- The narrator voice and each cast member's voice are fixed. The cast voices are made once with Voice Design in phase 1, so
  episodes don't pay to design voices.
- Generated **once** from the locked script. About 700 credits for a 60 s narration (ep003 used 693), plus a little for a
  few character lines.
- whisperx aligns every word and phoneme. The engine retimes the shots so cuts and camera landings stay on their words, and
  builds mouth tracks (closed lips on m/b/p, held for at least 2 frames). Lip sync is scored automatically against the alignment.

### 5.5 Sound: SFX and BGM (stage 5c)
- **SFX are automatic.** The shot script already knows every event (footsteps from walk steps, the door, the pour, a camera
  swoop, an impact frame), so the engine places a matching sound from the tagged library. The producer adds or removes
  sounds for emphasis.
- **Ambience** comes with the set (rain, city, room tone).
- **Music**: the producer chooses a track by mood from the curated library. The engine cuts it to the Short's length on bar
  lines, puts the reveal on a downbeat, and ducks it under the voice. The procedural score remains for stings and as a fallback.
- The existing mix rules and report stay: −14 LUFS, −1 dBTP, ducking of at least 8 dB, no SFX masking a word.

### 5.6 Animation and VFX (stage 6)
- The engine compiles the shots at full quality.
  - Characters play acting presets with faces that change expression just before their words, blink, breathe, and settle.
  - The camera lands before the word.
  - VFX presets fire from the shot script.
- The producer spends their time where it shows: the **signature shot** and the 2–3 key acting moments, hand-tuned.
- **Draft render**: 1080×1920 at 30 fps, about 7 minutes for 60 s.
- Checks, in order:
  1. Machine checks (`hf check`, the motion gate, framing, lip sync).
  2. The **frame reviewer**, starting from a contact sheet and the flagged times.
  3. The Gemini watch, advisory.

  The producer fixes every blocker and major. At most 2 review rounds, then it goes to you.

### 5.7 QA and delivery (stage 8)
One delivery render, `cog-finalize` (picture plus mix), then `cog-qa` (duration, loudness, captions, black or frozen
frames, file specs). The producer takes one brief look at a contact sheet and the first second at phone size. No new
judgement happens here: that came earlier.

### 5.8 Approval and publishing (stage 9)
Antigravity writes the metadata. The producer checks every claim against the dossier and runs the publish dry run. **You
watch the final video** and glance at the thumbnail, title and slot. On your yes, the producer makes **one** scheduled
private upload. YouTube makes it public at the slot.

### 5.9 Learning from real viewers (stage 10)
At 48 hours and 7 days, the retro pulls views, average percentage viewed, the swipe-away rate and the **retention curve**.
Because every second of the video maps to a shot ID, a drop in the curve points to a specific beat ("viewers left during
the explanation at 0:22"). Those learnings update the story filters, the pacing A/B test and the acting and camera
defaults. This is the real-audience feedback the earlier pipelines lacked.

## 6. How the stages hand over

- **The shot script is the spine.** It grows from words (4a) → staged beats (4b) → animatic (4c) → retimed to the real voice (5b) →
  sounds attached (5c) → full scenes (6) → retention mapping (10).
- **State** lives in the database through `cog` (stages, gates, claims, usage). Creative files live in `episodes/<id>/`.
  `notes.md` holds the one next action, so any fresh session can resume.
- **Cold reviewers never see the producer's intentions**, only the artefact, so they judge it as a viewer would.
- **Loops are capped**: each review has at most 2 rounds. Minor findings are fixed without a re-check. Anything still open goes to you.

## 7. When you are involved, and when you are not

| You are asked | You are not asked |
|---|---|
| The 3 touchpoints: pitch (~1 min), animatic (~2 min), final (~2 min) | Technical choices: tools, methods, camera, animation, sound, fixes |
| Any spend outside the plan (for example, a commissioned cast or a paid tool) | Re-dos inside the plan, review rounds, renders |
| Any public action outside the approved schedule | Licence and asset choices inside the policy (they are recorded) |
| A review still failing after 2 rounds | Reviews that pass |
| A once-only setup during phase 1: signing in to the YouTube Audio Library | Downloads already approved by name |

With "no review needed" in a run, touchpoints 1 and 2 become automatic and only the final approval remains. The default is to
keep all three, because they are cheap and they catch what machines miss.

## 8. Budget per Short (targets, to be measured in the pilot)

| Resource | Target | Why it stays low |
|---|---|---|
| ElevenLabs credits | about 700–900, once | One generation from a locked script; animatics use the free local voice; cast voices are designed once |
| Antigravity | about 7 calls (research 2, thumbnail 1, metadata 1, watches 2, retro 1–2) | Covered by the existing subscription |
| Claude | 1 producer session; viewer (small); frame reviewer started from contact sheets | Library reuse means less code per Short; the animatic catches problems before expensive builds |
| Renders | animatic ~3 min, draft ~7 min, delivery ~7 min | Three.js in HyperFrames at 30 fps; no Blender |
| Your time | about 5 minutes | 3 touchpoints |
| Producer time | about 1 working day | Most scenes come from the library |

At about 700–900 credits a Short, the remaining 30,203 credits cover roughly 33–43 Shorts before the plan resets.

## 9. Building it (nothing starts until this document is read)

| Step | What | About | Your part |
|---|---|---|---|
| **A. Story pilot** | Run the front half of the new workflow on a real story: filters → 3 pitches → script → shot script → **animatic with the stand-in voice**, using the phase 0 world and the current rig. No paid voice, no upload. Also run the overdue ep001 retro (and ep002's on 14 Dec) for audience data. | 2–3 days | Pick the pitch; watch the animatic; your verdict |
| **B. Art sheets** (alongside A) | The same 4 characters × 6 expressions from (a) our painter, time-boxed to 1 day, and (b) Open Peeps CC0. The producer picks, using the viewer and Gemini. | 1–2 days | Optional veto when shown the pick |
| **C. Bake-off** | One 15 s story beat: lit 2D cards in 3D against 3D bodies with drawn faces, using the chosen art. Automated sync and motion scores, a full-length render and cost test. | 2–3 days | Watch both (1 min) |
| **D. Phase 1: build the studio** | Director engine and shot-script compiler; the character system (cast, faces, rig, walks, life layer, lip sync); sets; acting, camera and VFX presets; the SFX and music libraries with automatic SFX; checks (motion, framing, lip sync); reviewer prompts; stage contracts; skills, AGENTS.md and docs rewritten | 3–4 weeks | Sign in once for the music library; milestone looks (optional) |
| **E. Acceptance Short** | The first full Short through the whole workflow | 1–2 days | The 3 touchpoints |

**Changes to the written rules at implementation** (all approved on 2026-12-11):
- AGENTS.md rule 1: licensed, human-made CC0 and royalty-free assets are allowed, with licences recorded; AI-generated media stays banned.
- Antigravity may watch the animatic and draft as an advisory viewer.
- The animatic gate comes before `script_lock`.
- The local stand-in voice is allowed for animatics.
- Delivery moves to 30 fps.
- The creative bible's pace and hook rules become A/B tests.

**Git:** commits are made only when you ask. Each uses repo-local `user.name manishborikar92` and `user.email manishborikar92@gmail.com`, carries no Claude co-author line, and is verified afterwards.

## 10. What could still go wrong, and where the workflow catches it

| Risk | Caught by |
|---|---|
| A story that can't be followed | The viewer agent at 4a, cold viewers and **you** at the animatic, before any spend |
| A story that can't be shown | The picture test at 3, and the shot-script validation at 4b |
| Stiff or lifeless characters | The bake-off (C), acting presets with the animation numbers, the frame reviewer, retention dips at 10 |
| Characters that look like someone else's channel | The distinctness check during step B |
| Bad lip sync | The automated sync score against the whisperx alignment |
| Camera faults (the subject out of frame, a crane that is too fast) | The framing check and motion gate, computed by the engine from where each character sits in the frame |
| Overspending credits | One voice generation from a locked script; animatics free; the usage line in `notes.md` and the retro |
| The pipeline itself not working | The pilot (A) and the acceptance Short (E), before cadence resumes |
