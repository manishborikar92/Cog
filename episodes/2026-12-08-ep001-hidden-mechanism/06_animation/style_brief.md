# Style brief: The belt with two brains

**Episode:** 2026-12-08-ep001-hidden-mechanism · **Duration:** 48.0 s (storyboard timings; re-timed to the voice after the paid voice) · **Status:** animatic direction, written before the voice

## Direction

| Item | Choice |
| --- | --- |
| Family | **Blueprint Cutaway** (`blueprint-cutaway`). It is the storyboard's `family_hint` and the pillar's home family, because the story is literally "what's inside the box". |
| Palette variant | **navy** (the default): chalk lines `#e2e8f0` on navy drafting film, cut faces `#1d3a5f`. Brass is force (spring, pawl), cyan is motion (spool spin, the yank) and emerald is "locked". |
| Hero motif | **The ratchet wheel's single locked tooth.** Every payoff ends on the same tooth flashing emerald. |
| Signature shot | **Two-path split.** The camera tracks the belt sensor down one side of the ratchet and the car sensor up the other, and both meet on the same locked tooth. |
| Novelty | **A ruler that slides in as a live measurement** of webbing payout (B07), stopping short of the one-inch mark. |
| Characters | A technical-figure **hand** only (chalk outline, a cyan cuff), as the scale cue and the human action. No faces, no Cog, no mark. |
| Anti-repetition | `cog visual check`: **PASS**. The fingerprint is stored with `cog visual set`. |

## Beats

The times come from the storyboard durations. The audio cues are from `05_audio/cues.json`, with offsets in seconds from the beat start.

| Beat | Window | Shot | Camera | On-screen action | Acting | SFX sync |
| --- | --- | --- | --- | --- | --- | --- |
| B01 hook | 0.0–2.0 | Retractor in three-quarter section with the hand on the webbing | Static at frame 0, a 3% push on the click | The hand yanks, the webbing jerks 40 px, then the spool stops dead. The tooth flashes emerald at 1.6 s. | The hand: anticipation pull-back (0.15 s), then the yank. A recoil shake on the stop. | `whoosh` +0.0, `latch_click` +1.0 (moved to the stop, about 1.6 s) |
| B02 stakes | 2.0–8.0 | The same framing | A slow lateral track along the webbing | The hand draws the belt out slowly. The spool turns smoothly, the spiral spring winds tighter (brass), and a chalk "?" draws on above the housing. | The hand eases and stays relaxed. | `rustle` +0.0, `creak` +3.0 |
| B03 obstacle | 8.0–14.0 | The housing's cover | Section reveal: the shell slides away like a drawer | Three labels draw on in turn: spool, spring, ratchet wheel. A crossed-out chip and battery icon fade. | None | `metal_click` +0.0 (re-time one click per label at about +1.5, +2.7, +3.9) |
| B04 twist | 14.0–20.0 | Gear-iris at 14.0, then a closer section | The iris opens on a push-in to s 1.12 | Two small parts glow in turn: the weighted lever on the spool face (cyan) and the steel ball in its cup (brass). | None | `reveal_hit` at 14.0 (the iris), `riser` +0.0, `glass_tink` +3.0 (the second part glowing) |
| B05 payoff | 20.0–28.0 | Belt-sensor side of the ratchet | Signature shot, part 1: track down the left side | The spool spins up with cyan speed lines. The lever swings out against its hair spring and snaps into a tooth, the spool freezes, and the tooth flashes emerald. | None | `motor_whir` +0.0, `gear_ratchet` +2.67, `latch_click` +5.33 (on the catch) |
| B06 payoff | 28.0–37.0 | Car-sensor side, under the ratchet | Signature shot, part 2: track up the right side and settle on the same tooth | The housing jolts (8 px). The ball rolls up its cone, lifts the brass pawl, and the pawl drops into a tooth, which flashes emerald (the same tooth as B05). | None | `thud` +0.0 (the jolt), `clock_tick` +3.0 (the ball rolling), `latch_click` +6.0 (the pawl) |
| B07 payoff | 37.0–43.0 | Webbing exit slot with a ruler | Novelty: a static frame and a slight push | A ruler slides in. The webbing creeps out and stops short of the "1 in / 25 mm" mark. Both sensors appear as small insets pointing at the tooth. | None | `clock_tick` +0.0 (the ruler marks), `piston_thunk` +3.0 (the stop) |
| B08 loop | 43.0–48.0 | Pull back to B01's framing | Ease out to B01's exact camera | The hand rests on the webbing, ready to yank again. Everything matches frame 0 by 47.5 s. | The hand: a small grip tightening (anticipation for B01's yank) | `whoosh_fall` +0.0; the BGM carries the Cog motif in the last 0.5 s |

## Twist

The gear-iris closes and opens at `twist_at` = **14.0 s** (the start of B04). `scenes init` places it at the first twist beat. `reveal_hit` lands on the iris.

## Loop seam

From 47.5 s to 48.0 s the frame holds B01's opening state: the same camera, the hand on the webbing at the same pose, the spool at rest, no glow. The cut from 48.0 back to 0.0 reads as the hand starting its yank. QA's `loop_seam` check compares the last and first frames, and the target is ≤ 0.12.

## Notes for the real build (after the voice)

- Run `scenes data <id>` once `voice_timeline.json` exists, then re-time every row above to the voice. The `latch_click` cues move to the visual catch.
- Captions come from the overlay. Labels are 28 px or larger, the 1100–1400 caption band stays clear, and the safe area is top 200, bottom 420, right 140, left 60.
- Use the Blueprint Cutaway style test (`render/families/blueprint-cutaway/style-test`) as the worked example for the draw-on, the section slide and the hatching.
