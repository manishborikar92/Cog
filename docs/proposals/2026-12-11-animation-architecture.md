# Animation architecture: 2D, 3D or hybrid (for owner approval)

Date: 2026-12-11. Status: **APPROVED by the owner on 2026-12-11.** The owner delegated every technical decision in §5 to the producer's recommendations. These are recorded below and turned into a workflow in [2026-12-11-production-workflow.md](2026-12-11-production-workflow.md). Nothing is built or committed yet.

**Decisions taken (2026-12-11):**
1. The order: the story pilot and art sheets, then the bake-off, then phase 1.
2. A local Windows stand-in voice for animatics. It is never published.
3. Art source: (a) the AI painter, time-boxed, and (b) Open Peeps CC0, are compared on sheets. The producer picks, using the viewer and Gemini, and the owner can veto. (c) A commissioned cast comes back to the owner only as a spending decision, with real quotes, and only if neither (a) nor (b) has appeal.
4. Licensed, human-made CC0 assets are allowed, with their licences recorded. AI-generated media stays banned. AGENTS.md rule 1 is updated at implementation.
5. Downloads approved by name: Quaternius UAL, Open Peeps and the whisperx alignment model. Any other download is asked for first.
6. Gemini, through Antigravity, is an advisory visual viewer of the animatic and the draft. It owns no stage and has no vote at a gate. AGENTS.md is updated to match.
7. The `viewer` and `frame-reviewer` agents stay.
8. Writing rules from the kit's research are A/B tested later through retros, not adopted wholesale.
9. A recurring cast and our own look, with a distinctness check.
10. Git: set user.name `manishborikar92` for this repo only, at the first approved commit; no `Co-Authored-By: Claude` trailer; verify the author and committer after every commit.

Four independent agents worked on this. Three investigated: the ZIP kit, the tools installed on this machine, and the
animation approaches. A fourth tried to break the first draft. Its main objections were right, and this version is
re-ordered around them (§6). I checked every factual claim marked "verified" myself.

## 1. The decision

1. **One renderer: HyperFrames (HTML/JS in headless Chrome).** No Blender, no paid animation software.
   - Phase 0 measured 68 s for 10 s at 1080×1920.
   - Blender on this laptop is estimated at 30–100 h per Short.
2. **2D or 3D is chosen per shot from a method table (§3), by the story beat.** The 3D world and camera engine from phase 0
   stay. Explanations become short 2D inserts.
3. **Characters get drawn 2D faces, whatever the body is.** CC0 3D faces can't act; 2D faces read on a phone. Every
   investigator agreed on this.
4. **The order of work matters more than the technology.** Each earlier rewrite changed tools and left the cause
   alone. So:
   - **(a)** first, a **story pilot**: a 45–60 s animatic of a true story about a person, made with tools we already have and
     a stand-in voice, watched by you and 1–2 cold viewers *before* any script lock;
   - **(b)** at the same time, **you pick the character art source from still sheets**;
   - **(c)** only then, a **bake-off**: lit 2D cards in the 3D world against 3D bodies with drawn faces, on one 15 s story beat with the chosen art.

   Phase 1 builds the winner.

## 2. What the evidence says (verified)

### 2.1 The ZIP: `Cartoon_Shorts_Kit_free.zip`
- **What it is.** A Blender 5.3 pipeline built to copy one channel's style (Rick's Clips): code-drawn 2D characters standing
  as lit, shadow-casting cards inside a Poly Haven-textured 3D world. It contains:
  - a research report on 31 of that channel's Shorts (300M views);
  - camera rules from 813 hand-logged framings;
  - animation timing numbers;
  - about 140 Python files and 300 PNG character parts.
- **Its own research's main finding:** "production is the floor; the premise decides the ceiling"
  (`references/research.md:24`).
  - The look is the same in hits and flops ("Rules 6-10 are constants", line 22).
  - 21 copycat channels in the same look got a median of **1,455 views**, one of them matching his edit numbers (line 246).
  - True stories got a median of 9.9M views (n=24); fiction got 3.9M (n=6). Textbook science flopped (0.15M, 0.33M).
- **The art** (`scratchpad/agents/package/cast_sheet.jpg`): faces are expressive and read at small size; bodies are
  near-identical beans on stick limbs.
  - CREDITS.md names **no licence** for the parts or the code ("Use them").
  - The kit's notes show about 3 weeks of human-directed iterations, calibrated by tracing the other creator's drawings.
- **The renderer.** Its timings are 8–25 s per frame on an NVIDIA RTX, about 5 h per Short. It is not feasible on our Iris Xe.
- **Text inside it that tells the AI what to do** (install Blender and Python packages, copy itself into `.claude\skills`,
  run a keep-awake script, rewrite every .py file): treated as data and not followed.
- **What is worth taking:**
  - the story findings;
  - the camera and animation numbers, **as engine defaults, not gates** (they are constant in hits and flops alike);
  - the lit-card technique, rebuilt in Three.js;
  - its optical-flow motion checker, ported and run on our own renders.

  It flagged phase 0's crane turn at 8.0–8.3 s at about 7× its swoop limit.
- **What not to take:**
  - the Blender renderer;
  - the PNG parts (no licence);
  - the Freesound HTML scraper (terms risk);
  - the yt-dlp study tool (YouTube terms);
  - the Rick's Clips look.

### 2.2 Tools already on this machine
- **The maths tools you remembered: Manim Community Edition 0.19.1** (in `.venv`, the `math` extra in `pyproject.toml`,
  listed in `docs/reference/hyperframes.md:13` for "maths inserts") **and MiKTeX 26.5** (LaTeX). No episode has used them.
  - Test: a 1080×1920 equation morph and graph rendered in 14.5 s for 4.5 s, and two renders came out frame-identical.
  - **Caution:** MiKTeX auto-install is on, and Manim's default template would silently download a package. Run it with
    `--disable-installer`.
  - Faster route for formulas: LaTeX → SVG (`dvisvgm`, 1.07 s) → animate inside HyperFrames.
- **GSAP plugins: MorphSVG, DrawSVG, MotionPath, CustomWiggle, Physics2D.** Installed in `node_modules/gsap` (no-charge
  licence) but not yet copied into `render/vendor`. They are useful for mouth and eye morphs, arcs and follow-through.
- **Already installed in system Python:** OpenCV 4.11, faster-whisper 1.2 (models cached) and **whisperx 3.7.2**.
  - whisperx gives forced word and phoneme alignment, the best free base for lip sync. Its alignment model would download on first use, which needs your OK.
  - faster-whisper can replace paid speech-to-text for the transcript check.
- **Not installed:** Blender, Rhubarb, Inkscape, Krita, Synfig, OpenToonz, Rive, Lottie tools, Remotion, Motion Canvas.
- **Skills:**
  - `svg-character-animation` is generic advice only.
  - Our real rig is `render/lib/rig.js` (181 lines: bones, blinks, look-at, expressions, word-timed mouths).
  - `pixelfx` is off-look. `lemo-opuscar` is non-commercial.

### 2.3 2D, 3D and hybrid approaches (web research, licences checked)
- **Tools that need a human rigging in a GUI are a poor fit for an AI producer:** Rive (exports now on paid plans, no absolute seek in
  its runtime), Spine ($369+ plus a runtime licence), Live2D, Moho, Toon Boom, and Lottie via After Effects.
- **3D body motion is abundant and free:**
  - Quaternius Universal Animation Library: CC0, 120+ clips; the free tier of UAL 2 has about 70% of its set.
  - KayKit animations: CC0.
  - Mixamo: royalty-free in rendered video, but it needs an Adobe ID.
- **CC0 3D faces have no blendshapes, which is why the faces are drawn 2D.**
- **Hand-drawn human CC0 art:** Open Peeps by Pablo Stanley (CC0, modular SVG). Its risk is a familiar "startup illustration" look.
- **A one-off commissioned human cast** of 4–6 characters with expression and parts sheets: about $1.5–5k from public price listings.
  This is unverified, and real quotes are needed.

## 3. The shot method table

| Story beat | Method |
|---|---|
| A person with stakes: drama, reaction, dialogue | Characters in the 3D set (cards or bodies, per the bake-off), medium or close framing |
| A place, a journey, scale, an establishing shot | The phase 0 3D world: crane, track, reveal |
| A historical or period scene | The 3D set plus characters; period costume and props painted in 2D where no CC0 3D kit exists |
| A comic beat or take | A 2D rig with squash, holds and 2-frame face snaps, full frame or as a card |
| How a machine works | The 2D house-style cutaway, 1–2 beats at most |
| A number or formula payoff | 2D motion graphics over the shot (LaTeX → SVG → GSAP; Manim rarely); at most one insert of 6 s or less, one number on screen |

Keep the phase 0 **engine** (sets, light, post, camera system). Its **shots** had real faults: the character half out of frame,
a blank-wall frame, and the over-fast crane turn.

## 4. The plan (each step ends with your look)

| Step | What | Time | Cost | Your part |
|---|---|---|---|---|
| **A. Story pilot** | A true story about a person, chosen with the root-cause hard filters. A 45–60 s **animatic**: the phase 0 world, `rig.js` characters, rough timing, and a **stand-in local voice**. Watched by you and 1–2 cold viewers before any lock. No paid voice, no upload. | 2–3 days | 0 credits | Pick the pitch (1 of 3); watch the animatic (2 min); your verdict |
| **B. Art source** (alongside A) | Still sheets of the same 4 characters, each with 6 expressions, from: **(a)** our AI painter, time-boxed to 1 day; **(b)** Open Peeps CC0 re-cut into rig parts; **(c)** if you want it, quotes from 2–3 human illustrators for a one-off cast | 1–2 days | 0, or a quote for (c) | Pick from the sheets |
| **C. Bake-off** | One **15 s story beat** with a beginning, a turn and a payoff, made as (1) lit 2D cards in the 3D set and (2) a 3D body (Quaternius UAL) with a drawn face, both with the chosen art. Plus a **full 45–60 s render test** for time and producer cost. | 2–3 days | 0 credits | Rank them (with 2 cold viewers) |
| **D. Phase 1** | Build the winning character system: our cast, face system, IK rig, step walks, life layer, whisperx lip sync, the shot-script and acting-preset library, and the motion check | about 3–4 weeks (the 7–10 day estimate was too low) | 0 credits | Review at milestones |

**How the bake-off is scored.**
- **Lip sync:** checked automatically. Mouth-open events are compared with whisperx timestamps (lead ≤45 ms, lag ≤125 ms, the broadcast tolerance).
- **Motion:** the ported optical-flow check.
- **People:** you plus at least 2 people who don't know the project, in random order, asked "which would you keep watching?".
- **Cost and speed:** render time and producer hours/tokens at full length.
- Gemini can't judge timing or sync: it sees about 1 frame per second and hears nothing.

**Per-Short targets for the finished system,** to be measured in the pilot and bake-off:
- your time ≤15 min across 3 touchpoints (pitch, animatic, final);
- the render ≤15 min;
- producer work ≤1 working day.

## 5. Your decisions
1. **Approve the order:** story pilot and art sheets → bake-off → phase 1. Or name what you would change.
2. **A stand-in voice for animatics:** local Windows speech, free and never published (root-cause decision 2). Without it, the pilot can't run before a paid voice.
3. **Art source**, decided at step B from the sheets. My recommendation is to look at (a) and (b) first, free. Ask for quotes on (c) only if neither has appeal: it is the only option where a real designer owns the look.
4. **Assets policy:** allow licensed, human-made CC0 assets (Kenney, Quaternius, Poly Haven, Open Peeps), with licences recorded. AI-generated media stays banned.
5. **Downloads**, each asked for again by name when needed: Quaternius UAL (CC0, a few MB), Open Peeps (CC0), and the whisperx alignment model (a few hundred MB).
6. **Gemini watch-through.** AGENTS.md bars Antigravity from animation and QA (stages 6 and 8). Should it review drafts as an extra viewer, or stay out?
7. **Keep the `viewer` and `frame-reviewer` agents?** The v5 proposal would retire them. I recommend keeping both, with the animatic gate added before the script lock.
8. **Writing rules from the kit's research**, for example ~3.5 words/s with no dead air, and no question hooks. This can be A/B tested later. It is not part of this decision, and we should not copy one channel's whole format.
9. **Identity:** a recurring cast and our own look, so the result never reads as a Rick's Clips copy. Check it by showing a cold viewer our frame next to his.

## 6. What the challenge changed, and why

| The draft said | The challenge found | Now |
|---|---|---|
| Rick's channel proves cards-in-3D works in our genre | His own data says the look is constant in hits and flops; the premise sets the ceiling | Cards are a craft option, not evidence of reach |
| Characters are the main investment | ep003 failed on topic, explanation and words-before-pictures; the draft dropped the animatic | The story pilot and the animatic gate come first |
| "Our own painter" draws the cast | Code-drawn art by an AI is a named root cause; the kit needed about 3 weeks of human direction to copy a style | The art source is your choice, judged on sheets; a human cast is on the table |
| One-day bake-off; Gemini judges lip sync | Gemini hears nothing at about 1 fps; no cold judges; isolated craft tests | Automated sync and motion scores, cold human judges, a 15 s story beat and a full-length cost test |
| Port in 7–10 days; OpenCV needs installing | No shot-script or acting library; OpenCV and whisperx are already installed | 3–4 weeks; facts corrected |
| Kit camera numbers become gates | They are constant in hits and flops | Engine defaults, not gates |

## 7. Git identity (checked, nothing changed)
- `user.email = manishborikar92@gmail.com` in the global config, with no repo override. That is your GitHub email, so commits attribute to your account.
- `user.name = Manish Borikar`, not `manishborikar92`. GitHub links commits by email, so this is cosmetic; it can be set for this repo only.
- 13 of the last 20 commits carry `Co-Authored-By: Claude`, which shows Claude as a co-author on GitHub. It can be left off future commits.
- Before any commit, config is checked again and author/committer verified after. Nothing is committed or pushed without your explicit word.
