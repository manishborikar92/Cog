# Visual playbook

**Status:** research notes, not required reading. The binding craft rules and measured targets are in the [creative bible](creative-bible.md); this page keeps the evidence behind them: sources, the reference study log, patterns seen working and to avoid, and our own data.
**Maintained by:** the [visual-researcher skill](../../.agents/skills/visual-researcher/SKILL.md) (every 10 Shorts or monthly) and the retros (section 7). When the evidence here changes a rule, the rule is updated in the creative bible.
**Related:** [creative bible](creative-bible.md) · [thumbnail playbook](thumbnail-playbook.md) · [QA standard](../standards/qa-standard.md)

## 1. Evidence, stated honestly

There are three kinds of evidence here, and they are not equal:

- **Research:** film-editing measurements (Cutting and colleagues measured about 150 popular films from 1935 to 2005, and the average shot length fell from about 8–10 s in the 1960s to 3–4 s by 2005; [PMC summary](https://pmc.ncbi.nlm.nih.gov/articles/PMC3485803), [Cornell](https://news.cornell.edu/node/271563)), and multimedia-learning experiments (Mayer's principles; coherence was supported in 18 of 19 tests and signalling in 26 of 28; [Mayer, research-based principles](https://www.unh.edu/teaching-learning-resource-hub/sites/default/files/media/2023-06/itow-research-based-principles-for-designing-multimedia-instruction-mayer.pdf)).
- **Creator rules of thumb:** almost everything specific to Shorts (cut every 2–4 s, a hook in 1–2 s, a "viewed vs swiped away" rate of 70–90 %) comes from vendor blogs with no published dataset ([Opus](https://www.opus.pro/blog/ideal-youtube-shorts-length-format-retention), [vidIQ](https://vidiq.com/blog/post/get-more-views-youtube-shorts/), [1of10](https://1of10.com/blog/youtube-shorts-analytics/)). They are starting points only.
- **Our reference study (observational):** 10 fast-growing Shorts in or near our niche, watched and roughly measured on 2026-12-10 (section 3.1). The sample is small. It holds only winners, so there are no failures to compare against. Views per day depend on the topic, the title and the feed as much as on the visuals, and one observer did the measuring with a rough detector. Its patterns (section 5) are hypotheses for the retros to test, not findings.

**Our own retention data outranks all three** (section 7). Every target in section 4 is a starting value until the retros have calibrated it.

## 2. Craft principles, each as a rule we can check

Moved to the [creative bible](creative-bible.md), sections 3 and 5, where the producer reads them.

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

The canonical targets live in [docs/specs/canonical.md](../specs/canonical.md). The observational evidence on them stays here; retros decide any change.

**Note from the reference study** (2026-12-10, 10 Shorts, observational, section 3.1). Retired cut-rate quotas (`avg_shot_len`, `stake_by_5s`, `set_piece_every`, `hook_frame1`) are preserved here solely as historical context; active QA enforces `max_hold`, `motion_density`, and `sfx_visual_sync`.

- **`avg_shot_len`:** the median was about 2.2 s per visual change (range 1.2 to about 15 s), and 5 of 10 Shorts were above 2.0 s. Those five included the 3rd and 4th fastest-growing (~306k and ~230k views/day). The long-take Shorts kept moving through running mechanisms, camera moves and on-screen readouts, but QA counts only cuts, so they would fail this check. The retros should decide whether `avg_shot_len` keeps counting cuts only or also counts state changes within a shot.
- **`max_hold`:** supported. 7 of 10 had no static stretch of 1 s or more. The three exceptions were a 4.9 s stretch in which only a counter changed, a 1.1 s opening and an end card.
- **`stake_by_5s`:** 4 of 10 showed a person or hands by 1.4 s, 4 of 10 used "you" or a point-of-view camera, and 3 of 10 had no character; one Short counts in both of the first two groups. The retros decide whether "you" framing meets this target.
- **`set_piece_every`:** the 31–47 s Shorts moved to a new stage every 3–8 s, and the 61–169 s Shorts spaced their big set pieces about 10–25 s apart. 12–15 s sits inside that range.
- **`hook_frame1`:** 3 of 10 showed the question as text in frame 1. Only one of them used a text card on its own, held for under 1 s.

## 5. Patterns we have seen work

*(Filled by `visual-researcher`: one line per pattern, with where it came from and which Short used it.)* Patterns 1–12 come from the 2026-12-10 reference study (M = 10 Shorts, section 3.1; views per day as of that date). They are observations from a small sample, not proven causes. No Short has used them yet.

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
11. **Short, modest captions** — evidence: 7 of 10 burned in captions, every one showing 1–4 words at a time at a modest size, centred or lower-middle; none filled the screen, and Logibu tints one keyword — our brand captions (phrase pages and a highlight colour, [canonical spec](../specs/canonical.md)) already match. We don't need giant captions; tint the key noun in the shot's accent colour.
12. **Loop by matching the last frame to the first** — evidence: 3 of 10, e.g. Engineer Explain in hindi (it ends on the same wide view of the building it opened on), 8BitEngineering (it returns to the engine under its title) and OutwardAnimates (a black end card runs into the black opening card) — this is the loop rule of 2.7; the series-format Shorts skipped it.

## 6. Patterns to avoid

- **Tween in, then hold:** an element animates in and sits still for seconds. It is the single biggest reason Short #1 felt basic.
- **One shot per beat:** the storyboard beat is a unit of narration, not a shot. A 6 s beat is usually 3–5 shots.
- **Flat, dark diorama with unlit subjects** (Short #1's family default).
- **A recurring transition at the same story beat** in every Short; it turns a signature into a formula.

## 7. What our own data says

*(Written by `retro-analyst` at `+7d` retro: retention drops mapped cleanly to beats and shots, viewed-vs-swiped-away %, and updates to section 4 with evidence.)*

| Short | Viewed vs swiped | APV | Drops (time → beat → likely cause) | Bar change |
| --- | --- | --- | --- | --- |
| ep001 | not entered (Studio only) | 80.2% (44 s / 55.12 s; 645 engaged, 43.27% Tier-1) | 0.55–1.65 s → B01 hook press (−9.8 pp/step: feed swipe/replay + claim before warship stake); 4.96–7.17 s → B02 6.45 s single-shot carrier hold after 2.9 s settle (−6.4 / −4.0 pp, relative min 0.548); 43.54–44.10 s → B08 8.57 s microscope zoom (−1.7 pp) | none yet (n = 1 < 3; checks.json pre-avg_shot_len/max_hold; added learnings #1–#2 as hypotheses) |
