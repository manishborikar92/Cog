# Why Short #1 came out good-but-basic, and how to fix it at the root

**Status:** proposal, waiting for owner approval. Nothing in sections A–G has been implemented. Section H lists the separately approved changes made on 2026-12-09.
**Revision 2 (2026-12-09):** visual direction is now autonomous (section A). The agent researches visual storytelling and references itself, so no reference videos are needed from the owner.
**Evidence base:** episode `2026-12-09-ep001-next-short` ("This Ice Won't Shatter"), its files (`03_research/`, `04_script/`, `06_animation/`, `07_qa/`), and the standards and skills that produced it (`docs/creative/*`, `docs/standards/qa-standard.md`, `.agents/skills/*`, `render/families/illustrated-diorama/family.json`).

## The one-paragraph diagnosis

The pipeline is built to produce a **valid** Short, not a **great** one. Every stage's "done when" is a contract check: files exist, facts are sourced, the hook is under 2 s, captions are in sync, and loudness is -14 LUFS. Nothing at any stage measures whether a viewer will care, whether the picture is beautiful, or how it compares with the Shorts we compete against. Three structural facts then cap the quality:

- One agent researches, writes, directs, builds and self-reviews in a single same-day pass.
- The animation starts from raw SVG primitives every time, so the effort goes into geometry rather than motion and staging.
- The QA bar is compliance, so a basic video passes with 0 major findings.

The result is exactly what we got: correct, clean, sourced and forgettable.

## Root causes by stage

### 1. Research and topic selection

| What happened | Root cause |
| --- | --- |
| The topic was called "trending" because of one press release (ScienceDaily, 1 Dec 2026). No signal of audience demand was collected. | The rubric (`curiosity, visual, evidence, freshness, originality, feasibility, policy`) has **no demand criterion**. Every score is the researcher's own opinion, with no evidence attached and no independent scorer. The scores were inflated (all 8–9s, 87.5/100), so they discriminate nothing. |
| The most engaging material in the topic was left on the table: the U-boat war in the mid-Atlantic "air gap" (the real stakes), Geoffrey Pyke the eccentric inventor, the famous demonstration where a bullet shattered ice but bounced off pykrete, and the prototype in Canada that took three summers to melt. | The researcher skill defines quality as **mechanism-first plus two sources**. It asks for "the mechanism, numbers, claims, myths, visual notes" and never for **story assets**: a protagonist, a conflict, stakes for the viewer, an anecdote or a set-piece image. Claim 25 (the bullet demo) was dropped as low confidence, even though the writer skill allows it when framed honestly ("the story goes…"). |
| We picked the topic with the best facts, not the one with the best story. | Selection asks "can it be explained and animated?", never "will someone stop scrolling for it, and why?" |

### 2. Story and script

| What happened | Root cause |
| --- | --- |
| **The hook was weak.** "This ice won't shatter" over a cube in a press is a statement about an abstract object. The strongest line we had, *"In WWII, Britain tried to build an aircraft carrier out of ice"* (our own Friends Test), was spent on beat 2. | The hook gate checks **form** (≤ 2 s, motion, no greeting), not **strength**. Nothing forces the Friends Test sentence, the thing that makes people say "wait, what?", into frame 1. |
| **It had two stories in 54 s** (1943 and 2026), in 10 beats of about 5 s, each a new set. No moment had time to land or build. | The 6-step arc is applied as a fill-in template: one fact per slot. Nothing requires one throughline, escalation, or room for a single big moment. |
| **There were no stakes and nobody to care about.** "Britain designed a warship" is a premise, not stakes. There is no person and no danger: ships were being sunk, and they needed an airfield that could not be sunk. | "Stakes" is a slot label with no test. The cast rule ("characters only when they make the story clearer") defaults to **none**. |
| **The narration is dense:** 125 words in 54 s, with almost no silence for impact. | The budget is 155 wpm, the maximum for comprehension, and it is used as a target. Visual moments get no reserved time. |
| **The ending promises a video that doesn't exist** ("Next: Arctic buildings…"). | The loop rule is technical (the last frame flows into the first), not emotional. |
| **There was a single draft.** No alternative angles or hooks were written, and nobody read it fresh before the lock. | The writer skill produces one script and grades it itself. The owner sees text only, never pictures, at `script_lock`. |

### 3. Creative direction

| What happened | Root cause |
| --- | --- |
| **The video is dark navy throughout:** small objects in the middle of empty dark space, and a low-energy palette. | We took the family's default "paper diorama at night" without asking what this story needed: a vast ship on a grey Atlantic, cold daylight, scale and drama. The family's own `best_for` is pillar C, not A. |
| **The composition repeats:** "isometric box on a plinth with a label" appears in B01, B03, B04, B05, B06 and B09. | The style brief is a table of beats, not a **visual plan** with an energy curve, shot variety and set pieces. Nothing checks compositional repetition within a Short. |
| **The family rules cut energy:** no glow, no particles, no gradients inside shapes, no light effects. | The rules were written to avoid "AI slop". Applied to everything, they also remove atmosphere, light and spectacle, which carry a lot of the emotion. |
| **There was no quality target.** | There is no reference set of best-in-class Shorts and no measurable visual bar (shot length, motion density, faces, set pieces). The "brand core" defines identity, not excellence. |

### 4. Animation

| What happened | Root cause |
| --- | --- |
| **The motion pattern was "tween in, then hold".** Each beat is one shot of about 5 s, with few camera moves, no cuts inside a beat, and little secondary motion. | **No motion standard exists** (maximum hold, shot length, secondary motion, impact on every hit). The QA "craft" test says only that "nothing is static for long". |
| **There were no characters and no faces at all.** | No reusable character rigs exist. Building one from scratch is expensive, so it was skipped. Faces are the strongest attention driver on the platform. |
| **The "2.5D" was isometric boxes plus parallax planes.** It was thin and toy-like, with no real depth or lighting. | No 3D or lighting pipeline is used by default: Three.js is allowed but off (`needs_three: false`), and SVG has no lighting model. |
| **1,266 lines of bespoke SVG code were written for one 55 s video**, and none of it is reusable. | There is **no asset library**: no ships, people, ocean, lab, microscope, shatter FX, fog, water or sky. Each episode starts from zero, so the quality ceiling is "what one session can draw", and it never rises. |
| **The visual review was done by the builder.** | The animator skill's "review frames" step is self-review against the brief and the rules. Stage 7 QA is fresh but checks compliance. |

### 5. Audio

| What happened | Root cause |
| --- | --- |
| **A generic premade voice with flat, trailing delivery.** The word "ice." came in 17 dB under the words around it and needed a clip-gain rescue. | There is no designed Cog voice yet (a known stand-in), no voice direction (performance tags, emphasis, pacing), and no take selection. One paid run, accepted as is. |
| **A generic procedural BGM preset and thin synthesized SFX.** | The audio kit has presets but no scoring to the story: no emotional arc or musical hit points written into the script. The QA bitrate failure also showed the mixes are nearly mono, with no width or space. |

### 6. Workflow

| What happened | Root cause |
| --- | --- |
| **The first Short ran research through publish in one session on one day**, with a context compaction in the middle of the build. | The prompt asked for it, and the pipeline has no minimum production time. The strategy's buffer of 1–2 finished Shorts doesn't exist yet. |
| **The voice was locked before any picture was designed,** so the animation had to fit a fixed timing. | The order is script, then voice, then animation. The animatic path exists but is optional. Pictures serve the words, never the other way round. |
| **Every gate is a validity gate.** | `cog validate` contracts, the script gates and QA severities define "done" as correct. No gate asks "is this the best version?" |
| **Time went into tooling:** encoder bitrate floors, closing QA findings, label-overlap fixes, caption paging. | These are rough edges in the system. Each fix is small, but together they eat the time that should go into craft. |

## The improvement plan

The aim is to make excellence a requirement of the system, not of a single heroic session. The changes are in order of leverage; each names the files it touches.

### A. Define the bar autonomously (do first; everything else measures against it)

*Revised at the owner's request: the pipeline must set its own creative direction. It must not wait for the owner to supply reference videos.*

1. **A living visual playbook, researched and maintained by the agent:** `docs/creative/visual-playbook.md`, written by a new **visual-researcher** skill. It runs once to build the playbook, then refreshes it every 10 Shorts or monthly.
   - **Craft principles,** from established visual-storytelling knowledge: shot grammar, staging and silhouette, the 12 principles of animation, camera language, colour and lighting for mood, kinetic type, and retention structure for short-form. Each principle becomes a rule we can check ("the subject fills ≥ 40 % of the frame in hero shots", "a new visual idea every ≤ 2 s").
   - **Study of real references when needed.** The agent finds high-performing Shorts in our niche itself, through the YouTube Data API (`cog-yt` search: view velocity, duration, titles and thumbnails over the last 90 days), and views them in the browser when a closer look helps. It records only abstracted patterns: hook type, shot rhythm, when the first face appears, set-piece spacing, palette and lighting, payoff type.
   - **Limits:** nothing is downloaded, copied or traced. No specific video is imitated. It is the same zero-AI, original-only rule as today.
2. **Measurable targets,** in a `quality-bar` section of the playbook. They start from the research, then are **re-calibrated from our own retention data** at every 48 h retro (step 20). Starting points:
   - average shot length ≤ 2.0 s, and no hold over 1.0 s;
   - camera or subject motion in every frame;
   - a human or character stake by 5 s;
   - one "wow" set piece every 12–15 s;
   - narration ≤ 130 wpm, with planned silences on the big moments.
3. **Per-episode creative direction, chosen by the agent.** At the start of visual development (step 10), the animator writes `06_animation/direction.md`. It covers:
   - the story's mood and energy curve;
   - the playbook principles it applies;
   - when the story calls for it, 2–3 abstracted reference patterns researched for *this* topic (for example "WWII-era propaganda poster palette" or "documentary scale reveal");
   - the family, palette and lighting chosen for this story, not the default.

   The art-director subagent (step 12) grades the direction against the playbook. **The owner is never required.** You can still redirect any episode, and you'll see the direction in the approval packet.

### B. Research: find stories, not only mechanisms

4. **New rubric** in `researcher/SKILL.md`, `cog topic add` and the scoring weights:
   - add **story** (protagonist, conflict, stakes), **spectacle** (an iconic image we can animate) and **demand** (evidence: view counts of competitor Shorts on the same subject, search interest, comment requests);
   - every score must cite its evidence;
   - lower the weight of self-judged freshness.
5. **Independent scoring:** a fresh subagent scores the top 5 blind, so the researcher doesn't grade its own picks.
6. **A story-assets section in the dossier:** protagonist, antagonist or obstacle, stakes in the viewer's terms, the best anecdote (low-confidence ones allowed, framed honestly), the iconic image, and the most surprising number.

### C. Script: angles, hooks and stakes, judged by someone else

7. **Three angles, five hooks each** (`writer/SKILL.md`, `storytelling.md`). An independent "scroll panel" subagent ranks them blind and predicts the swipe point. At `script_lock` the owner sees the top two (pause mode); with "no review needed" the panel's top pick goes ahead, so nothing waits on the owner.
8. **New script gates:**
   - **Hook strength:** the Friends Test sentence, or something stronger, is in frame 1.
   - **Stakes:** say why a viewer cares in one sentence.
   - **Escalation:** each beat opens a new question.
   - **One story.**
   - **No teaser for a video that doesn't exist.**
9. **Word budget** down to about 120–130 wpm, with silences written into the script. A 50 s Short is about 100 words, not 125.

### D. Visual development before the build: pictures before voice

10. **A visual development step at the end of stage 4** (`animator/SKILL.md`, `conductor`):
   - a shot list of 25–40 shots for a 50 s Short;
   - three key frames rendered as code-drawn stills (hook, twist, payoff);
   - a stand-in-voice animatic, which becomes the default instead of an option.
   
   The art-director subagent grades the boards and the animatic against the playbook before any paid voice. In pause mode you see them with the script at `script_lock`; with "no review needed" nothing waits on you.
11. **The style brief becomes a visual plan.** It holds an energy curve, palette and lighting chosen for the story (not the family default), the set pieces, and a "no repeated composition" check.
12. **A fresh art-director subagent** critiques the direction, the boards and the draft against the visual playbook and the quality bar, separately from QA compliance.

### E. Animation capability: the biggest lever

13. **A reusable asset and motion library in `render/lib/assets/`:**
   - rigged archetype characters (scientist, engineer, sailor, kid) with faces and expressions;
   - vehicles (ship, plane, car);
   - environments (ocean with waves, sky and weather, lab, city, interior);
   - FX (physics shatter, water, fog, smoke, sparks, light rays);
   - camera presets (whip, dolly-zoom, dive, orbit).

   It is seeded with a first batch, and **every episode must add 2–3 assets**. The ceiling then rises with every Short.
14. **Real depth and light:** enable a Three.js 2.5D path for hero shots (lit, with depth, still all code). Revise the family `rules.dont` to allow controlled atmosphere: light shafts, fog, emissive accents, motivated particles. Add one bright, high-energy family for pillar A.
15. **A motion standard** in `brand-core.md` and the QA craft test:
   - every shot has primary motion, secondary motion and camera motion;
   - every SFX hit gets a visual impact (squash, shake, flash or cut);
   - holds are capped at 1.0 s.

### F. QA that grades excellence, not only correctness

16. **An engagement section in `qa-standard.md`, with major severity:**
   - hook strength, judged blind: "would you swipe at 1 s?";
   - stakes clarity;
   - visual variety;
   - **automated motion and shot metrics** in `cog-qa`: frame-difference motion density, held frames over 1 s, shot-change rate, all checked against the quality-bar targets.

   A video like this one would fail as major until it meets the bar.

### G. Workflow and tooling

17. **Production rhythm:** no same-day research-to-publish. Day 1 runs research through the approved animatic; day 2 runs the build, QA and packet. Build the 1–2 Short buffer the strategy already calls for.
18. **A signature Cog voice:** design it once with the owner, write voice direction into the script, and pick the best take per line. This finishes the stand-in decision.
19. **Tooling fixes found in this run:**
   - `cog qa resolve`, to close re-checked findings (stage 7 blocker);
   - a mixer stereo-width stage, so AAC bitrate never undershoots;
   - caption paging that respects phrases ("minus fifteen degrees" stays together);
   - QA's per-word masking check folded into the audio build, so it's caught at stage 5, not 7.
20. **The retro loop:** at 48 h, map the retention curve's drops to beats for this Short and record them as learnings, so the targets in step 2 are re-calibrated against our own data.

### H. Already implemented (owner-approved on 2026-12-09, outside this plan)

These were approved and built separately. They are listed so the plan reflects the current system:

- **Scheduling is YouTube scheduled publishing.**
  - Uploads are private with `publishAt`, and YouTube makes them public automatically.
  - Past slots are refused.
  - The packet says when the video "goes public automatically".
  - `cog-publish verify` confirms the video went public after the slot, and the retro runs it first.
  - The planner now reads "don't publish yet … schedule it for 9:30 PM today" as *hold for approval, then schedule at that slot*, not as "no upload". That misreading is how Short #1 lost its slot.
- **The thumbnail is its own mandatory stage, stage 7** (thumbnail-designer and thumbnail-critic skills, `cog-thumb`, [thumbnail standard](../standards/thumbnail-standard.md), [playbook](../creative/thumbnail-playbook.md)). It superseded the first version, a step inside animation that framed a video still. Stages are now 1–10: QA moved to 8, publish to 9, retro to 10 (migration `003_thumbnail_stage.sql`).
  - Claude Code or Antigravity can run it end to end.
  - A researched brief (audience, promise, emotion, curiosity gap, subject, title pairing) leads to at least 3 distinct concepts. Each is designed as its own static composition, drawn in code and never extracted from the video. The `not_a_frame` check blocks frame grabs.
  - It gets 21 automated checks, then an independent design review in a fresh context against an 11-criterion rubric. Pass: every score ≥ 3, mean ≥ 4, the four click criteria ≥ 4 and honesty 5. There are at most 3 review rounds.
  - The stage 7 contract requires the passing review. QA (8) and publish (9) refuse to pass without the thumbnail, and the title may not repeat the thumbnail's headline.
  - The thumbnail is applied after the upload is registered, so a thumbnail failure can never duplicate an upload.
- **`cog qa resolve`** closes the findings of earlier QA rounds (step 19's first item).
- **The publish helper forces UTF-8 output** from its child processes. A description containing "…" broke it on Windows.

## How we prove it worked

Run the new process on Short #2 (the strong runner-up, "why frozen pipes burst where there is no ice", or a better story-scored pick), then compare it with #1 on:

- the quality-bar metrics (step 2);
- the blind scroll-panel score;
- the 48 h retention ("stayed to watch" and the average percentage viewed) once both are live.

## What I need from you

- Approval of this plan, or the parts of it you want. Nothing in it is implemented yet.
- A go-ahead to revise the family rules (step 14) and to change the production rhythm (step 17).
- One short session to approve a designed Cog voice (step 18). It's the only creative input the pipeline still asks of you. No reference videos are needed: step 1 replaces them.
