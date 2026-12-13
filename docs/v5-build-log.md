# Pipeline v5 build log

The working log of the v5 build. The [plan of record](proposals/2026-12-12-v5-plan-of-record.md) is the source of truth; this file only says where the build stands, so any new chat can resume. Update it at the end of every work session: **done / next / open**. Kept untracked (a working file, removed when v5 is accepted).

## Now

**Step:** steps 1-4, **5 (code half)**, **6** and **7 are done**; step 5's library downloads wait on the owner (below) (WP1 closed 2026-12-13). Step 7's `pilot_v5_r3` was approved by the owner on 2026-12-13 and ranked by 2 cold Antigravity viewers (below). Nothing from steps 3, 4 or 7 is committed unless WP0 was run.
**The one next action:** **WP5** (step 8, the first real Short), in a new chat. Step "cleanup" (WP4) is **done 2026-12-13** (below; not committed). In parallel the owner downloads the approved libraries (see Session 6).

## Step 7 brief (decided 2026-12-12; read this first)

**Goal:** one full-quality video of the pilot ("the overnight house") that the owner can rank against `animatic_v2c.mp4`. It's a dry run: no paid voice, no upload.

**Build:** the pilot plan through the director engine (`node render\v5\director\direct.mjs …`) at **1080×1920, 30 fps, full light and VFX**, with the full 2D cast, using:
- the free stand-in voice and its whisperx alignment (lip sync measured against it);
- the procedural sound kit (`cogandcode.audio`: one music bed, ambience with J-cuts, one SFX per visible action, −14 LUFS mix). The licensed libraries come later, in step 5.

Fix N02 (carpenters in the hook), F13 (night readability), F14 (the roof settle) and F16 (secondary motion in the end shot). Keep the rival's double take in one continuous shot.

**Measure:** the motion gate, lip sync (lead ≤ 45 ms, lag ≤ 125 ms, m/b/p closed 2 frames), the full-length render time, and the tokens the session used.

**Output:** `episodes/2026-12-11-dry001-v5-pilot/04b_animatic/pilot_v5_r1.mp4` (new name), plus `compare_v2c_vs_v5.mp4` side by side. Owner-seen renders are never overwritten.

**Usage budget (hard limits):**
- one chat at the effort CLAUDE.md sets;
- one frame-review round only, from contact sheets and motion strips, at most about 30 images (a second round only for a blocker);
- no cold-read agents, no doc rewrites beyond this log;
- render self-checks with snapshots, at most 2 full-length renders.
- **Stop and report when about 15% of the weekly limit is spent**, even if unfinished, with the state in this log.

**Done when:** the video and the side by side exist, the motion gate passes, the measurements are in this log with the tokens used, and the owner has the two files to watch. The ranking by 2 cold viewers waits until the owner has watched.

## Steps (plan of record §5)

| Step | State | Verified by | Result |
| --- | --- | --- | --- |
| 0. Close the old chat | done 2026-12-12 | — | handoff package |
| 1. Housekeeping | **done 2026-12-12** (commit `92e7823`, owner's identity) | `git log` shows the owner's identity; `cog-motion --help` runs; the retros are written | `wheel` 0.48.0 installed and `cog-motion --help` runs; whisperx 3.8.6, faster-whisper 1.2.1, torch 2.8.0+cpu installed, `pip check` clean (2026-12-12). ep001 48 h retro written and validated (2026-12-12). Committed by the owner as `92e7823`. The retro's visual-playbook row (`docs/creative/visual-playbook.md`) is not committed yet. ep002 retros: 48 h due 2026-12-13 21:30 IST, 7 d due 2026-12-18 21:30 IST (`cog-agy run 2026-12-10-ep002-next-short 10`). |
| 2. Lock the rules | **done 2026-12-12** | a fresh session reading only `AGENTS.md` describes the v5 workflow correctly | a cold agent (Sonnet, 75k tokens) reading only `AGENTS.md` retold the stages, owners, outputs, touchpoints, paid and public steps, the lock prerequisites and the hard rules correctly; its 7 gaps were closed (the conductor's row, the viewer before 4b, how to ask for a download, the stand-in voice, `cog-voice preflight`, checks not built yet, when a new Short may start). Unit tests: 60 passed. |
| 3. Phase 1a: character system | **done 2026-12-12** (not committed) | character sheet reviewed by the frame reviewer; acting check passes on a test reel | `render/v5/cast/`: 14 modules, 48 presets, 7 cast files, README, Open Peeps note. The sheet and reel render as `sheet/out/sheet_reel_r3.mp4` (53.6 s, 1080x1920, 30 fps; r1 and r2 kept). **Acting log, checked by hand** against the reel: planted-foot slide ≤ 1 mm, rig faults 0, m/b/p closed 2 frames each, mouth lands ≤ 1 frame before the voice. **Frame review:** round 1 on r1 found 0 blockers, 13 majors and 11 minors (`sheet/review/frame_review_r1.json`). Round 2 on r2 (`frame_review_r2.json`): 9 of the 13 majors fixed, 3 improved to minor, 1 open (F12: the townswoman's clap and bow), no blockers; identity clean. F12 was fixed after the last round, and the clap and the curtsey-style bow were checked by hand on r3's frames. 13 minors stay open (see session 2). |
| 4. Phase 1b: director engine | **done 2026-12-12** (not committed) | the pilot plan compiles with no hand code; `plan_check` and the motion gate pass | `render/v5/director/`: 8 modules, the command `direct.mjs` (build, probe, snap, render, log), `tools/temp_sound.py`, `tools/standin_voice.ps1`, the Kenney suburban kit (CC0), README. The pilot plan was migrated to `"engine": "director/1"` and compiles with no scene code. `plan_check` PASS (0 to fix, 4 warnings, the same as v2c). `hf check`: ok, 0 errors. Its 4 layout warnings are the animatic's temp text against platform safe zones: the chip at 0.133 H, the caption band, and the two road labels. Stage 6's house captions settle these. **`04b_animatic/animatic_r4.mp4`** (540x960, 52.8 s, 30 fps): motion gate **PASS** (1 hard cut at 32.87, 17.1 framing changes/min, a warning against the 18-28 target; median 0.047 fw/s; 0% still) → `motion_r4.json`. Acting log `acting_log_animatic_r4*`: 8 roles; planted-foot slide ≤ 1 mm; 4 fault frames (Randall's 2 m/s step onto the porch, leg ≤ 2.4 cm short); m/b/p closed 2 frames each; the mouth lands -0.6 to 1.9 frames before the voice. v2c is untouched. |
| 5. Phase 1c: sound | not started | the mix report passes on the pilot | needs O5 (library downloads), O6 (cast voices), O7 (Audio Library sign-in) |
| 6. Phase 1d: checks | **done 2026-12-13** (WP3, not committed) | each check fails on a planted fault and passes on the pilot (`tests/unit/test_v5_checks.py`, 24 tests; all 98 unit tests pass) | `plan_check` gains character/prop jump, pop, line-of-action (every key, drift and move, and no flipping cut) and named-subject size; new `qa/framing.py` (`cog-framing`: caption band 0.64-0.78, subject band 0.22-0.60, from the camera-key projection in Python); new `qa/acting_check.py` (`cog-acting`: foot slide ≤ 2 cm on flat-planted feet, rig faults, a gesture and an expression for every beat, m/b/p closed ≥ 2 frames, and the lip-sync score at the moment each mouth shape lands: lead ≤ 45 ms, lag ≤ 125 ms); the motion gate is a `cog-qa` blocker for v5. `cog validate` stage 4 and the `script_lock` gate run framing and acting on `acting_log_animatic.jsonl`; stage 6 on `acting_log_draft.jsonl`. **Pilot (r3):** plan_check, framing and acting PASS; 7 words timed, every mouth lands 7-33 ms before to 27 ms after its word; `foot_unreached` on 4 / 2 / 1 frames (randall, carp_a, carp_b) is a warning. Decisions: size bands are face height as a share of frame height (MS 3.5-13 %, calibrated on the pilot); the gesture-to-expression window is 0.5 s before to 2.0 s after; a foot's slide counts only in the `flat` phase and resets across a gap in the log. |
| 7. Acceptance 1: the pilot, recast | **done 2026-12-13** (r3 approved by the owner; 2 cold viewers ranked it, see session 6) | the owner watches it beside v2c; every §3 gate passes | `pilot_v5_r3.mp4`: motion gate **PASS** (2 hard cuts at 32.87 and 37.0, 17.1 framing changes/min (warn), median 0.053 fw/s, 0% still, `motion_check` PASS); `plan_check` PASS, with the new building-overlap rule; mix -14.05 LUFS, -3.05 dBTP, no masked word; 0 frames inside the house; render 298 s. r1 and r2 are in session 4. |
| Cleanup (WP4) | **done 2026-12-13** (not committed) | 93 unit tests pass; `direct.mjs build` + `plan_check` on the pilot | Owner approved `docs/handoff/cleanup-list.md` in full. Removed: about 1.2 GB of untracked artifacts (`render/spike`, pilot r1/r2, older sound stems, comparisons, review rounds, sheet r1/r2); tracked legacy v4: `render/lib`, `render/house`, `render/brand/house.css` + `finish.css`, `cli/scenes.py` (`cog-scenes`), seek-determinism, techlib and rig tests, 6 superseded proposals, `docs/archive`, the `manim` extra, and the `--stand-in-voice` option. **Correction to the list:** `audio/standin.py` stays as a test signal (4 unit tests import `babble`). `tests/integration/test_qa_suite.py` now builds its fixture without the kit (its render works; the test was already failing before the cleanup because it assumes 60 fps delivery and v5 delivers 30 fps, so update it to 30 fps in a later pass). Docs, README, AGENTS.md, `.gitignore` updated. |
| 8. Acceptance 2: first real Short | not started | 3 touchpoints; usage inside budget; 48 h retro maps retention to scenes | |
| 9. Resume the cadence | not started | retros at 48 h and 7 d | |

## Session log

### Session 6 (2026-12-13): WP1, cold-viewer ranking (step 7 closed)

Four `cog-agy watch` runs, each a separate call (fresh conversation): viewer 1 and viewer 2, each on `animatic_v2c.mp4` and `pilot_v5_r3.mp4`. Raw JSON in the session scratchpad (not kept). No Claude subagents.

| Viewer | Version | Retelling (short) | Followed | Confusions |
| --- | --- | --- | --- | --- |
| 1 | v2c | Randall has carpenters build a house overnight across the planned road; the road splits and curves around it. | yes | 5: house vanishes at 6 s with only a banner cue; stiff T-pose arms and sliding, no mouth movement; unlit cube beside Randall before it becomes the lantern (17-21 s); road labels sit on the house, not the roads (42 s); asphalt reverts to grass and flags at 51 s |
| 1 | r3 | Same story, correct. | yes | 7: framing poles flash during the rewind (6 s); lantern between his feet (17 s); trees inside the framing (27 s); a window floats on the flat roof (29 s); developer cropped at the edge, mouth open on a caption (33-36 s); fence gone and a hard dirt triangle in the overhead (45 s); asphalt reverts to grass at 51 s |
| 2 | v2c | Same story, correct. | yes | 5: house vanishes with no time cue (5 s); beige cube then lantern, and why a straight road would ruin the land is not shown (17 s); T-pose arms, flags at the porch steps (33 s); road labels over the house (40 s); ending reads as a reset (51 s) |
| 2 | r3 | Same story, correct, adds Freeport. | yes | 5: porch and roof drop away leaving a bay window in mid-air (4 s); right arm like a stump, lantern on his feet (16 s); roof and window floating during the build (29 s); the rival's side profile is stiff and does not show him blocked (35 s); paved roads dissolve back to grass at 50 s |

**Result.** All 4 viewers retold the story correctly and said they followed it, so neither version loses the story. The tool returns no preference; reading the confusions, **neither version was followed clearly better**. v2c's confusions are about acting (T-poses, no lip movement, labels on the house); r3 fixed those (no T-pose or label complaint) but its confusions are rendering faults in the rewind and the build (floating roof or window, flash of framing, trees in the frame, the lantern on the feet), which are mostly visual polish, not story. **Shared by 3 of 4 reads of both versions: the ending (51 s) reads as a reset, because the paved roads revert to grass and flags** (the intended loop back to the start is read as the roads vanishing). Both overhead shots were called the best moment.

**Open for later (not fixed here):** the 51 s loop-back cue; the rewind at 4-6 s and the build at 27-29 s (floating parts); the lantern resting on the feet at 16-21 s; the rival's profile shot at 33-36 s.

### Session 1 (2026-12-12)

**Done**
- Step 1: `wheel` 0.48.0 installed and the package reinstalled editable, so `cog-motion` exists (`cog-motion --help` runs). `whisperx` 3.8.6 and `faster-whisper` 1.2.1 installed with torch 2.8.0+cpu (owner approved both by name); `pip check` clean; the unit tests still pass. The ep001 48 h retro ran through `cog-agy run 2026-12-09-ep001-next-short 10` and validated: APV 80.2% (target ≥ 100%), 645 engaged views, Tier-1 43.3%; the steepest drops are the 6.45 s hold in B02 (4.4–7.7 s) and the 8.6 s microscope explanation in B08 after the story closed; learnings 1 and 2 added as hypotheses. The Studio "stayed" figure is not entered (the owner can give it any time: `cog metrics manual CXWieqcIYZE --stayed <percent> --note 48h`).
- Commit (owner approved permanent files only): everything had already been staged, including spikes and review files; git writes are blocked in this session, so the owner runs the commands below. `.gitignore` now keeps only `animatic_v2c.mp4` from `04b_animatic/`.
- Step 2, code:
  - `plan_version` 5 = pipeline v5 (`cog-conductor` writes it for new episodes). `core/episodes.py`: `is_v5`, `delivery_fps`, `ANIMATIC_DIR`; the stage 4 contract text.
  - `cog validate <id> 4` and `cog gate pass … script_lock` for v5: `scene_plan.json` passes `plan_check`, `04b_animatic/animatic.mp4` exists, `motion.json` says PASS, `frame_review.json` exists (a `revise` only with `--by user`). Stages stay 1–10; 4b and 4c live inside stage 4.
  - 30 fps delivery: `cog-spec`, `cog-finalize`, `cog-qa` and `cog-scenes` take the episode's rate (30 for v5, 60 before; `--fps` overrides); GOP is a keyframe every 0.5 s.
  - Pacing A/B: `cog-script` reads `pace: current|fast` from the script header (130 or 165 wpm budget).
  - `cog-agy watch <video>`: the advisory cold watch (D1), writing `watch_<name>.json` beside the video.
  - Tests: v5 lock, 30 fps, pace arm; conductor tests now expect plan_version 5.
- Step 2, docs: `AGENTS.md`, the creative bible, the producer, writer, animator, audio-producer and retro-analyst skills, the frame-reviewer agent, the asset policy (rule 1: human-made CC0 and royalty-free allowed), the export spec, the QA standard, the HyperFrames reference and the channel format line (30 fps).

**Decisions made here (technical)**
- 4b and 4c are not new stage numbers: they are steps inside stage 4, gated by `plan_version` 5, so old episodes keep their rules (workflow §4: "the stage numbers stay").
- The script stays beat-based; scenes are listed in `story.md` and planned in `scene_plan.json`.
- A/B schedule: the pace arm alternates every Short starting with `fast`; the caption arm alternates every 2 Shorts (a balanced 2×2 in 4 Shorts). Arms are recorded in `story.md` and the retro.
- The caption band is y 0.64–0.78 (plan of record), replacing the v4 1100–1400 px block in the docs.
- The animator skill names the pilot spike as the engine until phase 1b, and says so; phase 1b and 1c update the animator and audio-producer skills.

**Open**
- The commit (owner). Commands below.
- New asset origins for human-made library files need a database migration (the `assets.origin` CHECK allows only `code`, `cc0_stem`, `elevenlabs`, `font_ofl`). Do it in phase 1c, before the first library file reaches a render.
- `cog-qa` does not run the motion gate yet (step 6); the producer skill runs `cog-motion` by hand at QA.
- The `viewer` agent definition is unchanged (still valid for v5).
- `docs/reference/cog-cli.md` does not yet describe the v5 lock checks or `cog-agy watch`.
- ep003 (O8): remake on v5 or archive, any time.

### Session 2 (2026-12-12): phase 1a

**Done**
- Built `render/v5/cast/` from the variant C spike:
  - the modules: util, rig, views, face, hands, walk, shade, character, parts/ (head, body, index), and acting/ (perform, plus presets with 48 entries);
  - the cast: randall, rival, carpenter, surveyor, townswoman, elder and child;
  - `README.md` and `parts/OPEN_PEEPS.md`. The verdict there: keep our parametric parts. The free Open Peeps files are single-pose busts in modern clothes, and the parts kit is a Gumroad download that was never approved.
- `render/v5/cast/sheet/` is the HyperFrames sheet project:
  - `sync.mjs` copies the library, three, gsap and the cast data into `kit/`;
  - `reel.js` holds the pages, segments, performances and cameras as data;
  - `sheet.js` draws them;
  - `tools/acting_log.mjs` writes the per-frame acting log and its summary;
  - `REEL.md` is a neutral description of the reel, written for the reviewer.
- Renders:
  - `sheet_reel_r1.mp4` (52.9 s), then r2 and r3 (53.6 s);
  - for each round, `sheet_rN_p1..9.png` pages and `reel_rN.mp4` (the reel without the sheet);
  - acting logs `acting_log_rN.jsonl` with a summary for each.
- Frame review, 2 rounds. Round 1 gave 13 majors. The fixes:
  - **Faces:** brows thick and darker than the hair; beards kept below the cheekbones; curls on the crown only.
  - **Double take:**
    - the head turns, holds 10 frames, then a smug settle and a 5-frame squash;
    - the fist winds up;
    - the camera push lands between the two men.
  - **Grip at dusk:**
    - the carpenter bends over the stake, which sinks with each burst;
    - the lantern dips, lifts over 14 frames out to the side, and has a glow;
    - the dusk light is lifted.
  - **R5:** reframed as a 3/4 medium shot.
  - **Presets:**
    - a held pose now lets go when the next clip starts;
    - clap, facepalm, panic, beckon, look-around, nod and shake are reworked;
    - the elder's tip_hat is swapped for a shrug.
  - **Rig breaks:** the torso side edge no longer notches when the arms go up, and a skirt hangs straight down from the waist.

**Decisions made here (technical)**
- Head turns use `hturn` of about 2.2-2.5 for a clear look. The rig turns the head by `hturn × 0.3` rad, and the head drawing only switches to the 3/4 view past 22.5°.
- A held clip ends at the actor's next clip unless `opts.keep` is set; the lantern held through the look-around uses `keep`.
- A front-view bow is drawn as a dip at the knees with the head lowered, because a bend at the waist foreshortens away from the camera.
- Each mouth shape's blend is half the shape's length, at most `LIP.blend`, so short shapes land.
- Drawings are cached per cast, scale and pixel density; every instance keeps its own live head canvas.

**Open**
- **Minors left from review round 2** (none blocks phase 1b):
  - **Expressions:** Randall's neutral, frustrated, worried and confused faces still look alike (F01). Expressions also carry over from one preset to the next.
  - **Hair:** the child's curls look like ear-muffs from the front (F03). The elder's back view shows a grey block that reads as a beard (F25).
  - **Framing:** R5 is framed from mid-thigh with the face about 360 px tall, and the pointing hand runs off the edge (F09).
  - **Drawing:**
    - Randall's profile shows a tan wedge, and the far ear shows in 3/4 view (F14).
    - E, L, TH and CH are alike, and F/V has no tucked lower lip (F15).
    - The hands are simple and the same size for every cast member (F16).
    - The apron sits in the middle of the skirt in profile (F18).
    - The townswoman's walk is small in frame (F19).
    - The lantern grip still covers part of the face (F21).
    - Randall's trousers read grey at dusk (F22).
  - **Fixed after the round, not re-reviewed:** the surveyor's nod (F26). It was strengthened in r3.
- **Asset origins** (from session 1): new asset origins need the database migration, in phase 1c.
- **Scratch:** `sheet/snap*/` and `sheet/out/check/` are scratch. `sheet/kit`, `sheet/assets` and `sheet/out` are gitignored.
- **The commit (owner):** the permanent files are `render/v5/cast/**`, minus the gitignored folders above and minus `sheet/review/` (review rounds stay untracked, as in session 1). The build log stays untracked. Commands:

```powershell
git add render/v5/cast ':!render/v5/cast/sheet/review'
git status --short render/v5/cast
git commit -m "feat(v5): phase 1a character system (render/v5/cast) with character sheet and test reel"
git log -1 --format="%an <%ae> %s"
```

### Session 3 (2026-12-12): phase 1b

**Done**
- Built `render/v5/director/` from the animatic spike (`render/spike/v5-pilot/animatic-v2/` and its tools). The library:
  - pure modules: `timeline.js` (the world-state timeline), `camera.js` (paths, creep top-up, transitions, projection) and `performances.js` (blocking and acting to cast performances);
  - browser modules: `stage.js` (renderer, light states, post), `sets/pieces.js` (11 set piece types), `vfx.js` and `main.js` (the page);
  - `direct.mjs`, the one command: it compiles and validates the plan against the library, runs `plan_check`, writes the HyperFrames project to `04b_animatic/project/` (gitignored), and probes, snaps, renders (with the motion gate) and writes the acting log;
  - `tools/temp_sound.py` (generalised: joins the stand-in from the beat WAVs, which reproduces the spike's word timing exactly) and `tools/standin_voice.ps1`;
  - `kits/kenney/city-kit-suburban/`, the copy from the spike, CC0, with its licence (not a new download);
  - `README.md` (modules, the director/1 plan schema, rules, limits).
- The pilot plan is migrated to the engine schema: the set as data (16 pieces, with fixed coordinates for the 20 neighbouring buildings, computed from the spike's seed), cast roles (with carpenter variants), acting per role with word references, lines, VFX and a temp score. The v2c plan is in git (`92e7823`).
- Camera keys re-composed with the probe against the phase 1a cast heights:
  - 10.4: the camera drops from 3.4 m to 2.2 m, so the rival's head is out of the caption band. This fixes N01.
  - 16.8: a true MCU (fov 30, closer), with the face centre at about 42% of the height and the hat clear of the "WORTHLESS" chip.
  - Every other landing probes clean. The one flag is 41.6, where the surveyor leaves at the edge, which is intended.
- Library fixes found by the engine:
  - `perform.js`: entrances after an exit (`places`), raised ground (`elevation`), a later walk supersedes an earlier turn, a prop held from frame 0.
  - `face.js`: an m/b/p closure is no longer cut short by the next sound. Before the fix, "my" closed for 1 frame.
  - `performances.js`: a turn into a walk before stepping off, and a turn after a walk instead of `walk.js`'s body-only `endYaw`. Planted-foot slide went from 0.17 m to 1 mm, and rig faults from 416 frames to 4.
  - `main.js` and `stage.js`: the hand lantern's light stands in front of the card, and bloom catches only what is brighter than white. This fixes a blown-out sleeve at night and glowing eye whites in the MCU.
- `.gitignore`: `episodes/**/04b_animatic/project/`.
- The animator skill now names the engine command in place of the spike: the "Until the engine lands" paragraph and Part A steps 2-6. A first-round animatic renders as `--name animatic`, because `cog stage finish 4` reads `animatic.mp4` and `motion.json`.

**Decisions made here (technical)**
- Plan schema `"engine": "director/1"`. The plan keeps every field `plan_check` reads, and adds `set`, `cast`, `acting`, `lines`, `vfx`, `light_states` and `sound.temp_score`. Times may be word references (`"B05:worthless"`).
- The compiled project is generated and not tracked. Rebuild it with `direct.mjs build`.
- The acting log of an animatic is written by `direct.mjs log` from the same pure modules the page uses. It does not need a render.
- Renders are draft 540x960 through the pinned CLI. The intermediate r3 (never shown) was deleted after r4 superseded it.

**Open**
- **The motion gate's framing-change rate** is 17.1/min, a warning (target 18-28; v2c measured 18.2). The plan has the same 14 landings. The gate passes.
- **`hf check` safe zones:** the temp chip at 0.133 H and the caption band at 0.665 H fall outside some platforms' safe areas. For the house captions (stage 6), check them against the plan of record's band of 0.64-0.78.
- **Not exercised by the pilot:** `dissolve`, `wipe` and `push_through`, and the `rain` VFX. Their first use needs a snapshot check.
- **The Kenney kit** is now a tracked candidate under `render/v5/director/kits/`. The `cog asset add` record waits for the asset-origin migration (phase 1c). The CC0 licence file is beside it.
- **The phase 1a sheet** picks up the `face.js` and `perform.js` fixes when it re-syncs. Its reel uses neither places nor elevation, and its turns all come after their walks start, so its acting is unchanged apart from fuller m/b/p closures.
- **Still open for step 7** (the full-cast rebuild): N02, F13, F14 and F16, and the double take, which is seen from behind at 34.6.
- **The commit (owner):** the permanent files are below. The project folder, the renders other than v2c, the motion reports and the acting logs stay untracked. Commands:

```powershell
git add render/v5/director render/v5/cast/acting/perform.js render/v5/cast/face.js .gitignore .agents/skills/animator/SKILL.md episodes/2026-12-11-dry001-v5-pilot/04_script/scene_plan.json
git status --short render/v5 .gitignore .agents episodes/2026-12-11-dry001-v5-pilot/04_script
git commit -m "feat(v5): phase 1b director engine (render/v5/director); pilot plan on director/1"
git log -1 --format="%an <%ae> %s"
```

If phase 1a has not been committed yet, run session 2's commit first. Its `git add render/v5/cast` already includes the two cast files above.

### Session 4 (2026-12-12): step 7, the pilot recast

**Done**
- **Plan fixes** (`04_script/scene_plan.json`; the r4 plan is kept at `.build/director/<id>/scene_plan_r4.json` and the r1 plan at `scene_plan_v5r1.json`):
  - **N02 and F16:** carp_a and carp_b stand at the porch at 0.0, walk off round the house corners from 0.3 to 4.7 with their hammers, and walk back onto the same marks from 47.6 to 52.2. At 52.8 they match frame 0. Their walk-in is the end shot's secondary motion.
  - **F13:** the night is lifted (`light_states.night`: exp 1.55, hi 1.3, ki 1.4, a lighter mid and horizon). The lanterns are brighter (intensity 60, range 34). The 26.0 key is pushed in. The lapse now runs night 26.9, dawn 27.8, day 28.7, golden 29.6, declared as a 26.9-29.6 lapse.
  - **F14:** the roof is lowered on last and lands on "line" (`roof_drop: [29.45, 29.9]`), with a 5 cm settle, a camera kick (`kicks: [{t: 29.9, amp: 0.05}]`), a dust puff and a thud.
  - **The double take** is no longer seen from behind. r1: a profile two-shot. r2, after review: S2 opens low behind the rival with his top hat in the foreground (F02). The camera swings to a profile MS on the rival at 35.3 (face about 11.5% of the frame height), with the crew moved behind him (F01). It stays one continuous shot.
  - **The framing-change rate:** a landing at 46.65 on "bends" (the descent pauses on the bend) brings it to 18.2/min in r1.
  - **After review r1 (in r2 only):** the 16.8 key is now an MS, so the point stays in frame (F04). The street labels sit on their own branches (F05). The seam reversal is a declared rewind from 49.5 to 51.5 with the rewind whoosh, and the STILL STANDING chip is dropped (F03).
- **Library (code):**
  - `sets/pieces.js`: `house_victorian` takes `roof_drop: [t0, t1]`.
  - `camera.js`: `plan.kicks: [{ t, amp }]`, a damped 9 Hz vertical shake over 0.4 s. It lives in `shotAt`, so the probe and the page agree.
  - New `tools/full_sound.py`, the full procedural sound (`cogandcode.audio`):
    - procedural ambience beds with J-cuts (wind_bed, plus code-made birds and crickets);
    - footfalls from the acting log's heel strikes;
    - gesture foley at each preset's onset;
    - set actions: stakes, lanterns, the house rewind, roads paving;
    - the plan's events, including `rewind`;
    - a bgm score with no motif, because the film loops;
    - the stand-in voice, then `mixer.mix` and a per-word masking check against the word clock.
  - It writes `04b_animatic/sound_<name>/` and, with `--project`, the page's `assets/temp_mix.wav`. Run it after `build`, because `build` rewrites the temp mix.
  - The README does not document these fields yet (the brief allowed no doc edits beyond this log).
- **Renders:** both at 1080x1920, 30 fps, `--quality delivery`, through `direct.mjs render`.
  - `pilot_v5_r1.mp4` took 485 s. It was built with `--no-sound`, which also drops the page's audio tag, so the mix was muxed in afterwards (AAC 384k; the owner had not seen it). Measured -13.9 LUFS on the file.
  - `pilot_v5_r2.mp4` took 294 s and carries its own sound.
  - Side by sides: `compare_v2c_vs_v5.mp4` (r1) and `compare_v2c_vs_v5_r2.mp4`, at 540x960 each, with the v5 sound.
- **Measurements:**
  - **Motion gate:**
    - r1 **PASS**: 1 hard cut at 32.87, 18.2 framing changes/min, median 0.0534 fw/s, p90 0.37, 0% still, `motion_check` PASS (`motion_pilot_v5_r1.json`).
    - r2 **FAIL**: `motion_check` ACCEL+JERK at analysis frames 874-879, about 36.4-36.6 s. That is the start of the move from the double-take hold (35.3) to the aerial (38.3), which plan_check already warned turns 1.18 fields of view a second. 17.1 changes/min (`motion_pilot_v5_r2.json`).
  - **Lip sync** (Randall's B05, 7 words, against the whisperx clock; frame quantised at 33 ms):
    - Measured when the shape **lands**: -27 to +67 ms, inside lead ≤ 45 and lag ≤ 125.
    - Measured when the mouth **starts moving**: -33 to -93 ms. "A" is -93, "makes" -87 (an m/b/p closure, which must start before its sound) and "road" -53, so three words lead by more than 45 ms on that measure.
    - m/b/p closed 2 frames on "makes" and "my".
    - Step 6's lip-sync check must fix which measure counts.
  - **Acting log:** planted-foot slide ≤ 2 mm, 7 fault frames (`foot_unreached`, a leg up to a few cm short on steps).
  - **Mix (r1 and r2):** -14.0 LUFS, -3.1 dBTP, 11.1 dB ducking under the voice, AAC probe pass, 112 words with SFX under them and none masked (minimum speech SNR 9.9 dB).
  - **Render time, full length at 1080x1920:** 485 s and 294 s. Snapshots of 12 stills take about 47 s.
  - **Tokens:** this chat peaked at about 257k context tokens. The frame reviewer used 116.5k tokens and 23 images. Weekly usage went from 22% to 24%; the 5-hour window went from 58% to 76%.
- **Frame review, 1 round on r1** (`04b_animatic/frame_review_pilot_v5_r1.json`): revise, 0 blockers, 5 majors, 7 minors.
  - The majors, all addressed in r2 but not re-reviewed: F01 the double take unreadable; F02 the S1/S2 cut reads as a jump cut; F03 the loop reversal happens on screen with no cause; F04 the point and fist off frame on "worthless"; F05 the labels sit on the house.
  - What holds up, per the reviewer: the light arc, the lantern idea beat, sync on "line" and "bend", the rewind at 5 s, and the numbers on screen.

**Next (fresh chat, effort high)**
1. **Fix r2's one gate failure:** the move 35.3 → 38.3.
   - Either give it a pass key that rises and turns gradually (for example, a crane up behind the rival), or end the 35.3 hold later and land the aerial a little later, keeping "bend" at 38.56.
   - Check it with `plan_check` and a strip, then render **r3**. The steps: build, then `log --name pilot_v5_r3`, then `tools/full_sound.py --name pilot_v5_r3 --project …/project`, then render.
   - It is a new full-length render, so it needs the owner's go-ahead on the budget.
2. If the owner wants them before the ranking, the minors:
   - F06: the slate is burnt in;
   - F07: the word chips break the chip rule;
   - F08: Randall's first appearance is small, and the lot doesn't read as a triangle;
   - F09: the rival in the caption band at 10.3-11.6;
   - F10: the night build shows few working carpenters;
   - F11: no VFX on the paving;
   - F12: the flat porch wall and the motes.
3. The 2 cold-viewer ranking against v2c, after the owner has watched.

**Open (for steps 5 and 6)**
- **Step 6, lip sync:** the check must define its onset (shape landing against motion start). The motion-start leads of 53-93 ms would fail a strict reading.
- **Step 6, framing:** the probe ignores facing, so a "framed" character can be seen from behind (34.6 in r4/r1). The framing check should report the view (front, 3/4, profile, back) at each landing.
- **Step 6, motion:** plan_check's turn rate (1.18 FOV/s, WARN) did not predict the motion_check jerk at the start of the move. Tighten that warning, or have plan_check check acceleration out of a hold.
- **Step 5, sound:** the procedural ambience (code birds and crickets over wind_bed) and the thud-based footfalls are the weakest part of the mix. The licensed libraries replace them. Footfalls have no distance attenuation.
- **The director README** should list `roof_drop`, `kicks` and `tools/full_sound.py`. This is deferred because the brief allowed no doc edits.
- **The commit:** superseded by session 5's, which includes these files. The original list:

```powershell
git add render/v5/director/camera.js render/v5/director/sets/pieces.js render/v5/director/tools/full_sound.py episodes/2026-12-11-dry001-v5-pilot/04_script/scene_plan.json
git status --short render/v5/director episodes/2026-12-11-dry001-v5-pilot/04_script
git commit -m "feat(v5): step 7 pilot recast: roof drop, camera kicks, full procedural sound; pilot plan fixes N02 F13 F14 F16 and review r1"
git log -1 --format="%an <%ae> %s"
```

### Session 5 (2026-12-12): step 7 fixes after the owner's watch of r2

**The owner's findings on `compare_v2c_vs_v5_r2.mp4`:** (1) the eyes don't read in wide and medium shots; (2) a character walks into the house; (3) the motion-gate jerk at 36.4-36.6.

**Done**
- **Eyes (library, every Short):**
  - `cast/face.js`: `drawEye` takes `p.small` (0-1). A small face gets a 20% bigger eye of clean white and a bigger pupil (0.64 of the eye's radius, near-black #140c08). The pupil stays nearer the centre, the catchlight and the smile crease are dropped, and the lid line is twice as heavy. The brows keep their place; moved up, they hid under hats.
  - `cast/character.js`: `update(t, cam, e, { fov, H })` works out the face's height on screen (0.17 × the cast's height, from distance and fov). Below 110 px, `small` rises in quarter steps and is full at 50 px. The steps are part of the face key, so the head redraws only when they change.
  - `director/main.js` passes the shot's fov and the frame height.
  - Checked on full-resolution crops of the carpenters at frame 0 (2.9% faces), r2 against r3: dark pupils on white, and the frown still reads.
- **Clipping:**
  - The acting log of r2, scanned against the house footprint while the house stands, found two faults.
    - **(a) An engine bug.** In `director/performances.js`, segments joined into one walk lost their own `y`. So Randall walked through the porch floor from 29.7 to 31.7 and popped up 0.6 m at 31.7. That was the clipping the owner saw. Joined segments now keep their ground height, and he climbs the steps (y 0 → 0.6 over 29.7-30.4).
    - **(b) Session 4's own N02 paths.** carp_a and carp_b cut through the porch corners (1.9-4.7 and 47.6-50.7). They now walk wide round the corners, off-marks (-7.5, -10) and (-7.3, 10.5), with the walk-in starting at 47.0.
  - **New `plan_check` rule:** `building_overlaps` (in `src/cogandcode/qa/plan_check.py`).
    - It samples every blocking segment every 0.1 s, with a 0.25 m body radius, while each piece is in the world.
    - It tests the `house_victorian` body; its porch, which is walkable only at y ≥ 0.5 (the steps at any height); and every `kenney` item. Trees are 0.5 m; buildings are 0.45 × the height, or a `footprint_r` override.
    - Any hit is a FAIL.
  - Unit test `test_plan_check_catches_a_walk_through_a_building` covers the porch-corner fault, the wide route, the step climb, the porch at ground height, and the house absent. The suite is 61 passed.
  - r3's acting log: 0 frames inside the house.
- **The jerk:**
  - S2 is split at 37.0. **S3** (B09 and B10, the aerial onward) starts with a `cut_on_action` on the rival's fist shake. Its first key is a pass high above the corner (47, 49, -9.2) that sinks into the 38.3 aerial. The double-take MS holds 35.3-37.0.
  - This removes the whip (it was 1.18 FOV/s). It was checked before the render on a 30 fps snapshot sequence of 36.6-38.6 through `cog-motion`: `motion_check` PASS, p90 0.12 fw/s.
  - The film now has 2 hard cuts, both on actions, inside the plan of record's "about 1 per 10 s".
- **The render, exactly one:** `pilot_v5_r3.mp4` (1080x1920, 30 fps, delivery quality, with sound) took 298 s. Side by side: `compare_v2c_vs_v5_r3.mp4`.
  - **Motion gate PASS:** 2 cuts, 17.1 framing changes/min (a warning against 18-28), median 0.0533 fw/s, p90 0.34, 0% still, `motion_check` PASS (`motion_pilot_v5_r3.json`).
  - `plan_check` PASS: 0 to fix, 4 warnings, all swoop or reading-time warnings.
  - The mix and lip sync are as in session 4 (`sound_pilot_v5_r3/`; the lines are unchanged).
- **Usage:** weekly 25% to 26% (limit 3%). The context peaked at about 323k tokens. No subagents.

**Next**
- The owner watches r3. Then the 2 cold-viewer ranking against v2c.
- If the owner wants them: review r1's minors F06-F12 (session 4), and the framing-change rate (17.1, a warning: one more landing in S3 would lift it).

**Open (for steps 5 and 6)**
- **Step 6, framing:** the small-face threshold (110 px) is a guess from the pilot. The framing check could report the face height in pixels at each landing, and the acting check could flag faces under about 40 px that carry an expression beat.
- **Step 6, set clipping:** `plan_check` knows only the house's porch and steps as walkable. Other raised set pieces need a `walkable` field when a Short uses them. Kenney footprints are square approximations.
- **The director README** still needs `roof_drop`, `kicks`, `tools/full_sound.py`, the `{ fov, H }` option of the character's update, and the S3 split. The brief allowed no doc edits.

**The commit (owner).** These are the permanent files from sessions 4 and 5. The renders, sound folders, motion reports, acting logs, reviews and this log stay untracked. Run sessions 2 and 3's commits first if they are still pending.

```powershell
git add render/v5/cast/face.js render/v5/cast/character.js render/v5/director/main.js render/v5/director/performances.js render/v5/director/camera.js render/v5/director/sets/pieces.js render/v5/director/tools/full_sound.py src/cogandcode/qa/plan_check.py tests/unit/test_quality.py episodes/2026-12-11-dry001-v5-pilot/04_script/scene_plan.json
git status --short render/v5 src/cogandcode/qa tests/unit episodes/2026-12-11-dry001-v5-pilot/04_script
git commit -m "feat(v5): step 7 pilot recast: small-face eyes, porch elevation fix, building-overlap check, roof drop, camera kicks, full procedural sound"
git log -1 --format="%an <%ae> %s"
```

### Phase 1a plan (decided in session 1; build it next)

Source: `render/spike/v5-bakeoff/character.js` (338 lines: the face, expressions, blinks, lip sync, variant C's cut-out rig and pose tables, all pure functions of `t`). It becomes a library under **`render/v5/cast/`** (tracked; the spikes stay untracked):

| Module | Delivers (plan of record §5 step 3) |
| --- | --- |
| `rig.js` | the skeleton: root, hips, spine, neck, head, jaw; shoulders, elbows and hand anchors; hips, knees and foot anchors; each bone reset to rest before posing (no `+=`); proportions from the characters doc §10 (4.6 heads) |
| `parts/` | the parts grammar for any period cast: bodies (build, height), heads, hair, beards, clothes, hats, as parametric Canvas drawings; Open Peeps (approved) compared as a parts source before committing to the drawing style |
| `shade.js` | the cel shading pass: a light and a shadow tone per part, from the scene's key light direction |
| `views.js` | drawn front, three-quarter, profile and back views, chosen from the camera angle against the character's facing |
| `face.js` | 12+ expressions, gaze, blinks, breathing, mouth shapes; lip sync from word (later phoneme) times; lips closed ≥ 2 frames on m, b, p |
| `hands.js` | open, fist (with thumb), point, grip; props parented to the hand anchor |
| `walk.js` | walk cycles with planted feet along the blocking path (no foot slide) |
| `acting/` | about 40 presets (workflow §3 list: walk to a mark, stop, turn, point, shrug, double take, laugh, panic, think, explain, sit, pick up, give, fall, celebrate…), each with anticipation, accent and settle, layered on a living hold |
| `cast/*.json` | each recurring character as data: parts, palette, height, cast voice id |
| `sheet/` | a HyperFrames project that renders the **character sheet** (every view, expression and hand) and a **test reel** (walks, the 6 s double take in one shot, a grip, a lip-sync line) |

Every module also writes an **acting log** per frame (expression, gesture, mouth, foot contact), which the step 6 acting check reads. Verified by: the frame reviewer on the sheet and the reel, and the acting check on the reel.

### The commit the owner runs (session 1)

Only permanent project files. Spikes (`render/spike/`), the handoff note, superseded animatics, comparisons, review rounds, motion reports and stand-in audio stay untracked.

```powershell
git reset -q
git add .gitignore pyproject.toml AGENTS.md docs/creative/creative-bible.md docs/standards docs/reference/hyperframes.md docs/strategy/channel.md docs/proposals .agents/skills .claude/agents src/cogandcode tests/unit episodes/2026-12-10-ep002-next-short/09_publish episodes/2026-12-09-ep001-next-short/retro.md
git add episodes/2026-12-11-dry001-v5-pilot/01_analysis episodes/2026-12-11-dry001-v5-pilot/02_pillar episodes/2026-12-11-dry001-v5-pilot/03_research episodes/2026-12-11-dry001-v5-pilot/04_script episodes/2026-12-11-dry001-v5-pilot/README.md episodes/2026-12-11-dry001-v5-pilot/notes.md episodes/2026-12-11-dry001-v5-pilot/run_plan.json episodes/2026-12-11-dry001-v5-pilot/04b_animatic/animatic_v2c.mp4 episodes/2026-12-11-dry001-v5-pilot/04b_animatic/standin/words_aligned.json
git add episodes/2026-12-11-ep003-next-short/01_analysis episodes/2026-12-11-ep003-next-short/02_pillar episodes/2026-12-11-ep003-next-short/03_research episodes/2026-12-11-ep003-next-short/04_script episodes/2026-12-11-ep003-next-short/05_audio episodes/2026-12-11-ep003-next-short/06_animation/scenes episodes/2026-12-11-ep003-next-short/06_animation/shot_plan.md episodes/2026-12-11-ep003-next-short/06_animation/frame_review.json episodes/2026-12-11-ep003-next-short/07_thumbnail episodes/2026-12-11-ep003-next-short/README.md episodes/2026-12-11-ep003-next-short/notes.md episodes/2026-12-11-ep003-next-short/run_plan.json
git commit -m "feat(v5): plan of record, v5 rules and skills, stage 4b/4c gates, 30 fps delivery, QA tools, pilot and ep003 records"
git log -1 --format="%an <%ae> %s"
```


## Session 6 (2026-12-13): WP2, step 5, sound

**Approved by the owner:** Kenney (Impact Sounds, RPG Audio; CC0), the Sonniss GDC Game Audio Bundle (royalty-free), the YouTube Audio Library. Not approved: OpenGameArt CC0, incompetech, Sonniss (skipped), Voice Design (no budget given, so **no credits were spent**; the cast voices stay library voices).

**Done:**
- `db/migrations/008_asset_origins_libraries.sql` (applied with `cog db migrate`): origins `cc0_library` and `royalty_free_library`; `cog asset add --origin` accepts them.
- `src/cogandcode/audio/library.py`: sidecars, the tagged index (`assets/audio/index.json`; a file with no sidecar is never placed), `place_events`, `ambience_cues` (J-cuts), `bar_cut_plan` (reveal on a downbeat, ±4 % speed, cut-in and cut-out on bar lines, whole-bar loops), `estimate_bpm`.
- `render/v5/director/tools/full_sound.py` now uses them, library first, procedural fallback. Unit tests: `tests/unit/test_audio_library.py` (6 tests); all 67 unit tests pass.
- Pilot audio only (no new video): `episodes/2026-12-11-dry001-v5-pilot/04b_animatic/sound_pilot_v5_snd/`: -14.0 LUFS, TP -3.07 dBTP, master, masking and AAC all pass, ducking 11.1 dB, 44 cues, procedural fallback (the libraries are empty). The library path was also run once on a synthetic test library (67 cues, bar cut `reveal_on_downbeat: true`, same pass results) and that output was deleted.

**Update (same day, after the owner connected Chrome):** Kenney Impact Sounds (130 files) and RPG Audio (52) were downloaded through the page's own "Continue without donating" button in Claude in Chrome, unzipped to `assets/audio/kenney/`, given sidecars with `library pack` (new bulk helper) and indexed (182 licensed files; `License.txt` kept beside each pack; zips in `assets/audio/inbox/`). Pilot audio re-rendered with 29 Kenney cues: -14.01 LUFS, TP -3.05 dBTP, master, masking and AAC pass. Kenney has no whoosh, ambience or music, so rewind and ambience stay procedural until Sonniss and the Audio Library arrive. **YouTube Audio Library (owner signed in to Chrome):** 8 "attribution not required" Country & Folk tracks (Irish trad, steady pulse) downloaded through Studio into `assets/audio/ytal/` (mp3, 75-140 bpm estimated by `estimate_bpm`, sidecars `royalty_free_library`, tags `music` + the Studio mood). The Audio Library's "Got it" terms banner was not clicked. `full_sound.py` picks the track nearest the plan's tempo (or `--track`); on the pilot it chose Ballinamona (90.7 bpm, stretch 1.029, reveal on bar 15, cut-out 51.41 s): -14.0 LUFS, TP -3.11, master, masking and AAC pass. **Not yet checked by ear:** whether a happy jig suits the pilot's calm bed, the bpm estimates (a trad tune may be half or double) and `first_downbeat` (assumed 0, mp3 encoder delay). Fewer than the 15-25 tracks first proposed; more can be added the same way. **Sonniss: skipped by the owner (2026-12-13).** Its bundles are 9-48 GB each in 5-14 parts (2024: 23.5 GB), far more than first estimated, so nothing was downloaded; whooshes, ambience beds and extra foley stay procedural.

**Blocked on the owner (not done, as first found):** I could not download anything. Kenney's download needs a signed link that the permission classifier blocked, so I did not work around it; Sonniss needs a sign-up; the Audio Library needs the owner's sign-in. The owner downloads the zips and drops them in `assets/audio/inbox/` (or unzips straight into `assets/audio/kenney/`, `assets/audio/sonniss/`, `assets/audio/ytal/`). Then: sidecar per file (`python -m cogandcode.audio.library sidecar <file> --library kenney --url <page> --licence "CC0 1.0"`, `--origin royalty_free_library` for Sonniss and the Audio Library, `--tags music --bpm N` for music), then `library index`, then re-run `full_sound.py` on the pilot to hear the real files.

**Open:** choosing the music track's `first_downbeat`; real-library tag coverage (steps, gravel, cloth) is unknown until the files exist.
