# Retro: 2026-12-09-ep001-next-short (WWII Britain Tried to Build a Warship Out of Ice)

Video ID: `CXWieqcIYZE` · Script title: *This Ice Won't Shatter* · Pillar: A · Published: `2026-12-09 21:30 IST` (`2026-12-09T16:00:00Z`) · Final runtime: `55.12 s`

## 48 h (2026-12-12 IST — overdue from 2026-12-11 21:30 IST)

| metric | value | target | verdict |
| --- | --- | --- | --- |
| Stayed to watch vs swiped away | not entered | ≥ 70% | not entered (Studio only) |
| Average percentage viewed (APV) | 80.2% (44 s avg of 55.12 s) | ≥ 100% | miss (−19.8 pp) |
| Engaged views | 645 (1,311 views; 498 min watched) | trend up | baseline (Short #1) |
| Tier-1 share (channel 28 d, sole public Short) | 43.27% (196 / 453 country-attributed engaged views: US 17.0%, GB 10.4%, DE 6.6%, CA 4.2%, NL 2.9%, DK 2.2%) | ≥ 40% | pass (+3.27 pp) |
| Engagement & subs | 29 likes (4.5% of engaged), 1 sub gained (0 lost), 0 comments, 0 shares | — | baseline |

Channel comparison (`cog brief`): `ep001` is the first and only Short with published analytics (`ep002` `u5ipoBivTZQ` is scheduled for `2026-12-12 18:00 IST`), so it sets the channel baseline (`645` engaged views, `80.2%` APV).

## Why

- **Hook & title/thumbnail pairing:** The title (*WWII Britain Tried to Build a Warship Out of Ice*) and the pre-publish designed thumbnail (`b`, *"ONE SHATTERS. / ONE DOESN'T."*, applied `2026-12-09T13:17:36Z`) created a strong curiosity gap, driving 1,311 views and 645 engaged views. However, **B01** (0.00–2.09 s) opens on a small cube under a press (*"This ice won't shatter."*) rather than the warship in the title, and **B02**'s carrier does not settle until 2.9 s before holding to 8.54 s—pushing `relative` retention down to its trough of **0.5480** at **6.06 s**. (Because Studio's stayed-vs-swiped figure is not entered, feed swipe-aways cannot yet be separated from post-swipe B01 exits.)
- **Pillar, visual/sound language & mid-video payoff:** Pillar A (`exploration: none` in `story.md`), built in `illustrated-diorama` (`arctic night`, `06_animation/style_brief.md`; `04_script/direction.md` did not exist yet for `ep001`). Once viewers reached the 14.25 s gear-iris (**B04**) and **B05**'s signature macro crack-chase + dent, retention flattened dramatically (`watch_ratio` 0.8884 at 14.33 s → 0.8124 at 27.56 s) and `relative` climbed steadily from **0.5892** (14.33 s) to **0.7717** (32.52 s) and **0.8611** (50.71 s).
- **Duration (55.12 s), second act (B08) & loop cut:** After the 1943 story resolves at *SHELVED 1943* (36.3 s), **B08** (36.97–45.54 s) spends 8.57 s in a single microscope viewport explaining nano-cellulose and protein glue, dropping `watch_ratio` from `0.7643` to `0.6605` (−10.4 pp). The **B10→B01 loop cut** (seam `0.007`, diving into the dome wall back to the press) drove early `watch_ratio` > 1.0 (`1.5566` at 0.55 s, remaining ≥ 1.00 until 9.92 s) via finisher replays (`0.5535` reached 55.12 s), but overall exits in B01–B02 and B08 capped APV at 80.2%.
- **QA checks comparison:** `08_qa/checks.json` for `ep001` predates `avg_shot_len`, `max_hold`, and `motion_density` (only `frozen_picture` ≥ 1.5 s pixel freeze was measured, passing thanks to slow 1.0→1.07 camera pushes). Even without a pixel freeze, the steepest post-hook drops (4.96–7.17 s) aligned with the **6.45 s single-shot B02 hold** after the ship settled at 2.9 s.

## Retention drops (time → beat/shot → likely cause)

Note: `04_script/panel_review.json` and `06_animation/shot_plan.md` do not exist for `ep001` (pre-v5 episode), so there is no scroll-panel swipe prediction to check; shot mapping uses `05_audio/voice/voice_timeline.json` and `06_animation/style_brief.md`.

- **0.55 → 1.65 s** (`watch_ratio` `1.5566 → 1.3612`, −9.77 pp per 0.55 s step; `relative` `0.6648 → 0.6051`) → **B01 (`hook`, 0.00–2.09 s)**, `S001` (*"This ice won't shatter."* 0.15–1.74 s), iso ice cube under steel press (slams 0.09 s, crack stalls 1.18 s, slow push 1.0→1.07) → **Likely cause:** Shorts-feed swipe-aways / early loop replay decay, compounded by opening on an abstract cube claim before the title's WWII warship stake appears.
- **4.96 → 5.51 s** (`watch_ratio` `1.2512 → 1.1876`, **−6.36 pp**) & **6.61 → 7.17 s** (`1.1302 → 1.0899`, **−4.03 pp**; 4.41→7.72 s falls `1.2822 → 1.0589`, −22.33 pp; `relative` bottoms at `0.5480` at 6.06 s) → **B02 (`stakes`, 2.09–8.54 s)**, `S002`–`S004` (*"…warship [pause 0.2] six hundred metres long, [pause 0.2] made of ice."*), single 6.45 s shot where the carrier glides in and **rests by 2.9 s**, followed only by a ruler draw, hull sheen, and slow push (with a 0.2 s pause at 4.97–5.17 s) → **Likely cause:** A 3.5+ s hold after the entrance tween finishes ("one shot per beat" dead air).
- **13.23 → 14.33 s** (`watch_ratio` `0.9225 → 0.8884`, −3.41 pp across two steps) → **B03 (`obstacle`, 8.54–14.25 s)** end, `S006` (*"and the whole block shatters."* 12.05–13.90 s) into the **gear-iris close** (13.80–14.25 s) → **Likely cause:** Viewers who watched for the shatter leave before the wood-pulp twist opens at 14.25 s.
- **43.54 → 44.10 s** (`watch_ratio` `0.6853 → 0.6682`, **−1.71 pp**; B08 36.93→45.20 s drops −10.38 pp) → **B08 (`twist`, 36.97–45.54 s)**, `S017` (*"…a protein that glues fibre to ice."* 41.23–45.19 s), single 8.57 s microscope viewport zoom (`1.0→1.38`) → **Likely cause:** Long static-viewport molecular explanation after the 1943 story already closed at `SHELVED 1943` (36.3 s).

## Learnings added or updated

- `[hypothesis, n=1]` Never hold a single shot past ~3 s after an entrance move settles; cut or shift camera/state every 2–3 s inside setup beats. (id 1)
- `[hypothesis, n=1]` Continuous mechanism-driven motion (riding a crack, physical impact) flattens mid-video drop-off better than static diagram/viewport holds. (id 2)

## For the next Short

1. **Break setup beats into 2–3 s shots (zero post-tween holds):** Never let an object settle at 2.9 s and hold to 8.5 s on a gentle push—cut to a new scale, angle, or cutaway on every sentence/clause to avoid the 5–7 s `relative` trough.
2. **Tie frame 1 to the title's promise and compress post-climax epilogues:** Bridge the hook directly into the headline's stake by 2 s, and keep secondary modern-day twists under ~4–5 s with active physical action rather than an 8.6 s diagram zoom.
