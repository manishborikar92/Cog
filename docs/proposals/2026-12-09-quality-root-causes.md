# Why Short #1 came out good-but-basic, and how to fix it at the root

**Status:** approved by the owner on 2026-12-09 ("Approve all"). Phase 1 (architecture: sections H and I) and phase 2 (quality: sections A–G, except the owner session for step 18) are implemented; see "Implementation status" at the end. Phase 3 measures them on Short #2. Section J lists the changes approved separately earlier that day.
**Revision 2 (2026-12-09):** visual direction is now autonomous (section A). The agent researches visual storytelling and references itself, so no reference videos are needed from the owner.
**Revision 3 (2026-12-09):**
- New **section H, orchestration:** a thin conductor, fresh workers and independent judges, delegated by context weight rather than by stage number.
- New **section I, simplification:** reusable structure and capabilities, with a bespoke look and sound for every episode. The style families, mood presets and other preset systems are removed.
- **Steps 3, 11, 13 and 14 changed** to match section I.
- **New order of work** (at the end): simplify first, then raise quality.
**Evidence base:** episode `2026-12-09-ep001-next-short` ("This Ice Won't Shatter"), its files (`03_research/`, `04_script/`, `06_animation/`, `08_qa/`; QA was stage 7 then), and the standards and skills that produced it (`docs/creative/*`, `docs/standards/qa-standard.md`, `.agents/skills/*`, `render/families/illustrated-diorama/family.json`).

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
| **The visual review was done by the builder.** | The animator skill's "review frames" step is self-review against the brief and the rules. QA (then stage 7, now 8) is fresh but checks compliance. |

### 5. Audio

| What happened | Root cause |
| --- | --- |
| **A generic premade voice with flat, trailing delivery.** The word "ice." came in 17 dB under the words around it and needed a clip-gain rescue. | There is no chosen narrator voice yet (a known stand-in), no voice direction (performance tags, emphasis, pacing), and no take selection. One paid run, accepted as is. |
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
3. **Per-episode creative direction, chosen by the agent.** At the start of visual development (step 10), the director worker (section H) writes `04_script/direction.md`. This file is the episode's north star, and every later stage reads it first. It covers:
   - the audience, the promise, the story's mood and its energy curve;
   - the playbook principles it applies;
   - when the story calls for it, 2–3 abstracted reference patterns researched for *this* topic (for example "WWII-era propaganda poster palette" or "documentary scale reveal");
   - the visual language invented for this story: palette, lighting, type treatment, camera and motion grammar, and set pieces. There is no family to start from (section I);
   - the sound language: the score's key, tempo, instruments and hit points, and the SFX palette.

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
11. **The style brief becomes a visual plan** that sits under `direction.md`. It holds:
   - the shot list with an energy curve;
   - the set pieces;
   - a "no repeated composition" check within the Short;
   - a check against recent Shorts by measured similarity (section I, item 1).
12. **A fresh art-director subagent** critiques the direction, the boards and the draft against the visual playbook and the quality bar, separately from QA compliance.

### E. Animation capability: the biggest lever

13. **A reusable technique library in `render/lib/`, not an asset library.** *(Revised in revision 3: a shelf of finished ships, sailors and labs would become a new preset system and make every Short look alike.)* The library holds capabilities that can draw anything in any style:
   - a character rig with a face and expression system, styled per episode;
   - physics shatter and fracture;
   - water, fog, smoke, sparks and light rays, each parameterised by palette and scale;
   - lighting and depth helpers;
   - camera moves (whip, dolly-zoom, dive, orbit);
   - procedural generators (waves, terrain, crowds).

   Each episode draws its own objects in its own `ep/*.js`, the way ep001 did with `ice.js`, which both the video and the thumbnail designs reused. A piece is promoted into the library only when it is a technique rather than a look. The ceiling rises with every Short, and the look stays unique.
14. **Real depth and light:** enable a Three.js 2.5D path for hero shots (lit, with depth, still all code). The family `rules.dont` list is removed along with the families (section I). Atmosphere (light shafts, fog, emissive accents, motivated particles) becomes a choice in `direction.md`, and the art director judges it.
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
18. **A signature narrator voice:** design it once with the owner, write voice direction into the script, and pick the best take per line. This finishes the stand-in decision.
19. **Tooling fixes found in this run:**
   - `cog qa resolve`, to close re-checked findings (then a QA blocker; done, see J);
   - a mixer stereo-width stage, so AAC bitrate never undershoots;
   - caption paging that respects phrases ("minus fifteen degrees" stays together);
   - QA's per-word masking check folded into the audio build, so it's caught at stage 5, not 7.
20. **The retro loop:** at 48 h, map the retention curve's drops to beats for this Short and record them as learnings, so the targets in step 2 are re-calibrated against our own data.

### H. Orchestration: a thin conductor, fresh workers, independent judges (revision 3)

**The idea evaluated:** when a prompt arrives, the main agent mostly orchestrates, and specialised subagents run the stages.

**For it** (our own evidence):
- **One context can't hold a full run.** Short #1 ran in one context, and it compacted in the middle of the build (root cause 6).
- **Independent judging works.** In the stage 7 run, four fresh critics found problems the designer had missed:
  - lightning bolts that never appear in the video;
  - a headline that spoiled the twist;
  - an honesty problem in concept a.

  Fresh-context QA has the same effect.

**Against it** (research and platform limits):
- **Our pipeline is mostly sequential,** so parallel agents buy little speed.
- **Multi-agent systems cost tokens.** Anthropic reports that agents use about 4× the tokens of chat, and multi-agent systems about 15×. The pattern pays off for breadth-first work that splits into independent parts, and less so when agents need shared context and the steps depend on each other ([How we built our multi-agent research system](https://www.anthropic.com/engineering/built-multi-agent-research-system)).
- **Split agents make conflicting decisions.** "Actions carry implicit decisions": when tightly coupled work is split between agents that can't see each other's reasoning, the results conflict ([Cognition, *Don't build multi-agents*](https://cognition.ai/blog/dont-build-multi-agents)). Our creative stages are coupled: story, picture, sound and thumbnail must feel like one piece.
- **Platform limits:**
  - A Claude Code subagent cannot start its own subagents, so judges must be launched by the orchestrator.
  - A subagent can't talk to the owner, so gates must stay with the orchestrator.

**Verdict:** adopt it, but **delegate by context weight and independence, not by stage number**. There are three roles:

| Role | Who | Does | Never does |
| --- | --- | --- | --- |
| **Conductor** | the main session | <ul><li>the run plan and the gates</li><li>all talk with the owner</li><li>every paid and public action (voice generation, upload, thumbnail swap), each exactly once</li><li>`cog validate`</li><li>launching workers and judges</li><li>keeping the creative north star</li></ul> | heavy production, or reading whole artifacts (except gate packets) |
| **Workers** | fresh Claude subagents, or Antigravity where the routing allows and the prompt asks | one stage's production, following its skill | passing gates, talking to the owner, spending money, publishing |
| **Judges** | fresh subagents, never the worker that made the artifact | blind topic scoring, scroll panel, art director, thumbnail critic, QA | editing artifacts |

**Assignments:**

| Stage | Assignment | Why |
| --- | --- | --- |
| 1 analysis, 2 pillar | **no agent:** `cog` writes both (section I, item 6) | They copy `cog brief` and `cog pillar suggest` into prose. That is deterministic work. |
| 3 research | a worker, plus a blind scoring judge (step 5) | Research is reading-heavy. The scoring must be independent. When the prompt leaves the topic open, 2–3 research workers may explore candidate areas in parallel. This breadth-first fan-out is the case where parallel agents pay off. |
| 4 script and visual development | **one director worker:** story, script, `direction.md`, shot list, key frames and animatic. The scroll-panel and art-director judges review it. | Story and picture are tightly coupled, so one context decides both. `direction.md` then carries those decisions to every later worker. |
| 5 audio | the conductor makes the paid voice call (after `script_lock`, once). A worker does the score, the SFX and the mix. | Paying stays with the conductor. Scoring is creative work that needs `direction.md` and the voice timeline. |
| 6 animation | a fresh worker reads `direction.md`, the boards and the animatic. For long or shot-heavy Shorts (over 60 s or over 30 shots), a lead builds the episode library (`ep/*.js`: palette, objects, set-piece helpers) and one sequence. Then 2–3 shot workers build the other sequences on that library, and the lead integrates them. | This is the heaviest stage, and the one that compacted. Building the library first keeps the look consistent across workers. The fan-out is optional and depends on size. |
| 7 thumbnail | a worker plus the critic judge. It **starts right after `script_lock`**, in parallel with stages 5–6. The frame-similarity check re-runs at QA. | It needs the story and the direction, not the final video. This is the one piece of production work that is truly independent. |
| 8 QA | a judge (fresh), as today | |
| 9 publish | the conductor itself | Publishing is short and public, it needs the owner's approval in the conductor's own context, and it must upload exactly once. |
| 10 retro | a worker | It pulls data and writes the report. |

**Rules that keep the overhead down:**
1. **Hand off through files, not chat.**
   - A worker's brief is one paragraph: the episode id, the stage, the skill, the path to `direction.md` and the gate decisions so far.
   - The worker replies in 10 lines or fewer: done or blocked, the files it wrote, and its open questions.
   - The conductor checks the work with `cog validate` and the stage contract. It never re-reads everything.
2. **One north-star file.** `04_script/direction.md` (step 3) is how coupled creative decisions travel between agents. Every worker after stage 4 reads it first, and a worker that wants to deviate from it reports that as an open question instead of deciding on its own.
3. **One review-loop pattern.** Every review round gets a new judge. The fixes go back to the **same** worker (resumed with SendMessage), so it keeps its context. The round limit comes from each standard. The conductor runs this loop for Claude and Antigravity workers alike, so the stage-specific loop in `agy_run.py` goes away (section I, item 9).
4. **Run things in parallel only when they are independent and write to separate folders:**
   - research fan-out;
   - thumbnail (07) ∥ audio (05) ∥ animation (06) once the voice exists;
   - animation shot workers, but only on a shared library.
5. **Single worker by default.** Fan-out is opt-in by size. Token use will rise compared with today's single session. In exchange, a run never compacts, and every artifact gets an independent judge. Short #2 measures that cost.
6. **Antigravity stays an optional runner,** used only when the prompt asks. It gets the same brief and report contract as a Claude worker, and the same routing limits as today.
7. **Resuming is unchanged.** All state lives in the database and the episode files, so any conductor session can pick up any episode.

### I. Simplify: reusable structure, bespoke creative (revision 3)

**Principle:** the system fixes **process, safety and measurement**. Each episode decides its **look, sound and shape**. Reuse is for *capabilities*, tools that can make anything; it is never for finished looks.

**What stays because it is genuinely reusable:**
- the script format and its parser (`cogscript`), and the storyboard, minus `family_hint`;
- the database, stage contracts, gates, claims and asset provenance;
- the render kit's primitives: `rand`, `springs`, `camera`, `rig`, `particles`, `diagrams` and `counter`, plus the caption engine and the vendored GSAP and Three.js;
- the audio engine: DSP, synths, SFX generators and the mixer;
- the delivery spec, finalize, the QA spec checks and the thumbnail checks;
- the voice, YouTube and publish CLIs.

**What changes:**

| # | What exists | The problem | Change |
| --- | --- | --- | --- |
| 1 | **The style-family system:** <ul><li>5 `render/families/*/family.json` files and `style-families.md`</li><li>the `style_families` table</li><li>`family_hint` in the storyboard</li><li>a BGM preset and caption plate per family</li><li>`cog visual check` taxonomy rules ("same family twice", "palette variant in the last 5")</li><li>family phrases in the prompt book, the conductor's `FAMILIES` regex, `scenes init --family`</li></ul> | It is a preset system. Short #1's dark, flat look came straight from the family default (root cause 3), and the family is coupled through 4 modules, the database, the docs and the storyboard schema. | **Remove it.** The look is invented per episode in `direction.md`. Anti-repetition is **measured, not taxonomic**: the new key frames and thumbnail are compared with recent episodes (dHash and colour histogram, as `cog-thumb` already does), and a judge reads the last 5 directions. A migration drops `style_families`, and `episode_visuals` becomes a short direction summary plus the key-frame hashes. |
| 2 | **BGM mood presets:** 5 fixed combinations of key, tempo, progression and instruments (`bgm.py`). | Every Short in a family gets the same music. | The **engine stays**. `cues.json` gets a per-episode score spec (key, tempo, progression, instruments, sections, hit points) written from `direction.md`. The old presets survive only as worked examples in `audio-kit.md`. |
| 3 | **A large mandatory brand core:** <ul><li>fixed accent colours and font roles</li><li>the gear-iris transition at the twist on every Short</li><li>the reveal hit</li><li>a fixed grain and vignette finish</li></ul> | A recurring transition at the same story beat, with the same finish, is a formula. It makes every Short feel like the last one. | **Shrink the core to identity:**<ul><li>the narrator is heard, never seen;</li><li>one narrator voice;</li><li>the motif at the loop, as a sonic logo of about 1 s;</li><li>caption legibility and safe zones;</li><li>zero-AI media and honesty.</li></ul>Palette, type pairing, finish and transitions become per-episode choices. The caption component stays, but its colours follow the episode. The gear-iris and the reveal hit stay in the kit as options, not obligations. |
| 4 | **`scenes init` writes one placeholder composition per beat.** | It builds "one shot per beat" into the structure, which is root cause 4 ("tween in, then hold"). | `init` sets up only the kit, the timeline data and an empty root. The shot list decides the structure. |
| 5 | **The conductor's regex prompt parser:** about 130 lines of patterns, plus the control-phrase grammar in `PROMPT_BOOK.md`. | It already misread "don't publish yet… schedule it for 9:30 PM", and that cost Short #1 its slot. A model reads intent better than a regex does. | The conductor agent writes `run_plan.json` itself. `cog-conductor start --plan` validates it against a schema and enforces the hard rules in code: routing refusals, gate defaults, and the paid and public gates. The prompt book becomes a set of examples, not a grammar. |
| 6 | **Stages 1–2 as agent stages,** with contracts that count bytes and keywords. | They transcribe `cog brief` and `cog pillar suggest`. That is busywork for an agent. | **Make them automatic:** `cog-conductor start` writes both files and finishes both stages, taking any pillar override from the plan. The stage numbers stay, so the database needs no renumbering. |
| 7 | **Duplicated documentation:** <ul><li>the stage table appears in about 7 docs and 4 code files;</li><li>the hard rules are repeated in 14 files;</li><li>adding stage 7 meant editing about 25 files.</li></ul> | Every change ripples, and the copies drift. | **One source each.**<ul><li>`AGENTS.md` holds the rules and the stage table, and the other docs link to it.</li><li>`core/episodes.py` holds the stage table for code; `EPISODE_README`, the conductor and `agy_run` import it.</li><li>`SYSTEM_GUIDE.md` and `PROMPT_BOOK.md` fold into `README.md` (for the owner) and `AGENTS.md` (for agents).</li></ul> |
| 8 | **Size and keyword contracts** (for example "≥ 400 bytes containing *audience*, *promise*…"). | They check that words are present, not that the work is good, and they invite filler. | Keep contracts for what matters: files, hashes, gates, measured checks and judge verdicts. Drop the size and keyword heuristics. |
| 9 | **`agy_run.py` has its own thumbnail review loop.** | It duplicates the conductor's loop. | It becomes a generic runner (run a skill, return a report). The review loop lives only in the conductor (section H, rule 3). |
| 10 | **Large API CLIs:** `yt.py` has 28 subcommands in 1.8k lines, and `elevenlabs.py` 22 in 1.7k. | Their surface goes beyond what the pipeline calls, and some commands are destructive (`videos delete`). | ~~Audit and remove the rest.~~ **Withdrawn by the owner (2026-12-10):** the voice, YouTube and publish CLIs stay whole (as the "what stays" list says); destructive commands keep their `--yes` guard. |
| 11 | **This proposal's own step 13 as first written** (an archetype asset shelf). | It would have added a new preset system. | Already revised above: a technique library plus per-episode `ep/*.js`. |

**What is deliberately not simplified:**
- the gates and the approval workflow;
- provenance and zero-AI media;
- independent judges;
- the delivery spec;
- the thumbnail stage (minus its keyword checks).

These carry the quality and the safety.

### J. Already implemented (owner-approved on 2026-12-09, outside this plan)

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

## Order of work (revision 3)

Simplify first, so the quality work isn't built on top of presets that are about to go:

1. **Architecture,** before Short #2:
   - section I, items 5–9 (plan file, automatic stages 1–2, single-source docs, contracts, generic runner);
   - the section H roles and `direction.md`;
   - section I, items 1–4 (remove the families, mood presets and mandatory brand formula, and simplify `scenes init`).
2. **Quality:** sections A–G, starting with the playbook and quality bar (A), then the research rubric (B), the script panel (C), visual development (D), the technique library (E) and engagement QA (F).
3. **Measure** on Short #2, including the token cost of the orchestration.

## Implementation status

### Phase 1, architecture (implemented 2026-12-09, not committed)

| Item | What was built |
| --- | --- |
| I-5 run plan | `cog-conductor` no longer parses prompts. The Conductor writes the plan (`cog-conductor template`), and `normalise()` validates it: routing refusals, gate values, slots in the past, dry runs never uploading, every problem reported at once. `cog episode new` stores the explicit gate modes. |
| I-6 automatic stages 1–2 | `cog-conductor start --plan` writes `channel_brief.md` (including the recent looks) and `pillar_decision.md` and finishes both stages with the runner `auto`. Tested end to end on a throwaway dry run, which was then deleted. |
| I-7 single-source docs | `AGENTS.md` holds the rules, the roles and the stage table. `SYSTEM_GUIDE.md` and `PROMPT_BOOK.md` were folded into `README.md` (prompts, recovery, files, maintenance) and deleted. The episode README is generated from `STAGE_CONTRACTS` in `core/episodes.py`, and `agy_run` derives its stages from the same module. |
| I-8 contracts | Presence, not size or keywords: `_need_file` checks that a file exists and is not empty; the stage 1 and thumbnail-brief keyword checks are gone. Stage 4 requires `direction.md` for episodes planned with run plan v2. Stage 6 accepts `shot_plan.md` (or `style_brief.md` for older episodes). |
| I-9 generic runner | `cog-agy run [--no-finish]` for any allowed stage, plus `cog-agy turn` for one message (a fresh judge, or a resumed worker). The thumbnail loop moved to the conductor skill. A dry run no longer writes into the episode. |
| H roles | The conductor skill now holds the roles, the per-stage assignments, the file handoffs (a one-paragraph brief in, at most 10 lines out), the one review-loop pattern and the parallel rules. The writer skill is the director worker and writes `04_script/direction.md`. Sections B–D (phase 2) gave every judge its own skill. |
| H parallel thumbnail | `cog stage start 7` may run once the episode reaches stage 5 (`EARLY_START`). Finishing stage 6 skips a thumbnail that has already validated. Without a render, `cog-thumb check` defers `not_a_frame`, and stages 8–9 refuse a deferred check. |
| I-1 families removed | Migration `004_simplify.sql` (applied, with backups): `style_families` dropped; `episode_visuals` is now `direction_summary` plus `keyframe_hashes` (Short #1's row folded into its summary); the views rebuilt; stage runs may use the runner `auto`. `render/families/` and `style-families.md` deleted. `cog visual check --frames` measures dHash distance to the last 5 Shorts' key frames and prints their directions. |
| I-3 brand core | `brand-core.md` is identity only. Caption colours follow the episode (`--cap-text`, `--cap-hi-a`, `--cap-hi-b`). The gear-iris, the reveal hit and the finish are kit options. |
| I-4 scenes init | It writes the kit, the timeline data, the captions layer, an empty root and `ep/`. No per-beat placeholders and no family. |
| I-2 score spec | Done in its own session: each episode's music comes from a score spec in `05_audio/cues.json`; the 5 old presets survive only as worked examples (`bgm.EXAMPLES`); `build.py` no longer reads `family_hint`. |
| I-10 CLI audit | **Withdrawn by the owner on 2026-12-10:** the simplification was meant for the video-creation workflow only, not the YouTube and ElevenLabs tools. Every removed command (`cog-yt` channel, videos list/update/caption/delete, playlists, analytics summary/countries; `cog-voice` generate, history list/download), its docs and its test were restored from the last commit. Destructive commands keep their existing `--yes` guard. |

**Verified:** the full suite passes (28 tests) on the combined phase 1 changes, and ep001 still validates at stages 6–9.

### Phase 2, quality (implemented 2026-12-10, not committed)

| Item | What was built |
| --- | --- |
| A-1/2 playbook and bar | `docs/creative/visual-playbook.md`: sourced craft rules as checks (shot grammar, staging, motion, camera, colour and light, kinetic type, retention), an honest evidence note, and the quality-bar table QA measures. The new `visual-researcher` skill maintains it; the retro fills section 7. |
| B-4/5/6 research | The rubric is now story 20, curiosity 15, spectacle 15, demand 10, visual 10, evidence 10, originality 10, feasibility 5, policy 5; self-judged freshness is gone. `cog topic add/score` refuses a score without its evidence. The new `topic-scorer` judge scores the top 5 blind, and the stored score is the average. The dossier has a story-assets section. |
| C-7/8/9 script | `angles.md` (3 angles × 5 hooks) ranked blind by the new `scroll-panel` judge, which also predicts swipe points. Script gates: hook strength, stakes, escalation, one story, no teaser. `cog-script` refuses more than 130 words per planned minute (ep001 would fail at 139). |
| D-10/11/12 visual development | From run plan v3, `cog gate pass … script_lock` refuses without `06_animation/shot_plan.md` (25–40 shots, energy curve, no repeated composition), 3 code-drawn key frames, a stand-in-voice animatic, and verdicts from the scroll panel and the new `art-director` judge. An auto pass over a `revise` verdict is refused; the owner may pass over one after reading it. |
| E-13/14 technique library | New `render/lib/` modules: `geom`, `fracture` (seeded shards, shatter and reassemble, growing cracks), `atmosphere` (fog, smoke, sparks, light rays, water with a surface function, rain and snow), `light` (glow, rim, shade, haze, contact shadows, focus pulls, flashes), `generators` (waves, ridges, skylines, crowds), camera moves (whip, whip-cut, dolly-zoom, dive, orbit) and `hero3d.mjs` (a lit Three.js stage driven only by seek time). Seek-determinism tests render them in two orders. |
| E-15 motion standard | `brand-core.md` section 6 and the animator skill: primary, secondary and camera motion in every shot; no hold over 1.0 s; every SFX hit gets a visual impact. |
| F-16 engagement QA | `cog-qa` measures `avg_shot_len`, `max_hold`, `motion_density` and `sfx_visual_sync` on the render (all major), plus `word_masking`. `qa-standard.md` has an engagement section, and the reviewer runs a blind 1 s hook test before reading the script. ep001 measures 5.01 s average shot, 8 holds (longest 1.40 s), 0.963 motion density, 36 % SFX sync: three major fails, as intended. |
| G-17 rhythm | Two days per Short (AGENTS.md defaults); `cog-conductor plan` notes a slot less than 24 h away. |
| G-19 tooling | Mixer stereo-width stage on the beds only (mono-compatible; ep001 349 → 360 kbps AAC, near-mono beds 257 → 369) with a bitrate self-check, and a fix for a non-reproducible sidechain trim. Phrase-aware caption paging. Per-word masking in `cogandcode.audio.masking`, run by the audio build at stage 5 and by `cog-qa`. |
| G-20 retro loop | `cog-yt analytics retention` (read-only) gives the curve and its steepest drops in seconds; the retro maps them to beats and shots, checks the panel's predicted swipe point, and calibrates the bar (a target moves only with evidence from 3 or more Shorts). |
| I-1 leftover | The colour-histogram half of the measured visual check: a 64-bin RGB signature beside the dHash; most key frames reusing one recent Short's palette fails. |

| A-1 reference study | A new read-only `cog-yt videos search` (public Shorts of the last 90 days, sorted by views per day). The visual-researcher's first run studied 10 fast-growing niche Shorts in the browser and wrote 12 abstracted patterns into playbook section 5, plus a measurement log (3.1). Its finding for the retros: half the studied Shorts average more than 2.0 s per visual change, using long takes kept alive by state changes, which `avg_shot_len` (cuts only) would fail. |
| E-13 face | `CC.rig` gains an expression system: `expressions()`, `express()` and `react()`, seven built-in relative expressions on brows, lids, cheeks, pupils and mouth shapes, and `talk()` resting in the expression's mouth. Unit-tested in Node and seek-tested in a real render (`tests/fixtures/seek/rig.html`). |
| I-1 thumbnail colour | `cog-thumb`'s `not_repeated` also fails at ≥ 90 % colour overlap with an earlier thumbnail. One colour signature serves key frames and thumbnails. |
| Test hardening | The QA suite test retries only its fixture render, once, and keeps HyperFrames' error output (one unexplained cold-start failure; 24 renders couldn't reproduce it). `cog-yt` no longer crashes on emoji in titles on a Windows console. |

| 18 Narrator voice | Done on 2026-12-10. A Voice Design run (360 credits) first produced a designed voice (#98, `VfumgDFyZlF1W4E6ORmA`); the owner then chose the library voice "Archel – Calm, Clear Narrator" (`iLODXmmvhNvcXUUOnMgO`), now the active narrator (#99, `eleven_v4`). The designed voice stays in the ElevenLabs library as an inactive fallback, and #49 and #98 stay in the database, inactive. The request and previews are in `.build/voice_design/narrator/`. |

**Still open:** nothing from phases 1–2. Phase 3 measures all of this on Short #2.

## How we prove it worked

Run the new process on Short #2 (the strong runner-up, "why frozen pipes burst where there is no ice", or a better story-scored pick), then compare it with #1 on:

- the quality-bar metrics (step 2);
- the blind scroll-panel score;
- the 48 h retention ("stayed to watch" and the average percentage viewed) once both are live.

## What I need from you

- Approval of this plan, or the parts of it you want. Nothing in it is implemented yet.
- A go-ahead to change the production rhythm (step 17).
- Three brand decisions that are yours to make (section I, item 3):
  - shrinking the brand core to identity only;
  - retiring the mandatory gear-iris and fixed finish;
  - letting caption colours follow each episode.
- A go-ahead for the database migration that drops `style_families` and slims `episode_visuals` (section I, item 1). Short #1's rows are kept as history.
- Acceptance of a higher token cost per run in exchange for no compaction and independent judges (section H, rule 5).
- One short session to approve a narrator voice (step 18). It's the only creative input the pipeline still asks of you. No reference videos are needed: step 1 replaces them.
