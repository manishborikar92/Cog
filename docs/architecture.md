# Architecture

How Cog & Code makes a Short, what is decided, and what every Short is measured against. [AGENTS.md](../AGENTS.md) is the entry point; the stage skills in `.agents/skills/` name every command.

**The goal:** every Short has exceptional storytelling, engaging scripts, expressive characters, professional-quality animation, cinematic direction, smooth camera movement, and immersive VFX, SFX and music, produced consistently, with minimal human intervention and careful use of AI credits.

## 1. The design

Each Short is a small animated film: a lit **3D world** (sets, weather, light, one moving camera) in Three.js inside HyperFrames, with **2D cut-out characters** standing in it as lit, shadow-casting cards, and explanations drawn on surfaces in that world. A studio library (cast, sets, acting, camera, VFX and sound presets) is built once; each Short is mostly data, compiled by the director engine from one file, `04_script/scene_plan.json`.

| Layer | Method |
| --- | --- |
| World: sets, light, weather, camera | 3D; one set per place, built in full; at least 2 light states per Short, the light change carrying the story turn |
| Characters | 2D cut-outs as lit, shadow-casting cards, about 4.6 heads tall with a neck, jaw, elbows and knees; a drawn face system; lip sync from the word alignment; acting presets with anticipation, accent and settle ([the cast library](../render/studio/cast/README.md)) |
| Explanations | 2D on surfaces in the world (a map on a table, a plan on the ground), reached by a camera move or a push-through |
| Text | captions in screen space at the house position; labels projected into the world beside what they name; a chip only for a number or date the voice also says |
| Camera | one continuous path per scene, landing before its word and holding still during payoffs; scene changes only through the allowed transitions ([camera and continuity](creative/camera-and-continuity.md)) |
| VFX | in the world, with causes (dust in light, rain, smoke, lantern glow, time-lapse skies); one big moment per Short; screen-space effects only grain, vignette and depth of field |

## 2. Decisions

1. **One creative mind.** The Claude producer session, one per Short, writes, directs, builds and holds the gates. Antigravity does research (3), the thumbnail (7), metadata (9) and retros (10), and may watch the animatic and draft as an advisory viewer with no vote.
2. **Three owner touchpoints per Short:** pick a pitch (`topic_pick`), watch the animatic (`script_lock`, which also authorises the paid voice), approve the final (`final_approval`). No technical questions go to the owner.
3. **No AI-generated media.** Licensed human-made CC0 or royalty-free assets are allowed, each with its licence recorded. ElevenLabs is the voice only, generated once from the locked script through `cog-voice`. Cast voices are designed once with Voice Design.
4. **One renderer:** HyperFrames with Three.js.
5. **Characters are 2D cut-outs** in the 3D world, with the proportions and face system of the cast library.
6. **The scene and camera plan (stage 4b)** is the spine of the picture: set maps, blocking, line of action, world-state timeline, one camera path per scene, transitions and light. `plan_check` validates it before anything is built.
7. **Scripts are written in scenes;** every place or time change carries a named transition from the allowed list.
8. **The animatic comes before `script_lock`:** 540×960, a free local stand-in voice, temp music, ambience and key SFX. It passes the motion gate and the frame reviewer, then the owner watches it.
9. **Story selection** uses 6 hard filters, a scene budget (at most about 5 place or time jumps in 60 s), and a named signature shot and signature move.
10. **Every factual line maps to a claim with 2+ independent sources.** Where sources disagree on a date or number, the script hedges.
11. **Reviews:** the viewer agent reads the script cold before the lock; the frame reviewer gets the motion report and strips. Each gets at most 2 rounds, then the owner. A subagent is never resumed past about 150k tokens.
12. **Delivery is 1080×1920 at 30 fps.** Pacing (150–165 words a minute against 130) and the caption style (house against 1–2 words) run as A/B tests that the retros decide.
13. **The narrator is heard, never seen.** DB writes go only through `cog`. Secrets stay out of git and chat. Paid and public actions happen only after their gate, exactly once. A render the owner has seen is never overwritten.

## 3. Quality bars (each one is measured)

| Area | Requirement | Checked by |
| --- | --- | --- |
| Story | passes the hard filters; the viewer agent can retell it in one sentence; payoff on the last word | `cog-script`, viewer agent |
| Cuts | 0 hard cuts inside a scene; about 1 per 10 s overall; FAIL above 6 a minute; only transitions from the allowed list; at most 2 dissolves | `plan_check`, motion gate |
| Camera motion | 18–28 framing changes a minute; median speed 0.04–0.08 frame widths/s (FAIL outside 0.03–0.12); stillness at most 30%; always creeping at least 0.01 fw/s; no framing longer than 6 s; whips over 1.2 fields of view/s FAIL, over 0.6 WARN | `plan_check`, motion gate |
| Landings | each framing lands 0.2–1.5 s before its word (6–12 frames is the aim); the camera holds still during payoffs | `plan_check` |
| Continuity | no character or prop jumps (walking ≤ 2.6 m/s; entrances and exits flagged); no pop-ins without a cause; the line of action held; no camera move during a time-lapse | `plan_check` |
| Framing | the named subject is in frame and big enough; nothing important in the caption band (y 0.64–0.78) | `plan_check`, `cog-framing` |
| Characters | the proportion spec; a visible neck; faces readable at phone size; an expression and a gesture for each emotional beat; props held by a drawn grip; no rig breaks | `cog-acting`, frame reviewer |
| Lip sync | lead ≤ 45 ms, lag ≤ 125 ms; lips closed at least 2 frames on m, b, p | `cog-acting` against the whisperx alignment |
| Light | at least 2 light states; the light change carries the story turn; lanterns and windows light their surroundings | frame reviewer |
| VFX | in-world with causes; one big moment per Short; screen-space effects limited to grain, vignette and depth of field | frame reviewer |
| Sound | −14 LUFS, −1 dBTP; voice ducking ≥ 8 dB; no SFX masking a word; one music bed throughout; one SFX per visible action; ambience J-cut 0.3–0.5 s at transitions; a swell only at the turn or reveal | mix report |
| Text | captions at the house position; labels in the world; chips only for a number or date the voice also says | frame reviewer, `cog-qa` |
| Delivery | 1080×1920, 30 fps, the [export spec](standards/export-spec.md), no black or frozen frames | `cog-qa`, motion gate |
| Budget | about 700–900 ElevenLabs credits once per Short; about 5 owner minutes; about 1 producer day; animatic about 3 min, draft and delivery about 7 min to render | the `usage` line in `notes.md`, the retro |

Each bar is a starting point. The 48 h retros recalibrate them from our own retention data: change the playbook first, then the numbers.

## 4. The stages

The stage table, with owners, outputs, gates and checks, is in [AGENTS.md](../AGENTS.md#how-a-short-is-made). The code's copy is `src/cogandcode/core/episodes.py`; `cog validate <id> <stage>` enforces each contract. Stage 4 has three steps (4a story and script, 4b scene and camera plan, 4c animatic), and `script_lock` cannot pass until the plan passes `plan_check`, the animatic passes the motion gate and the frame reviewer has written its review.

## 5. The studio library

| Part | Where | What it holds |
| --- | --- | --- |
| Cast | `render/studio/cast/` | the cut-out characters: parts, rig, face system, hands, acting presets, walk cycles, the cast files, a character sheet and test reel |
| Director engine | `render/studio/director/` | `direct.mjs` compiles `scene_plan.json` into a HyperFrames project (sets, blocking, camera, transitions, light, VFX) with no scene code per episode; `build`, `probe`, `snap`, `render`, `log` |
| Runtime | `render/vendor/` | pinned GSAP and Three.js, copied into each project |
| House captions | `render/brand/` | tokens, fonts, the caption engine and safe-zone guides |
| Sound | `src/cogandcode/audio/` and `assets/audio/` | the licensed libraries and their index, SFX placement from plan events, music cut on bar lines, ambience with J-cuts, the mix and its report |
| Checks | `src/cogandcode/qa/` | `plan_check`, `cog-framing`, `cog-acting`, `cog-motion`, `cog-qa`, `cog-spec`, `cog-finalize` |

If the picture is wrong, fix the plan, or fix the library so every later Short gains too. Never write scene code for one episode.

## 6. Regression references

`tests/fixtures/pilot/` holds the reference story ("the overnight house"): its script, scene plan, stand-in voice and word clock, the acting log and motion report of its approved render, and two reference videos (`animatic_reference.mp4`, `pilot_reference.mp4`, not tracked in git). The unit tests plan-check, frame-check and act-check against it, and `node render/studio/director/direct.mjs build tests/fixtures/pilot` rebuilds its project.
