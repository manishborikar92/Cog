# Shot plan: 2026-12-10-ep002-next-short

Stage 6, on the real clock: the voice is `05_audio/voice/voice_timeline.json` (56.97 s) and every SFX time is a hit in the final mix, `05_audio/cues.json`. The look is the `## Look` section of `04_script/direction.md`. This plan replaces the stage-4 animatic plan (51.0 s, stand-in voice).

**Sets (each with its own camera):** MAZE (an original seeded 28 × 36 tile grid, the amber wedge, Pinky, Blinky, lane, bracket), CHIP (a Z80 register-file schematic), REG (the 16-lamp `HL` register with the H | L wall, byte labels, a hex readout above and a sum row below).

**Story geometry:** the wedge at column 17, row 24; the intended up-target 4 tiles above it, in the open lane (amber dashed ring); the bugged target 4 up and 4 left, inside a wall block (crosshair centred half a tile inside it, coral hatch); the right-facing target 4 tiles ahead on row 24.

**Compositions (reused from the animatic build, retimed in part 2):** `b01` 0.00–4.10 · `b02` 4.10–10.33 · `b03` 10.33–18.24 · `b04` 18.24–27.55 · `b05` 27.55–37.10 · `b06` 37.10–52.60 · `b07` 52.60–56.97.

## Shots

Framing: W wide, M medium, C close, EC extreme close. Spoken words are quoted with their voice-timeline start.

| # | Window (s) | Comp | Set | Framing | Camera move | Primary action | Secondary action | SFX hit (cues.json) | Set piece / seam |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | 0.00–0.80 | b01 | REG | EC on the H \| L wall, rot −3° | push 2.6→3.0, roll −3→−1 | frame 1: the coral carry orb (`1`) erupts out of L's top lamp; the wall flashes coral | sparks spray, 8 px shake; only the letters `H` and `L` show (no hex, no subs) | glitch 0.00 (wall flash) | SP1 starts; loop seam (= S49's last frame) |
| 02 | 0.80–2.16 | b01 | REG | C → M | track the orb right → left over the wall, then pull back and tilt down the wall, which runs on as a glowing line ("this line" 1.63) | the orb lands in H's bottom lamp at 1.53: lamp lights coral, 3 % register flex | Pinky's magenta tether hangs from the orb's lower rim and drags down out of frame on the tilt | metal_click 1.53 (landing) | SP1 |
| 03 | 2.16–3.10 | b01 | MAZE | M, lane and wall block | whip-in from above (expo.out), slow push | the crosshair is yanked sideways from the lane into the wall block and spins 90° | Pinky's eyes snap after it; tag `1 BIT · BROKE IT` top-left (2.25–3.90, ends before x 940) | glass_tink 2.16 (yank: squash, 8 px shake, flash) | SP1 ends |
| 04 | 3.10–4.10 | b01 | MAZE | C on Pinky (≈ 320 px) | push-in, roll 0→2° | "smartest ghost" (3.35): Pinky lurches toward the wrong target, eyes darting | light pool under her, tether pulled taut to the wall | — | — |
| 05 | 4.10–5.10 | b02 | MAZE | M low angle, rot −8° | tracking right with the wedge | the wedge (≈ 160 px) runs right along its corridor: "you" | chomp, light pool, graticule drift | — | stake at 4.1 s |
| 06 | 5.10–6.04 | b02 | MAZE | C on the junction ahead | push toward the junction | the wedge reaches the junction; anticipation squash before the turn | an amber ring brightens on the junction tile | — | — |
| 07 | 6.04–7.00 | b02 | MAZE | C → M | tilt up as the lane draws on | "up," (6.10): the wedge turns up at 6.04, squash 1.3 / 0.75 | amber ring flash, 8 px shake; the lane draws upward ahead | ui_toggle 6.04 (turn) | — |
| 08 | 7.00–9.30 | b02 | MAZE | W high angle → M | slow push, then follow Pinky down and push in on the swerve | Pinky dives at least 4 tiles down the column toward the wedge ("dodged Pinky" 7.34), then swerves hard left with the apex at 8.80 | motion trail; dashed tether to her crosshair still parked in the wall | whoosh_fall 8.80 (swerve apex, 4 px shake) | — |
| 09 | 9.30–10.33 | b02 | MAZE | C on the parked crosshair | push-in 2.0→2.5 | "You didn't." (9.12): tag `NOT SKILL` slams in at 9.30, clear of the tether | crosshair jitters inside the block; lane glows at right | thud 9.30 (tag slam, 8 px shake) | — |
| 10 | 10.33–13.11 | b03 | MAZE | C → W full grid → W top-down | one continuous pull-out (scale ladder), then drift and slight roll | the grid lights in a wave; edge rulers draw along the top and left (no counting digits); `28 × 36 TILES` pops above the board's top-left at 11.95 ("thirty-six") | wedge keeps running right; walls glow up row by row | whoosh_fall 10.33 (pull-out starts with a flash) | — |
| 11 | 13.11–14.60 | b03 | MAZE | M behind the wedge | tracking right | the grid locks (tile edges flash chalk for 3 frames, 2 % board bump); "Blinky chases you" (13.15): Blinky enters behind the wedge, his dotted vector reaching for the wedge | Blinky's eyes lead; wedge chomps | clock_tick 13.11 (grid lock flash) | — |
| 12 | 14.60–15.60 | b03 | MAZE | C on the wedge | push 2.6→3.0 | lock-on brackets snap from 2.2× to 1× onto the wedge's own tile | small shake; Blinky's vector solidifies | data_blip 14.60 (bracket snap) | — |
| 13 | 15.60–17.40 | b03 | MAZE | W pincer → M ahead | orbit 0→4°, then pan right ahead of the wedge | "Pinky ambushes" (15.23): Pinky appears up-right; "four tiles ahead" (16.51): the four tiles ahead of the wedge light one by one, no digits (16.55, 16.75, 16.95, 17.15) | each tile pops 1.1× as it lights | — | — |
| 14 | 17.40–18.24 | b03 | MAZE | C on the 4th tile | push 3.0→3.3, rot 3° | tag `4 TILES AHEAD` on the 4th tile at 17.25; the crosshair drops from above (anticipation lift) and snaps onto it at 18.20 | squash, 8 px shake, ring flash | glass_tink 18.20 (snap) | — |
| 15 | 18.24–19.30 | b04 | MAZE → steel | C → inside the wedge's tile | dive 3.5→30× (expo.in) | the camera dives through the wedge's tile; the maze tints carbon → steel and dissolves | amber bit-streaks fly past | whoosh 18.24 (dive) | SP2 starts |
| 16 | 19.30–21.45 | b04 | CHIP | W → C on the chip label | pull-back 1.7→1.05 with roll 6→0°, then push to the `Z80` label ("Z-eighty" 20.55) | bus traces draw on from the pins into the register file | the HL row of the register file pulses amber on "chip" (21.23) | — | SP2 |
| 17 | 21.45–22.69 | b04 | REG | M, two separate bytes | slow push 1.12→1.2 | two 8-lamp bytes labelled `X` and `Y` slide toward each other ("X" 22.03, "Y" 22.59), with an anticipation pull-apart at 22.45 | steel bus lines drift; lamps flicker | — | SP2 |
| 18 | 22.69–23.70 | b04 | REG | M register | impact zoom 1.42→1.22 rebound | the bytes slam into one 16-lamp bar; the H \| L wall shoots up; letters become `H` (sub `X`) and `L` (sub `Y`), all inside x 60–940 | white flash, 8 px shake | latch_click 22.69 (slam) | SP2 |
| 19 | 23.70–25.62 | b04 | REG | M low angle, rot −6° | lateral track along the bar, ending on the wall | "one sixteen-bit register" (23.37): a light chase runs through all 16 lamps; tag `Z80 · 16-BIT HL` top-left (23.80–25.50) | the wall's glow builds as the track nears it | — | SP2 |
| 20 | 25.62–27.55 | b04 | REG | EC wall → M full bar | wall pulse, then pull-back 3.0→1.3, rot 8→0° | the wall flashes with a 1.04 bump; "H" (25.69) lights the H label, "L." (26.57) lights the L label; by 27.0 the whole bar and both labels sit inside the safe area | sparks drift up the wall | boom_soft 25.62 (wall flash, 4 px shake) | SP2 ends |
| 21 | 27.55–28.55 | b05 | MAZE (steel tint) | M on the wedge | push 2.2→2.4 | "Facing up" (28.11): the wedge turns up and an amber up-arrow springs out of it | squash, light pool | — | — |
| 22 | 28.55–29.57 | b05 | REG | C on H | whip from the arrow's tip into the bar (expo.out) | H's lamps flicker in anticipation; H's label is blank | wall glows at the right edge | — | — |
| 23 | 29.57–30.55 | b05 | REG | C on H | push 2.3→2.45 | "zero" (28.99) "in H" (29.39): every H lamp snaps dark at 29.57 with an outline flash; label `H = 00` pops | 4 px shake | data_blip 29.57 (H fill) | — |
| 24 | 30.55–32.37 | b05 | REG | C on H → C on L | whip-pan H → L (power3.inOut), then push on L | "minus one in L" (30.55): a scanning cursor sweeps L's lamps; L's label stays blank | the wall streaks past mid-pan | — | — |
| 25 | 32.37–33.25 | b05 | REG | C → M full bar | pull-back 2.4→1.3 | L's lamps ripple to all-lit (32.37–32.72), then label `L = FF = −1`; readout `0x00FF` pops above the bar at 32.75 | each lamp pops as it lights | data_stream 32.37 (ripple) | — |
| 26 | 33.25–34.30 | b05 | MAZE (steel tint) | M on the up-facing wedge | push 2.0→2.2, roll 0→−2° | "To look four ahead" (32.91): the four tiles above the wedge light one by one; an amber dashed ring (≥ 72 px) marks the intended target | Pinky's crosshair hovers toward the ring | — | — |
| 27 | 34.30–34.90 | b05 | REG | M from above, rot −4° | push 1.0→1.05 | "doubles" (34.39): `ADD HL, HL` types in with a cursor | the lamps lean right (anticipation) | — | SP3 starts |
| 28 | 34.90–35.47 | b05 | REG | M full bar | track left | shift 1: a coral sweep right → left; every lamp slides one place left; a carry orb arcs over the wall into H; readout morphs to `0x01FE` on the landing frame (35.20) | flash, 4 px shake, sparks at the landing | whoosh 34.90 (sweep) | SP3 |
| 29 | 35.47–36.30 | b05 | REG | M → C on the wall | push 1.6→2.4 | "register twice" (35.19): a second `ADD HL, HL` line flashes; shift 2 sweeps at full speed, then the carry hits the wall and time slows; tag `SLOW MOTION` (35.70–37.05) | the readout scrambles to hatch glyphs (no digits) | whoosh 35.47 (sweep) | SP3 |
| 30 | 36.30–37.10 | b05 | REG | EC carry against the wall, rot 2° | continuous push 3.4→3.8 | the orb crawls up the wall in slow motion, trembling harder | everything else dims to 0.35; coral bloom gathers behind the wall; cracks stay on the wall bar, behind the lamps | (silence 36.6–36.75, swell) | SP3, held breath |
| 31 | 37.10–37.95 | b06 | REG | W low angle, rot −4° | impact settle 1.25→1.15 | time snaps back: the orb bursts through the wall and slams into H's bottom lamp over 5 frames (squash, spark burst, lamp lights); lamps now show 03 \| FC; labels show hatch | white flash, coral bloom erupts (≥ 0.42), 14 px shake | reveal_hit 37.10 (breach) | SP3 peak, signature shot |
| 32 | 37.95–38.41 | b06 | REG | M → W | whip pull-back through the sparks | "Carry bits" (37.21): both carry arcs stay drawn as coral trails over the wall | sparks fall, bloom eases | — | SP3 |
| 33 | 38.41–40.43 | b06 | REG | M on the readout | centred push 1.2→1.4 with a slight roll | "zero-zero-F-F" (38.41): `0x00FF` lights dim in a trail slot at left; two `ADD HL, HL` steps draw as chevrons toward the hero slot, which still scrambles hot; from 39.5 the lamps re-light in sequence, H then L | trail chevrons pulse in turn | — | SP3 |
| 34 | 40.43–41.50 | b06 | REG | M bar and readout | push 1.3→1.45 | the hero slot resolves to `0x03FC` at 40.43, before "zero-three-F-C" (40.61); labels `H = 03` and `L = FC` pop | flash, 4 px shake | data_blip 40.43 (readout) | SP3 |
| 35 | 41.50–42.81 | b06 | REG | M low angle | roll −3→0°, drift right | `H = 03` glows; L's lamps pulse once; the readout stays the hero | sparks drift; bloom settles to a held glow | — | SP3 ends |
| 36 | 42.81–43.30 | b06 | MAZE | C on the wedge's tile | punch-in | "Adding your position" (42.81): an amber chip `YOUR TILE · 0x1118` lifts off the wedge's tile | wedge chomps; tile edges glow | — | SP4 starts |
| 37 | 43.30–44.40 | b06 | REG | M bar, sum row below | push 1.2→1.3 | the chip slides in under the bar from the right; a tag `OFFSET` marks the bar; only the chip's low byte travels under L, and the sum row assembles: `0x18 + 0xFC = 0x114` (no addend under H) | chip settles with a 2 % flex | ui_swipe 43.30 (chip slide) | SP4 |
| 38 | 44.40–45.23 | b06 | REG | C on L and the sum row | track left with the orb | "carries one more" (43.93): the `1` of `0x114` turns coral, lifts out as a carry orb twice the earlier size, and arcs right → left over the wall | L flashes hot coral; trail behind the orb | — | SP4 |
| 39 | 45.23–46.43 | b06 | REG | C on H, rot −2° | push 1.5→1.62 | "into H" (45.05): the orb lands on H at 45.23 (squash, sparks); label `H = 03` | 8 px shake; L half falls out of frame on purpose | metal_click 45.23 (landing) | SP4 |
| 40 | 46.43–47.63 | b06 | REG | C on H | slow push, slight roll | H's lamps flip from 03 to 04 (bits 0–1 clear, bit 2 lights), label rolls to `H = 03 → 04`; "four," follows at 46.69 | coral lamp glow; 4 px shake | spring_snap 46.43 (flip) | SP4 |
| 41 | 47.63–48.40 | b06 | REG | M on H | push left following the arrow | "shifts left" (47.37): a coral arrow draws leftward over H; callout `LARGER X = LEFT` (47.63–48.70) | arrow pulses leftward | ui_toggle 47.63 (arrow) | SP4 |
| 42 | 48.40–49.45 | b06 | MAZE | W → M | whip-out up, whip-in from above (expo.out) | back in the maze: the wedge faces up; the intended amber ring sits 4 tiles up; "Pinky" (48.97) comes down the column | the coral glow fades off the ground; carbon returns | whoosh_fall 48.40 (whip, flash) | SP4 |
| 43 | 49.45–50.74 | b06 | MAZE | M on the bracket | push 2.0→2.2 | "aims four up" (49.45): the bracket's up leg draws 4 tiles up and locks at 50.74 | Pinky's eyes follow the leg | latch_click 50.74 (corner flash) | SP4 |
| 44 | 50.74–51.79 | b06 | MAZE | M → C on the wall block | push 2.2→2.45, roll −3° | "four left" (50.81): the left leg draws 4 tiles left with the crosshair riding it; callout `4 UP, 4 LEFT` at the top (50.80–52.60) | the lane starts to glow at right | — | SP4 |
| 45 | 51.79–52.60 | b06 | MAZE | C on the wall block | impact, then drift | the leg snaps onto the empty wall (51.79) and the crosshair slams into the block, centred half a tile inside, coral hatch fill (51.84) | RGB-split glitch on the crosshair, 8 px shake, flash; the wedge starts gliding at 52.10 | spring_snap 51.79, glass_tink 51.84 | SP4 ends |
| 46 | 52.60–54.40 | b07 | MAZE | M low angle, rot 6° | tracking up with the wedge | "Leaving your upward lane wide open" (52.17): the wedge glides up the amber lane past the crosshair stuck in the wall; tag `WIDE OPEN` at 53.85 ("wide") | ground warms to `#1B160B`; the lane pulses | motor_whir 52.10–54.20 (glide) | — |
| 47 | 54.40–55.06 | b07 | MAZE | W top-down, warm | rise 0.85→0.78 with drift | the lane fully lit, the wedge near the top (≥ 96 px) | Pinky still stuck left, shrinking in the frame | — | — |
| 48 | 55.06–55.90 | b07 | MAZE → carbon | M → inside the wedge's tile | dive 0.9→30× (expo.in) | the camera dives through the board; the maze fades | amber bit-streaks | whoosh 55.06 (dive) | loop setup |
| 49 | 55.90–56.97 | b07 | REG | C → EC wall | push 1.6→2.6, roll 0→−3° | "all because…" (55.47, 56.07): the register shows the up vector's lamps (00 \| FF, letters only); the carry orb rises out of L's top lamp; Pinky's crosshair rises on its tether below the bar | ground warm → carbon; ends on S01's exact framing (z 2.6, rot −3°); motif from 56.07 | (motif in the BGM) | loop seam into S01 |

## Energy curve

| Window | Level | What drives it |
| --- | --- | --- |
| 0–3.1 s (S01–S03) | peak | the breach already in motion at frame 1, the landing, the yank |
| 3.1–10.3 s (S04–S09) | high → falling | the smartest ghost, "you" turning up, the miss, the `NOT SKILL` slam |
| 10.3–18.2 s (S10–S14) | breathe → rising | a calm wide grid, the lock-on, four tiles ahead, the snap |
| 18.2–27.6 s (S15–S20) | rising, carbon → steel | the dive, the chip, the slam into one register, the wall |
| 27.6–37.1 s (S21–S30) | rising → slow motion → held breath | 00, the ripple to FF, `0x00FF`, the two shifts, the crawl at the wall |
| 37.1–42.8 s (S31–S35) | peak (coral bloom) → settling | the breach, the trail, `0x03FC` on the word |
| 42.8–52.6 s (S36–S45) | rising → peak | your tile, the final carry, `03 → 04`, larger X = left, the bracket into the wall |
| 52.6–57.0 s (S46–S49) | warm calm → rising | the free glide, the rise, the dive back into frame 1 |

## Timing

- **49 shots in 56.97 s; average shot length 1.16 s** (target ≤ 2.0 s). Lengths run from 0.46 s (S32) and 0.49 s (S36) punches to 2.78 s (S10) and 2.30 s (S08) continuous moves; they are not a metronome.
- **Long shots carry a change at least every 0.6 s:** S10 (pull-out, wave, rulers, the `28 × 36 TILES` pop, the board bump), S08 (dive, follow, swerve), S16 (pull-back, traces, push, pulse), S33 (trail, chevrons, scramble, re-lighting).
- **Longest planned static:** about 0.5 s. Every shot has a camera move plus drift and graticule scan; the slow-motion crawl (S29–S30) keeps the orb moving, the push going and the bloom growing.
- **Set pieces:** 0–3.1 s, 18.2–27.6 s, 34.3–42.8 s, 43.3–52.6 s, then the loop at 55.1 s. The stake ("you", the wedge) is on screen at 4.1 s.
- **Every one of the 29 cues lands on a visual** (flash, shake, squash or cut), listed in the SFX column. motor_whir is a bed under S45–S46, met by the glide itself.

## Fixed by design (from the two frame reviews of the animatic)

- **True arithmetic at 03 → 04 (blocker, both reviews).** The bar is tagged `OFFSET` during the bridge. Your tile arrives as one chip, `0x1118`; only its low byte goes under L, and the sum row reads `0x18 + 0xFC = 0x114`, exactly the table's carry row. The X byte `0x11` is never placed under H, so the screen never shows 03 + 11 = 04. H goes `03 → 04` from that one carry (table: 03 + 1). L stays `FC`, which is true for the per-byte offset: added byte by byte, offset 04 \| FC takes 0x1118 to the table's 0x1514.
- **Every number on screen, with its table row:** `1` on the carry orb and `1 BIT` (the bug, 1 bit; carry into H, 1) · `28 × 36 TILES` · `4 TILES AHEAD` · `Z80 · 16-BIT HL` · `H = 00`, `L = FF = −1`, `0x00FF` · `0x01FE` · `0x03FC`, `H = 03`, `L = FC` · `0x1118` · `0x18 + 0xFC = 0x114` · `H = 03 → 04` · `4 UP, 4 LEFT`. Nothing else: no `1980` (the narration says it, the captions show it, and no chip card carries a year), no decimal `17` / `24`, no `(0, −1)`, no `×2` or `+4`, no timebase, no ruler or tile counts, and no in-between hex while bits move (labels go blank, or show hatch glyphs, until the landing frame).
- **Bits are lamps, not digits,** so no stray `0` / `1` strings appear, and the register reads at phone size.
- **The picture follows the line:** H fills on "in H", the ripple after "minus one in L", `ADD HL, HL` types on "doubles", the shifts land on "register" and "twice", `0x00FF` is shown on "zero-zero-F-F" and `0x03FC` resolves at 40.43, under "zero-three-F-C". The breach shows hatch, not `0x03FC`, so the value is not given away 3 s early. The 03 → 04 flip is seen happening (S40 opens on 03).
- **Holds:** the old S30, S31, S28, S33, S37 and S13 holds are gone: no shot is longer than 2.8 s, every shot moves the camera, and the shot after each tween starts a new action within 0.6 s.
- **Safe area and clipping:** labels anchor to their visible cells and fade in only once fully inside x 60–940 and y 200–1500; the X / Y subs and the trace label are dropped at any zoom over 1.4, and the trace has no text label at all. Tags sit at left 84, top 236 and end before x 940; `1 BIT · BROKE IT` holds 1.65 s. Pinky and every crosshair stay below y 220. In close-ups that crop the bar (S39–S41), the cropped half carries no label.
- **Caption band:** the register sits around y 800, its readout around y 520 and its sum row ending by y 1060. Maze actors stay above y 1080 while captions show; no tether, trace or wall bar runs through 1100–1400; the loop crosshair rises below the register, above the band.
- **Actor scale:** the wedge and ghosts are at least 140 px in mediums and 96 px in wides, with light pools, and sit on corridor centres in wides; the intended-target ring is at least 72 px and bright amber.
- **Every cue has a visible impact,** including the old weak ones: the boom_soft wall pulse (S20), the turn chirp (S07, squash plus ring flash), the grid lock (S11, chalk flash), the bracket snaps (S43, S45) and the 43.30 chip slide (S37).
- **Coral is reserved:** Blinky's lock-on is drawn in dimmed `#FF5A36` with a thin dotted vector.

## Notes for part 2 (the build)

- Retime `b01`–`b07` and `index.html` to the windows above (root duration 56.97 s, the real mix); `data/timeline.js` comes from the real voice timeline.
- In `ep/world.js`: draw register bits as lamps (hide the digit glyphs), drop the trace label, add the `OFFSET` tag, the sum row and the hatch scramble; in `ep/look.css`, keep the palette and caption colours (already as in the Look).
- Key frames for the anti-repetition check: 0.5 s (hook), 23.0 s (the slam), 37.3 s (breach), 46.8 s (03 → 04), 52.0 s (the bracket), 56.5 s (seam).
