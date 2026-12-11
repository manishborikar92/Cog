# Script: The single-bit bug that broke Pac-Man's pink ghost
duration_target_s: 51 · words: 106 · model: eleven_v3

## B01 · hook · 2.0 s
NARRATOR: A single bit crossing this line broke Pac-Man's smartest ghost.
ON-SCREEN: 1 BIT · BROKE IT
VISUAL: Macro view of a glowing H | L byte divider wall flashing red as a carry bit leaps from L into H, yanking a magenta crosshair off a dark 28x36 maze corridor
SFX: sharp byte-wall zap and crosshair snap ping

## B02 · stakes · 3.5 s
NARRATOR: Every time you turned up, you thought you dodged Pinky. [pause 0.3] You didn't.
ON-SCREEN: NOT SKILL
VISUAL: Geometric yellow Pac-wedge turns upward at a glowing intersection as Pinky's capsule silhouette misses wide left, lighting an amber escape lane straight ahead
SFX: arcade turn chirp, soft miss whoosh

## B03 · obstacle · 7.0 s
NARRATOR: On a twenty-eight by thirty-six grid, Blinky chases you, [pause 0.4] while Pinky ambushes four tiles ahead. [pause 0.4]
ON-SCREEN: 28 x 36 · 4 TILES AHEAD
VISUAL: Pull-out to the crisp 28x36 tile grid: Blinky's red vector locks onto Pac-wedge's tile while Pinky's magenta crosshair snaps four tiles ahead of Pac-wedge moving right
SFX: crisp grid lock-on ticks

## B04 · obstacle · 8.0 s
NARRATOR: In nineteen-eighty, Pac-Man's Z-eighty chip packed X and Y [pause 0.3] into one sixteen-bit register: H and L. [pause 0.5]
ON-SCREEN: Z80 · 16-BIT HL
VISUAL: Whip-dive into a luminous horizontal 16-bit register bar split cleanly into H (X-byte) and L (Y-byte) with a bright central divider wall
SFX: mechanical register latch click, low synth pulse

## B05 · twist · 11.5 s
NARRATOR: Facing up puts zero in H and minus one in L. [pause 0.4] To look four ahead, it doubles the register twice. [pause 0.7]
ON-SCREEN: 0x00FF -> 0x03FC
VISUAL: Register bar lights up with 00 in H and FF (-1) in L; two ADD HL, HL shift pulses sweep left across all 16 bits, forcing carry bits to arc over the H | L divider wall
SFX: two rising bit-shift whooshes, building clock tension, silence before impact

## B06 · payoff · 12.5 s
NARRATOR: Carry bits turn zero-zero-F-F into zero-three-F-C. [pause 0.4] Adding your position carries one more into H—making four, which shifts left—[pause 0.4] so Pinky aims four up, four left. [pause 0.4]
ON-SCREEN: 03 -> 04 (LEFT) · 4 UP, 4 LEFT
VISUAL: Register flashes [03 | FC]; adding Pac-wedge's tile position arcs one final carry bit into H, flipping 03 -> 04 (larger X = left), then pulls back to the maze where a stark L-bracket shows Pinky's crosshair jumping 4 tiles up and 4 tiles left into an empty wall
SFX: reveal hit impact on overflow, crisp L-bracket snap

## B07 · loop · 6.5 s
NARRATOR: Leaving your upward lane wide open—[pause 0.5] all because... [pause 0.4]
ON-SCREEN: WIDE OPEN
VISUAL: Pac-wedge glides freely up the glowing amber escape lane past Pinky's misdirected crosshair as the camera dives back into the H | L divider wall for frame 1
SFX: smooth glide hum, channel motif in C minor on the final 0.5 s
