# Pipeline v5: plan of record

Date: 2026-12-12. Status: **APPROVED. The architecture and the pilot script were locked by the owner on 2026-12-12, and the owner confirmed the video is finalized.** This is the single list of what is decided, what is left, in what order, and how each step is checked.** It links to the documents that hold the reasoning and does not repeat it. Where it and an older document disagree, this one wins: the conflicts are listed in §8.

**The goal (the owner's words, 2026-12-11):** every future video has exceptional storytelling, engaging scripts, expressive characters, professional-quality animation, cinematic direction, smooth camera movements, immersive VFX, SFX and BGM. The pipeline produces them consistently, with minimal human intervention and optimised AI credit use, as a long-term, reliable production system.

## 1. Source documents (read in this order)

| # | Document | Holds |
|---|---|---|
| 1 | [why-the-videos-fail](2026-12-11-why-the-videos-fail.md) | The 5 root causes every decision answers |
| 2 | [pipeline-v5-studio](2026-12-11-pipeline-v5-studio.md) | The studio idea: a library built once; each Short is data |
| 3 | [animation-architecture](2026-12-11-animation-architecture.md) | Approved 2026-12-11: the method table, the kit analysis, the decisions list |
| 4 | [production-workflow](2026-12-11-production-workflow.md) | Approved: roles, the studio libraries, stages 1–10, budgets, the build order |
| 5 | [continuity-and-camera](2026-12-11-continuity-and-camera.md) | Approved 2026-12-11: stage 4b, camera grammar, transitions, continuity checks, the updated stage table (§7), what prevents each failure (§8) |
| 6 | [characters-3d-vs-2d](2026-12-11-characters-3d-vs-2d.md) | The bake-off, the 2D recommendation, the redesign spec (§10) |
| 7 | `AGENTS.md`, [creative bible](../creative/creative-bible.md) | The current (v4) rules; rewritten in phase 1 (§5, step 2) |
| 8 | `episodes/2026-12-11-dry001-v5-pilot/notes.md` | The pilot's state, findings and usage |

## 2. Decisions register

### 2.1 Settled

| # | Decision | Where |
|---|---|---|
| D1 | One creative mind: the Claude producer session per Short writes, directs, builds and holds the gates. Antigravity does research (3), the thumbnail (7), metadata (9), retros (10), and may watch the animatic and draft as an advisory viewer with no vote. | v4, workflow §2 |
| D2 | **Three owner touchpoints per Short:** pick a pitch (`topic_pick`), watch the animatic (`script_lock` and the go-ahead for the paid voice), approve the final (`final_approval`). No technical questions to the owner. | workflow §7 |
| D3 | **Zero AI-generated media.** Licensed human-made CC0 or royalty-free assets are allowed, with each licence recorded. ElevenLabs is the voice only, generated once from the locked script through `cog-voice`. Cast voices are made once with Voice Design. | workflow §9 |
| D4 | One renderer: HyperFrames with Three.js. A 3D world, sets, light, weather and camera. | architecture, continuity §6 |
| D5 | **Characters are 2D cut-outs, standing in the 3D world as lit, shadow-casting cards.** They have a drawn face system, lip sync from the word alignment, and acting presets. **Locked by the owner 2026-12-12, built to the redesign spec (characters doc §10).** | characters doc |
| D6 | Explanations are 2D on surfaces in the world, reached by a camera move or a push-through. Captions are in screen space; labels are projected into the world. | continuity §6 |
| D7 | Stage 4b, the **scene and camera plan** (`scene_plan.json`), is the spine of the picture: set maps, blocking, line of action, world-state timeline, one camera path per scene, transitions, light. It is validated by `plan_check` before any build. | continuity §5.3 |
| D8 | Scripts are written **in scenes**, with every place or time change carrying a named transition from the allowed list. | continuity §5.2, §5.5 |
| D9 | The **animatic** (540×960, free local stand-in voice, temp music, ambience and key SFX) comes before `script_lock`. It passes the motion gate and the frame reviewer, then the owner watches it. | continuity §7 |
| D10 | Story selection uses 6 hard filters, plus a scene budget (about 5 jumps in 60 s at most) and a named signature shot and signature move. | workflow §5.1, continuity §5.1 |
| D11 | Every factual line maps to a claim with 2+ independent sources. Dates that sources disagree on are hedged (for example the pilot's "early 1900s"). | AGENTS.md rule 6 |
| D12 | Reviews: the viewer agent reads cold before the lock, and the frame reviewer gets the motion report and strips. Each gets at most 2 rounds, then the owner. A subagent is never resumed past about 150k tokens. | CLAUDE.md, continuity §5.12 |
| D13 | Delivery moves to 30 fps. The creative bible's pace and hook rules become A/B tests: pacing 150–165 words/min against the current pace, and the 1–2 word caption style. | workflow §9, continuity §5.2 |
| D14 | Git: commits only when the owner asks in that turn. Use the repo-local `user.name manishborikar92` / `user.email manishborikar92@gmail.com` with no Claude co-author line, and verify afterwards. | owner instruction |
| D15 | The narrator is heard, never seen. DB writes go only through `cog`. Secrets stay out of git and chat. Paid and public actions happen only after their gate, exactly once. | AGENTS.md rules 3–7 |
| D16 | Never overwrite a render the owner has seen; new outputs get new names. | owner instruction |

### 2.2 Superseded (do not revive)

- **3D bodies for characters** (Quaternius UAL, VRoid/VRM, mocap). The bake-off and the blind review chose 2D. The UAL download approval is no longer needed.
- **Step B "art sheets" as a separate step.** It is folded into phase 1 step 1a, where the house character style is set. Open Peeps (CC0, approved) is still compared as a parts source.
- **Per-beat cuts and the shot list as the picture plan.** Replaced by scenes, D7 and D8.
- **The 130 words/min cap.** Replaced by the A/B test in D13.

## 3. Quality requirements (each one is measured)

| Area | Requirement | Checked by |
|---|---|---|
| Story | Passes the hard filters; the viewer agent can retell it in one sentence; payoff on the last word | `cog-script`, viewer agent |
| Cuts | 0 hard cuts inside a scene; about 1 per 10 s overall; FAIL above 6 a minute; only transitions from the allowed list; at most 2 dissolves | `plan_check`, motion gate |
| Camera motion | 18–28 framing changes a minute; median speed 0.04–0.08 frame widths/s (FAIL outside 0.03–0.12); stillness at most 30%; always creeping at least 0.01 fw/s; no framing longer than 6 s; whips over 1.2 fields of view/s FAIL, over 0.6 WARN; `motion_check` never says FIX | `plan_check`, motion gate |
| Landings | Each framing lands 0.2–1.5 s before its word (6–12 frames is the aim); the camera holds still during payoffs | `plan_check` |
| Continuity | No character or prop jumps (walking ≤ 2.6 m/s; entrances and exits flagged); no pop-ins without a cause; the line of action held; no camera move during a time-lapse | `plan_check` (jump, pop and line checks still to be finished, §5 step 6) |
| Framing | The named subject is in frame and big enough; nothing important in the caption band (y 0.64–0.78) | frame probe, framing check |
| Characters | The proportion spec (characters doc §10); a visible neck; faces readable at phone size; each emotional beat has an expression **and** a gesture; props held by a drawn grip; no rig breaks | acting check (new), frame reviewer |
| Acting timing | Anticipation, accent, settle; holds; the expression changes just before the word; blinks; breathing | acting presets, frame reviewer |
| Lip sync | Lead ≤ 45 ms, lag ≤ 125 ms; lips closed at least 2 frames on m/b/p | lip-sync score against the whisperx alignment |
| Light | At least 2 light states; the light change carries the story turn; lanterns and windows really light their surroundings and themselves glow | frame reviewer |
| VFX | In-world with causes; one big moment per Short; screen-space effects limited to grain, vignette and depth of field | frame reviewer |
| Sound | −14 LUFS, −1 dBTP; voice ducking ≥ 8 dB; no SFX masking a word; one music bed throughout; one SFX per visible action; ambience J-cut 0.3–0.5 s at transitions; swell only at the turn or reveal | mix report |
| Text | Captions at the house position; labels in the world; chips only for a number or date the voice also says | frame reviewer, `cog-qa` |
| Delivery | 1080×1920, 30 fps, file specs, no black or frozen frames | `cog-qa`, motion gate |
| Budget | About 700–900 ElevenLabs credits once per Short; about 5 owner minutes; about 1 producer day; animatic about 3 min, draft and delivery about 7 min to render | `notes.md` usage line, retro |

## 4. Where things stand (2026-12-12)

- **Pilot `2026-12-11-dry001-v5-pilot` ("the overnight house"):**
  - Animatic v2c passes the motion gate (1 hard cut, 18.2 framing changes a minute, median 0.047 fw/s, 1% still) and 2 frame-review rounds. The owner judged it "improved significantly".
  - `script_lock` **passed** on 2026-12-12 (`--by user`). The pilot is a dry run that stops after stage 4: no voice.
  - Open minors for the next build: N01 (the rival's hat in the caption band at 10.1–11.2 s), N02 (no carpenters in the hook), F13, F14, F16.
- **Character bake-off:**
  - Files: `render/spike/v5-bakeoff`; outputs in `04b_animatic/bakeoff_A_vs_B.mp4` and `character_v1_vs_v2.mp4`.
  - The 2D cut-out won the blind review.
  - The redesign (variant C: 4.6 heads, neck, elbows, knees) was **approved by the owner on 2026-12-12**.
- **Tools in the repo:**
  - `src/cogandcode/qa/plan_check.py`, `motion_gate.py` and `qa/motion/`, plus `render/spike/v5-pilot/tools/` (`plan_to_js.py`, `frame_probe.py`, `temp_sound.py`).
  - The `cog-motion` entry point is declared in `pyproject.toml` but not installed, because `wheel` is missing.
  - `whisperx` and `faster-whisper` are not installed.
- **Published:** ep001; ep002 (`u5ipoBivTZQ`), public since 2026-12-11 21:30 IST.
- **Parked:** ep003 (Braess) at stage 8. Its voice is already paid for; no upload.
- **Retros:**
  - ep001 48 h: **overdue** (it was due 2026-12-11 21:30 IST).
  - ep002 48 h: 2026-12-13 21:30 IST.
  - ep002 7 d: 2026-12-18 21:30 IST.
- **Nothing since commit `cf5d4a6` is committed.** This includes all 6 proposals, this plan, the pilot episode, `render/spike/`, the QA tools and the `pyproject.toml` edit.

## 5. The remaining work, in order

Each step lists what it delivers and how it is verified before the next one starts.

| Step | What | Verified by |
|---|---|---|
| **0. Close this chat** ✅ | O1–O3 answered yes on 2026-12-12; the handoff package written (`docs/handoff/2026-12-12-v5-handoff.md`) | Done |
| **1. Housekeeping** | Commit the work (on the owner's word, D14). Install `wheel`, then `cog-motion` and `whisperx` (each a download; ask first, §6 O5). Run the ep001 retro and the ep002 retros on their dates. | `git log` shows the owner's identity; `cog-motion --help` runs; the retros are written |
| **2. Lock the rules** | Rewrite `AGENTS.md`, the creative bible and the producer, writer, animator, audio-producer, frame-reviewer and retro skills for v5. This covers D1–D16, rule 1's new CC0 wording, the stages 4a/4b/4c, the 30 fps delivery and the A/B tests. Register stages 4b and 4c in `cog` if the stage model needs it. | A fresh session reading only `AGENTS.md` can describe the v5 workflow correctly |
| **3. Phase 1a: the character system** | (a) The house character style and a parts grammar for any period cast (bodies, heads, hair, beards, clothes, hats), with Open Peeps compared, and a cel-style shading pass driven by the scene's light. (b) The rig: shoulders, elbows, hips, knees, a neck, hand and foot anchors, and a hand set (open, fist, point, grip) with props parented to the hand. (c) Drawn views (front, three-quarter, profile, back), chosen automatically from the camera angle. (d) The face system: 12+ expressions, gaze, blinks, mouth shapes, lip sync from word times. (e) Walk cycles with planted feet. (f) The acting-preset library (about 40, workflow §3), with anticipation, accent and settle. | A character sheet (every view, expression and hand) reviewed by the frame reviewer; the acting check passes on a test reel |
| **4. Phase 1b: the director engine** | Turn the animatic spike into a library: `scene_plan.json` is compiled into a HyperFrames project (sets, cast, blocking, world timeline, camera paths, transitions, light, VFX presets) with no scene code per episode. Camera keys are composed with the frame probe **against the real character heights**. | The pilot plan compiles with no hand code and passes `plan_check` and the motion gate |
| **5. Phase 1c: sound** | Curated human-made SFX and music libraries with licences recorded: each download named and approved, and the owner's one sign-in to the YouTube Audio Library. SFX placed automatically from plan events; music cut on bar lines; ambience with J-cuts; the mix report. Cast voices designed once (a paid step, §6 O6). | The mix report passes on the pilot |
| **6. Phase 1d: checks** | Finish `plan_check` (the jump, pop and line-of-action checks, subject size). Build the **acting check** (lip-sync offsets, foot contact, silhouette readability, "every emotional beat has an expression and a gesture"). Build the framing check. Add the motion gate to `cog-qa`. | Each check fails on a planted fault and passes on the pilot |
| **7. Acceptance 1: the pilot, recast** | Rebuild the overnight-house animatic with the full 2D cast, fixing N01, N02, F13, F14 and F16. It must include the rival's **double take acted in one continuous shot** (continuity §5.7). Measure what the bake-off skipped: lip sync against the alignment, the render time and cost for the full length, and a ranking by the owner and 2 cold viewers against v2c. | The owner watches it next to v2c; every gate in §3 passes |
| **8. Acceptance 2: the first real Short** | A new story through every stage (workflow §4 with continuity §7): 3 touchpoints, voice once, one scheduled upload. Measure the budgets against §3. | The 3 touchpoints; the usage line inside budget; the 48 h retro maps retention to scenes |
| **9. Resume the cadence** | Short after Short. Run the A/B tests (pacing, captions). Retros feed the filters and presets. Each library improvement benefits every later episode. | Retros at 48 h and 7 d; the pilot and acceptance renders kept as regression references |

## 6. Decisions waiting on the owner

| # | Decision | When |
|---|---|---|
| O1 | ✅ Yes (2026-12-12): the redesigned 2D character approved, the architecture locked | Done |
| O2 | ✅ Yes (2026-12-12): `script_lock` passed | Done |
| O3 | ✅ Yes (2026-12-12): "finalized" = O1 + O2, with the full-cast rebuild as step 7 | Done |
| O4 | Commit the uncommitted work under the owner's identity | Before the handoff (recommended) |
| O5 | Downloads: `wheel`, `whisperx` (with `faster-whisper`), any SFX or music library, any new set kit (Poly Haven and others are not yet approved by name). Open Peeps and the whisperx alignment model are already approved. | Step 1, step 5 |
| O6 | Spend: designing the cast voices once with Voice Design | Step 5 |
| O7 | The YouTube Audio Library sign-in (the owner does it once) | Step 5 |
| O8 | ep003: remake it later on v5 (its voice was made for the old script) or archive it | Any time |

**Proposed answer to O3.** "Finalized" means three things:
1. the owner approves the redesigned character;
2. the architecture is locked (O1);
3. the pilot script is locked (O2).

The full-cast rebuild of the pilot is then step 7, the first acceptance test of the new system in the fresh chat. Building the whole cast here would be done again in phase 1 and would strain this long conversation.

## 7. Still not allowed

- No AI-generated media of any kind.
- Never invoke `media-use` or `style-sampling`, nor the ElevenLabs SFX, music or TTS skills.
- No download that hasn't been approved by name. Never route around a refused download (for example the Kenney signed link).
- No voice generation before `script_lock`.
- No upload before `final_approval`.
- No git writes unasked.

## 8. Conflicts with older documents, resolved here

| Older text | Now |
|---|---|
| workflow §3: "Quaternius UAL motion and/or our 2D rig, per the bake-off winner" | The 2D rig (D5) |
| workflow §9 step B: art sheets from "our painter" and Open Peeps | Folded into step 3a |
| workflow §4: `shots.yaml` per beat | `scene_plan.json` in scenes (D7) |
| characters doc §9: "Next steps" | §5 of this plan |
| memory notes saying ep002 goes public on 12 Dec 18:00 | The receipt says 2026-12-11 21:30 IST |
