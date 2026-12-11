# Direction: 2026-12-10-ep002-next-short

## Audience and promise

- **Audience:** Players and curious minds who love retro games, clever bugs, and how low-level hardware shapes what we see on screen.
- **Promise:** In 50 seconds you will see the exact stray carry bit inside a 1980 Z80 register that threw Pac-Man's pink ambusher four tiles off course.

## Mood and energy curve

- **B01–B02 (0–10.7 s):** Sharp jolt and curiosity—kinetic, electric, immediate motion on the `H | L` divider wall.
- **B03–B04 (10.7–27.6 s):** Crisp analytical clarity—clean 28×36 maze geometry shifting into the glowing 16-bit `HL` hardware bus.
- **B05 (27.6–37.1 s):** Rising mechanical tension—two `ADD HL, HL` bit-shift sweeps compressing into a 0.5 s breath before impact.
- **B06–B07 (37.1–57.0 s):** Snap-release payoff—the `4 UP, 4 LEFT` L-bracket locks onto an empty wall, opening the bright escape lane and looping back into the byte wall.

## Set pieces (every 12–15 s)

1. **0.0–3.1 s:** Carry bit leaps across the `H | L` divider wall, yanking Pinky's crosshair sideways off the corridor.
2. **18.2–27.6 s:** Whip-dive from the `28 × 36` chase grid into the luminous 16-bit `HL` hardware bus.
3. **34.3–42.8 s:** Double `ADD HL, HL` bit-shift cascade (`0x00FF` → `0x01FE` → `0x03FC`) breaching the byte wall.
4. **43.3–57.0 s:** the final carry (`03 → 04`), then the `4 UP, 4 LEFT` L-bracket snap onto an empty wall (to 52.6 s), lighting the upward escape lane and diving back into frame 1 (55.1–57.0 s).

## Sound language

- **Score:** 132 BPM, C minor, tight square/triangle synth bass + FM clock ticks + warm analog pad for the hardware reveal; drops to near-silence at the `0.7 s` pre-overflow pause; channel motif in C minor on the final 0.5 s.
- **SFX:** Logic-gate clicks, arcade turn chirp, rising bit-shift whooshes, byte-wall zap/crack on overflow, crosshair snap ping.

## Look

*Set by the animator in stage 6, on the real voice (56.97 s) and the final mix. It replaces the earlier "Visual language", "Kit options used" and "References" notes. Set-piece times are in "Set pieces" above.*

- **World: the phosphor bench.** A logic analyser lit only by its own traces: a flat 2D vector schematic, every object emissive, no illustrated surfaces or diorama depth. Depth comes from bloom, a dim graticule plane behind and a soft light pool under each actor. This is deliberately far from ep001 (illustrated arctic diorama, ice cyan): no cyan anywhere (Inky is cut), no textures, no parallax planes.
- **Palette and what each colour carries:**
  - grounds follow the colour script: maze carbon `#0B0D14` with grid `#1C2438` and walls `#334466` (0–18.2 s) → register steel `#0F1A2E` with bus lines `#1D3557` (18.2–37.1 s) → breach `#1E0E14` under an `#FF3B30` radial bloom (37.1–42.8 s, easing to a held glow under the bridge) → back to carbon for the bracket (48.4–52.6 s) → warm `#1B160B` with an `#FFD13B` lane glow (52.6–55.9 s) → carbon again for the loop frame.
  - amber `#FFD13B` is **you**: the wedge, your lane, your tile chip and Pinky's intended target ring.
  - magenta `#FF4FA3` is **Pinky**: her capsule, crosshair and tether.
  - coral `#FF3B30` with a `#FFF7E8` hot core is **the bug only**: carry orbs, the H | L wall when it is breached, the H flip, the `LARGER X = LEFT` arrow and the `4 UP, 4 LEFT` bracket.
  - Blinky is `#FF5A36` at 70 % with a thin dotted vector, so he never reads as the coral accent. Labels are chalk `#F8FAFC`; unlit register lamps `#22304A`, lit lamps phosphor white `#E8F1FF`.
- **The register is a row of 16 lamps, not digits.** Lit = 1, dark = 0, a gap and a tall wall between H and L. Hex appears only in labels and the readout, and only as values from the numbers table. While bits move, labels go blank (never an in-between value), then resolve on the landing frame.
- **Lighting:** every hero is emissive at high value on a dark ground; the grid and bus stay dim so heroes win the squint test. No murky frames: the breach is the brightest moment, the warm lane the second.
- **Type:** JetBrains Mono 700 for readouts (hex 80–96 px), byte labels (≥ 52 px) and tags (40 px); Space Grotesk 700 for the two callouts (`LARGER X = LEFT`, `4 UP, 4 LEFT`, 76 px). Nothing under 40 px. Tags sit top-left (left 84, top 236) and end before x 940.
- **Captions:** `--cap-text: #F8FAFC`, `--cap-hi-a: #FFD13B`, `--cap-hi-b: #FF4FA3`, plate `glass`. The 1100–1400 band stays clear of key action: the register sits around y 800 with its readout above (y ≈ 520) and its sum row below (ending by y 1060); actors in maze shots stay above y 1080; no tether or trace crosses the band.
- **Camera and motion grammar: the probe camera.** Locked instrument framings joined by snaps (expo.out whip-ins, expo.in dives), under a constant slow drift and graticule scan so nothing stops. Every sequence climbs the scale ladder (wide grid → medium → lamp-level close). **Screen direction is the story:** you travel right, then up; the bug always travels right → left (the shifts, every carry, the arrow, the bracket's left leg); Pinky comes from above. Impacts are sized: wedge squash 1.3 / 0.75, register flex 2–4 %, shakes 4 / 8 / 14 px (tick / hit / breach). Actors stay big: the wedge and ghosts are ≥ 140 px in mediums and ≥ 96 px in wides.
- **Signature shot:** the breach (37.1 s). After a slow-motion crawl against the wall (labelled `SLOW MOTION`, so the dramatisation is shown as one), time snaps back and the coral carry slams through the wall into H, with the bloom, a white flash and the heaviest shake.
- **Finish:** 2 px CRT scanlines, a slow beam sweep, grain 0.04, vignette 0.25, a faint warm-phosphor tint; bloom only on emissive strokes. **Kit options:** the reveal hit (already in the mix at 37.10 s) and `finish.css`. No gear-iris, no Three.js.
