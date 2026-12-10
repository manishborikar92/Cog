# Visual playbook

**Status:** the researched craft knowledge behind every Short's look and motion (plan section A). The director worker applies it in `04_script/direction.md`, the art-director judge grades against it, and QA measures the quality bar (section 4).
**Maintained by:** the pipeline itself, through the [visual-researcher skill](../../.agents/skills/visual-researcher/SKILL.md): a refresh every 10 Shorts or monthly, and the 48 h retro re-calibrates section 4 from our own retention data (section 7). The owner is never required.
**Related:** [brand core](brand-core.md) (identity only) · [storytelling](storytelling.md) · [thumbnail playbook](thumbnail-playbook.md) · [QA standard](../standards/qa-standard.md)

## 1. Evidence, stated honestly

There are three kinds of evidence here, and they are not equal:

- **Research:** film-editing measurements (Cutting and colleagues measured about 150 popular films from 1935 to 2005, and the average shot length fell from about 8–10 s in the 1960s to 3–4 s by 2005; [PMC summary](https://pmc.ncbi.nlm.nih.gov/articles/PMC3485803), [Cornell](https://news.cornell.edu/node/271563)), and multimedia-learning experiments (Mayer's principles; coherence was supported in 18 of 19 tests and signalling in 26 of 28; [Mayer, research-based principles](https://www.unh.edu/teaching-learning-resource-hub/sites/default/files/media/2023-06/itow-research-based-principles-for-designing-multimedia-instruction-mayer.pdf)).
- **Creator rules of thumb:** almost everything specific to Shorts (cut every 2–4 s, a hook in 1–2 s, a "viewed vs swiped away" rate of 70–90 %) comes from vendor blogs with no published dataset ([Opus](https://www.opus.pro/blog/ideal-youtube-shorts-length-format-retention), [vidIQ](https://vidiq.com/blog/post/get-more-views-youtube-shorts/), [1of10](https://1of10.com/blog/youtube-shorts-analytics/)). They are starting points only.
- **Our reference study (observational):** 10 fast-growing Shorts in or near our niche, watched and roughly measured on 2026-12-10 (section 3.1). The sample is small. It holds only winners, so there are no failures to compare against. Views per day depend on the topic, the title and the feed as much as on the visuals, and one observer did the measuring with a rough detector. Its patterns (section 5) are hypotheses for the retros to test, not findings.

**Our own retention data outranks all three** (section 7). Every target in section 4 is a starting value until the retros have calibrated it.

## 2. Craft principles, each as a rule we can check

### 2.1 Shot grammar

- **A new visual idea at least every 2 s.** A "visual idea" is a cut, a camera move that changes what we see, a reveal or a transformation, not a wiggle. *Check:* average shot length ≤ 2.0 s and no hold over 1.0 s (QA metrics).
  - *Observed (reference study, section 3.1):* 4 of 10 studied Shorts ran long continuous takes (one shot of about 4 s or more, up to the whole 31 s) and kept them alive with state changes: a new speed tier, a counter crossing a value, a new scale level. Such a change fits the definition above when it changes what the viewer reads. QA's cut-based check doesn't detect it yet (see the note under section 4).
- **Vary shot length.** Variation, not only speed, is what film editing converged on (Cutting's 1/f finding; contested, so treat it as a hint). Mix 0.5–1 s punches with 2–3 s moves; never a metronome. *Check:* the shot plan's lengths are not all within ±20 % of each other.
- **Scale ladder.** Every sequence moves through at least two scales: wide (where are we), medium (what is happening), close (the detail that matters). The twist is usually a close-up or an extreme scale jump.
- **Screen direction holds.** Something moving left-to-right keeps moving that way across the cut, unless the reversal is the point.

### 2.2 Staging and silhouette

- **One read per shot.** The viewer's eye lands on one subject; everything else supports or recedes. *Check:* blur the frame to 27×48 px — the subject still reads as a shape (the same squint test the thumbnail uses).
- **The subject fills the frame in hero shots:** its box covers ≥ 40 % of the frame.
- **Silhouette first.** A pose or object must read as a solid black shape. Overlapping limbs and parts in front of the body fail.
- **Depth in every shot:** at least a foreground, the subject plane and a background, separated by value, scale, haze or parallax.

### 2.3 Motion (the twelve principles, applied)

From the Disney animators' twelve principles (Thomas and Johnston, *The Illusion of Life*), the ones that matter most at 60 fps on a phone:

- **Anticipation → action → follow-through and settle** on every significant move. Nothing starts or stops dead.
- **Ease, never linear,** except mechanical motion that is meant to feel mechanical.
- **Arcs** for anything organic or thrown.
- **Secondary action:** while the primary thing moves, something reacts (dust, a wobble, a shadow, a glint).
- **Squash and stretch** sized to the material: big for soft things, a 2–4 % flex for "solid" ones, none for glass until it breaks.
- **Exaggeration for clarity:** a force that matters should look like it matters.

*The motion standard (QA):* every shot has primary motion, secondary motion and camera motion; every SFX hit has a visual impact (squash, shake, flash or cut) within about 80 ms; holds are capped at 1.0 s.

### 2.4 Camera language

- **Push in** to raise tension or focus; **pull out** to reveal scale or consequence.
- **Whip pan** for a fast change of place or idea; **dolly-zoom** for a disorienting realisation; **dive-through** to go inside a thing; **orbit** to show an object in three dimensions.
- **Handheld drift** (a small seeded wander) keeps "still" shots alive; it is the default for any shot without a designed move.
- **Low angle** makes a thing powerful; **high angle** makes it small or vulnerable.

### 2.5 Colour and light for mood

- **Two or three colour masses per frame:** a dominant field, a subject colour that contrasts with it, and one accent. The accent marks what matters and is used nowhere else in that shot. *Observed:* 5 of 10 studied Shorts flashed one accent colour on the part being named, at the moment it was named (section 5, pattern 8).
- **Value carries depth and focus;** hue carries meaning. The brightest value and the highest contrast go on the subject.
- **One motivated key light** per scene, a rim to separate the subject, and atmosphere (fog, light shafts, particles) to show the light.
- **Colour script:** the palette moves with the energy curve. A cold, desaturated stretch makes a warm reveal land; a palette that never changes flattens the story.
- **Darkness is a choice, not a default.** A night or dark palette needs bright, lit subjects; a frame whose mean luminance is low and whose subject is not lit reads as murky on a phone (Short #1's lesson). *Observed:* 3 of 10 studied Shorts had a dark stretch. In each one the story motivated the dark (night traffic, re-entry, underground), the stretch lasted under about 20 s, and the subject stayed bright or emissive (tail lights, plasma glow). The other 7 stayed mid- to high-key (section 3.1).

### 2.6 Kinetic type and on-screen text

- **Coherence and signalling** (Mayer): remove what doesn't serve the idea, and cue what matters (an arrow, a highlight, a label that appears at the moment it's spoken).
- **Captions stay** even though Mayer's redundancy principle argues against duplicating narration as text: most Shorts are watched without sound at first, and the redundancy evidence is the weakest of the principles (8 of 12 tests). But nothing else on screen repeats the narration word for word.
- **Labels and numbers** are ≥ 28 px, appear on the beat they are spoken, and leave before they become clutter.

### 2.7 Retention structure for short-form

- **The first frame is the hook.** The first 1–2 s decide whether a viewer stays (creator consensus, unverified). Frame 1 shows the question in motion: no logo, no title card, no slow fade-in. *Observed:* 8 of 10 studied Shorts were already moving at 0.0 s. 3 of 10 also showed the question as text in frame 1: 2 laid it over the moving subject, and 1 used a text card on black that lasted under 1 s (section 3.1).
- **A human or character stake by 5 s.** Someone who wants something, fears something or is fooled by something. *Observed:* 4 of 10 studied Shorts showed a person or hands by 1.4 s, and 4 of 10 made the viewer the protagonist ("you", or a point-of-view camera). 3 of 10 had no character at all, and one Short did both of the first two. See the note under section 4.
- **One "wow" set piece every 12–15 s:** a moment built to be remembered (a transformation, a scale reveal, a destruction, an impossible object).
- **Each beat opens a new question** before it closes the last one.
- **The loop:** the last 0.5 s sets up frame 1, so a replay feels like a continuation. *Observed:* 3 of 10 studied Shorts closed a clear visual loop. The two series-format Shorts ended on a real-world reveal or an end card instead.

## 3. Studying references

When a story has a strong visual world (an era, a machine, a natural phenomenon), the director worker may study how strong work depicts it, and record only **abstracted patterns** in `direction.md` (palette logic, lighting, hook type, shot rhythm, payoff type).

- **Allowed:** web search, reading articles, viewing videos in the browser, measuring rhythm by watching.
- **Never:** downloading, copying, tracing, or imitating a specific video or artist. It is the same zero-AI, original-only rule as everywhere else.
- **Finding references:** use `cog-yt videos search --query "<terms>" [--days 90] [--limit 25]`. It is read-only, keeps to Shorts length and sorts by views per day ([cog-yt reference](../reference/yt-cli.md)). Then watch the picks in the browser. `search.list` has a small daily quota, so plan the queries; a study needs about 8 at most.

### 3.1 Reference study log

**2026-12-10, first study (visual-researcher).** We ran 7 `cog-yt videos search` queries over the last 90 days, covering engineering how-it-works, physics animation, everyday mechanisms, invention history, materials and hidden mechanisms. From the results we picked 10 fast-growing Shorts in or near our niche: 9 animated and 1 live-footage video, used only for rhythm and captions. We watched them in the in-app browser.

*How we measured:* frames were sampled in the page at 10 fps (5 fps for the two Shorts over 100 s), each scaled to 27×48 px and compared by luma.
- A **visual change** is a mean frame difference of at least 22/255, counted again only after a 0.25 s gap. It catches cuts and fast camera moves and misses slow dissolves.
- A **static stretch** is 1 s or more with a mean difference under 1.5/255.
- Contact sheets were viewed on screen only. Nothing was downloaded, saved or traced.
- Views per day are the figures the search returned on that date.

| Channel (topic) | Views/day | Length | Medium | Changes in first 10 s | s per change | Longest static stretch |
| --- | --- | --- | --- | --- | --- | --- |
| Zack D. Films (a toy's invention) | ~674k | 31 s | 3D, character | 9 | 1.3 | none |
| Odd Tilt (inventing the door) | ~386k | 33 s | 3D, character | 10 | 1.2 | none |
| The Universe Disagrees (phantom traffic jams) | ~306k | 61 s | low-poly 3D simulation | 2 | 4.0 | none |
| OutwardAnimates (a tungsten rod dropped from orbit) | ~230k | 67 s | 3D | 4 | 5.2 | 4.9 s (only a counter changing) |
| Engineer Explain in hindi (elevator engineering) | ~172k | 47 s | 3D | 5 | 1.5 | none |
| Explaining Medicals (why fingers never touch) | ~129k | 31 s | illustrated, one continuous zoom | 0 | ~15 (one zoom) | 1.1 s (opening) |
| Logibu (the pumpjack) | ~121k | 110 s | 3D | 6 | 2.3 | none |
| 8BitEngineering (rotary engine) | ~103k | 36 s | pixel art, one locked view | 2 | ~7 (one view) | none |
| Stumblework Studios (inventing the film projector) | ~53k | 169 s | low-poly 3D | 4 | 2.0 | 2.4 s (end card) |
| SMART SQUIRREL (titanium vs tungsten) | ~49k | 66 s | live footage | 9 | 1.5 | none |

Medians: 4.5 changes in the first 10 s and about 2.2 s per change. There was no visible relation between cut rate and views per day: the two fastest-growing Shorts changed about every 1.2–1.3 s, and the next two only every 4–5 s.

## 4. The quality bar

The measurable targets. QA measures the ones marked *auto* on every render; the art-director judge and the QA reviewer judge the rest. The retro re-calibrates them (section 7).

| Id | Target | Measured by | Evidence |
| --- | --- | --- | --- |
| `avg_shot_len` | average shot length ≤ 2.0 s | auto (`cog-qa`, scene cuts) | creator rule of thumb (cut every 2–4 s), tightened for animation; film ASL trend |
| `max_hold` | no stretch longer than 1.0 s without meaningful change | auto (`cog-qa`, frame difference) | our Short #1 diagnosis (tween in, then hold) |
| `motion_density` | visible motion in essentially every frame | auto (`cog-qa`) | motion standard |
| `sfx_visual_sync` | every SFX hit has a visual impact within ±80 ms | auto (`cog-qa`) | motion standard |
| `hook_frame1` | frame 1 shows the question in motion | judge (art director, QA blind test) | creator consensus on the first 1–2 s |
| `stake_by_5s` | a human or character stake by 5 s | judge | storytelling practice |
| `set_piece_every` | one set piece every 12–15 s | shot plan + judge | creator rule of thumb |
| `subject_fill` | hero-shot subject box ≥ 40 % of the frame | judge (key frames) | staging practice |
| `narration_wpm` | ≤ 130 wpm, with planned silences on the big moments | auto (`cog-script` estimate) | explainer planning range 130–150 wpm, lower end for dense material ([Typecast](https://typecast.ai/learn/words-per-minute-voice-over-script-length/)) |
| `not_murky` | lit subjects; no dark, low-contrast hero frames | judge (key frames) | Short #1's lesson |

**Note from the reference study** (2026-12-10, 10 Shorts, observational, section 3.1). No target has changed; the retros decide.

- **`avg_shot_len`:** the median was about 2.2 s per visual change (range 1.2 to about 15 s), and 5 of 10 Shorts were above 2.0 s. Those five included the 3rd and 4th fastest-growing (~306k and ~230k views/day). The long-take Shorts kept moving through running mechanisms, camera moves and on-screen readouts, but QA counts only cuts, so they would fail this check. The retros should decide whether `avg_shot_len` keeps counting cuts only or also counts state changes within a shot.
- **`max_hold`:** supported. 7 of 10 had no static stretch of 1 s or more. The three exceptions were a 4.9 s stretch in which only a counter changed, a 1.1 s opening and an end card.
- **`stake_by_5s`:** 4 of 10 showed a person or hands by 1.4 s, 4 of 10 used "you" or a point-of-view camera, and 3 of 10 had no character; one Short counts in both of the first two groups. The retros decide whether "you" framing meets this target.
- **`set_piece_every`:** the 31–47 s Shorts moved to a new stage every 3–8 s, and the 61–169 s Shorts spaced their big set pieces about 10–25 s apart. 12–15 s sits inside that range.
- **`hook_frame1`:** 3 of 10 showed the question as text in frame 1. Only one of them used a text card on its own, held for under 1 s.

## 5. Patterns we have seen work

*(Filled by the visual-researcher and the director worker: one line per pattern, with where it came from and which Short used it.)* Patterns 1–12 come from the 2026-12-10 reference study (M = 10 Shorts, section 3.1; views per day as of that date). They are observations from a small sample, not proven causes. No Short has used them yet.

1. **Frame 1 is an action already under way** — evidence: 8 of 10, e.g. Zack D. Films, ~674k/day (hands already mid-action at 0.0 s), and Engineer Explain in hindi, ~172k/day (the camera is already travelling, and the key part flashes red at 0.5 s); 3 of 10 also put the question as text over frame 1 — start our first shot in the middle of a move, with a change inside the first 0.5 s; any question text sits over the moving subject.
2. **"You invented it": problem, naive fix, failure, better fix** — evidence: 3 of 10, e.g. Odd Tilt, ~386k/day, Logibu, ~121k/day, and Stumblework Studios, ~53k/day; a fourth, Engineer Explain in hindi, builds its machine part by part — the narrator speaks to "you", each rung is one 3–8 s stage, and the payoff is the finished, familiar machine. It suits invention-history and how-it-works stories.
3. **The viewer is the protagonist (second person or point of view) instead of an on-screen character** — evidence: 4 of 10, e.g. The Universe Disagrees, ~306k/day, which opens on a chase camera behind "your" car; also Odd Tilt, Logibu and Stumblework — it gives a stake at 0 s with no host or mascot, which fits "the narrator is heard, never seen".
4. **The familiar object first, then the jump to its strange version** — evidence: 3 of 10, e.g. Logibu, ~121k/day (a drink and a straw, then the straw becomes kilometres long underground), Explaining Medicals, ~129k/day (two fingers touching), and Stumblework (a dot drawn in a flipbook) — open on the everyday thing the mechanism hides in, then jump in scale or place within about 5 s.
5. **One continuous take, kept alive by state changes** — evidence: 4 of 10 were built on long takes, e.g. 8BitEngineering, ~103k/day (one locked view of a running engine that steps through slow-motion tiers up to real speed), Explaining Medicals, ~129k/day (a single 31 s zoom), plus a ~7 s orbit (The Universe Disagrees) and a long fall (OutwardAnimates, ~230k/day) — a mechanism that never stops, plus a new tier, label or scale level every 3–6 s, can stand in for cuts. QA's cut count misses it (note under section 4).
6. **A live readout carries the escalation** — evidence: 3 of 10, e.g. OutwardAnimates, ~230k/day (a speed counter that climbs to about 9,000 km/h during the fall), 8BitEngineering (a slow-motion tier label and an RPM gauge) and Explaining Medicals (a scale bar and a numbered level card) — draw the counter, gauge or scale bar in code, drive it from the physics, and make its thresholds the beats.
7. **The powers-of-ten dive** — evidence: 3 of 10, e.g. Explaining Medicals, ~129k/day (skin to cells to molecules to atoms in one zoom), Logibu (the camera plunges down the well at 5–9 s) and OutwardAnimates (a fall through the layers of the atmosphere) — our dive-through move plus the scale ladder (2.1, 2.4); give each level its own colour mass so the change reads without words.
8. **One accent colour flags the part being named, on the word** — evidence: 5 of 10, e.g. Engineer Explain in hindi, ~172k/day (the columns go red, later the rails go orange), Stumblework (red on the active part), Zack D. Films (a yellow outline), Logibu (a red arrow) and The Universe Disagrees (a ring around one car) — apply the accent rule of 2.5, timed to the narration (signalling, 2.6).
9. **The colour script follows the problem** — evidence: 3 of 10, e.g. The Universe Disagrees, ~306k/day (day turns to night as the jam peaks, mean luma from ~130 down to ~35, then dusk for the fix), OutwardAnimates (blue Earth, then dark with a plasma glow, then a white flash at impact) and Logibu (a daylight lawn, then dark earth underground) — darken for the crisis while keeping the subject emissive or rim-lit, then brighten or flash for the payoff.
10. **The payoff is the familiar real thing, revealed as the sum of the steps** — evidence: 5 of 10, e.g. Logibu (the model gives way to a field of real pumpjacks), Zack D. Films (the toy as everyone knows it), Stumblework, Odd Tilt and Engineer Explain in hindi — end on the recognisable object. Ours stays code-drawn (hard rule 1: no footage), so the "real" moment has to be a pull-out to full scale or a shift in style.
11. **Short, modest captions** — evidence: 7 of 10 burned in captions, every one showing 1–4 words at a time at a modest size, centred or lower-middle; none filled the screen, and Logibu tints one keyword — our brand captions (phrase pages and a highlight colour, [brand core](brand-core.md)) already match. We don't need giant captions; tint the key noun in the shot's accent colour.
12. **Loop by matching the last frame to the first** — evidence: 3 of 10, e.g. Engineer Explain in hindi (it ends on the same wide view of the building it opened on), 8BitEngineering (it returns to the engine under its title) and OutwardAnimates (a black end card runs into the black opening card) — this is the loop rule of 2.7; the series-format Shorts skipped it.

## 6. Patterns to avoid

- **Tween in, then hold:** an element animates in and sits still for seconds. It is the single biggest reason Short #1 felt basic.
- **One shot per beat:** the storyboard beat is a unit of narration, not a shot. A 6 s beat is usually 3–5 shots.
- **Flat, dark diorama with unlit subjects** (Short #1's family default).
- **A recurring transition at the same story beat** in every Short; it turns a signature into a formula.

## 7. What our own data says

*(Written by the retro-analyst at every 48 h and 7 d retro: the retention curve's drops mapped to beats, the "viewed vs swiped away" rate, and any change to section 4 with its reason.)*

| Short | Viewed vs swiped | APV | Drops (time → beat → likely cause) | Bar change |
| --- | --- | --- | --- | --- |
| ep001 | pending | pending | pending (retro due 48 h after 2026-12-09 16:00 UTC) | none yet |
