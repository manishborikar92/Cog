# The single-bit bug that broke Pac-Man's pink ghost

**Friends Test:** Every time you turned up in Pac-Man to dodge the pink ghost, a 1980 16-bit register overflow quietly threw its aim four tiles up and four tiles left.
**Logline:** Pac-Man's pink ghost is programmed to ambush you four tiles ahead, until you face up. Inside the Z80 chip's 16-bit `HL` register, doubling `-1` twice spills carry bits across the byte wall into `0x03FC`, leaving your upward escape lane wide open.
**Pillar:** B · **Duration:** 51 s, because this is one self-contained hardware mechanism with one crisp twist and payoff · **Exploration:** Phosphor oscilloscope & hardware-register split-screen schematic

## Hook selection (pause-mode script_lock)

- **Selected (scroll-panel top pick):** Angle B, Hook 2 — *"A single bit crossing this line broke Pac-Man's smartest ghost."*
- **Runner-up (kept ready for owner at script_lock):** Angle C, Hook 5 — *"Two assembly instructions—that's all it took to break Pac-Man's pink ambusher."*

## Arc

1. **Hook (B01, 0.0–2.0 s):** A single carry bit leaps across the `H | L` byte divider wall, yanking Pinky's crosshair off the maze corridor.
2. **Stakes (B02, 2.0–5.5 s):** Every time you turned up in Pac-Man, you thought you dodged Pinky—you didn't.
3. **Obstacle (B03–B04, 5.5–20.5 s):** On a 28×36 tile grid, Blinky chases your tile while Pinky ambushes four tiles ahead; to save memory in 1980, the Z80 packs X and Y into one 16-bit register (`H` and `L`).
4. **Twist (B05, 20.5–32.0 s):** Facing up sets `H` to `0` and `L` to `-1` (`0xFF`), and doubling the whole 16-bit register twice (`ADD HL, HL`) pushes carry bits across the byte wall.
5. **Payoff (B06, 32.0–44.5 s):** `0x00FF` becomes `0x03FC`, and adding Pac-Man's position carries one more bit into `H` (`03` → `04`, where larger `X` moves left), snapping Pinky's target four tiles up and four tiles left into an empty wall.
6. **Loop (B07, 44.5–51.0 s):** The upward lane glows open as Pac-wedge glides through and the final line loops directly back into B01's carry-bit crossing.

## Retention plan

Under 60 s: steady escalation with a new visual idea every ≤ 2 s, alternating between the 28×36 arcade grid and the macro `H | L` register bar, with written-in silences (`[pause 0.4]`–`[pause 0.7]`) on the double-shift overflow and `4 UP · 4 LEFT` snap.

## Loop design

B07 ends on *"Leaving your upward lane wide open—all because..."* as the camera dives back into the `H | L` byte divider wall, landing on the channel motif and feeding seamlessly into B01's *"A single bit crossing this line broke Pac-Man's smartest ghost."*

## Cast

- **On screen:** abstract geometric Pac-wedge, ghost-capsule silhouettes (Pinky hero, Blinky secondary), 28×36 tile grid, 16-bit `HL` register bar
- **Speaking:** NARRATOR (heard, never seen)

## Claims used

- `B01` → `#35`, `#48`
- `B02` → `#35`
- `B03` → `#33`, `#34`
- `B04` → `#36`, `#49`
- `B05` → `#36`, `#48`
- `B06` → `#35`, `#48`, `#38`
- `B07` → `#35`
