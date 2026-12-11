# Angles and hooks: 2026-12-10-ep002-next-short

**Topic:** The 8-bit bug that broke Pac-Man's pink ghost

## Angle A: The player's survival illusion

**Stakes:** Every time you turned up in Pac-Man and somehow slipped past the pink ghost, a 1980 math bug was quietly throwing it four tiles off your trail.

1. **Contradiction**
   - **Spoken:** "You never actually outsmarted Pac-Man's pink ghost."
   - **Frame 1:** A geometric yellow Pac-wedge races upward on a dark 28x36 arcade grid while a pink capsule ghost's glowing crosshair violently snaps four tiles sideways into an empty wall.
2. **Stake**
   - **Spoken:** "Turn up in Pac-Man, and the deadliest ambusher in the maze goes completely blind."
   - **Frame 1:** Pac-wedge turns upward at a glowing intersection as Pinky's target reticle jumps left off the corridor, lighting up a clear escape lane straight ahead.
3. **Question the picture asks**
   - **Spoken:** "Why did turning upward in Pac-Man suddenly make the pink ghost miss?"
   - **Frame 1:** Split view of the 28x36 grid: Pac-wedge moving right with Pinky's crosshair locked four tiles ahead, beside Pac-wedge facing up with the crosshair teleported four tiles left.
4. **Impossible image**
   - **Spoken:** "Pac-Man's pink ghost is programmed to cut you off—except in one direction it aims at nothing."
   - **Frame 1:** Pinky's dashed Euclidean targeting line snaps away from Pac-wedge's upward path and locks onto a blank corner tile.
5. **Number with a jolt**
   - **Spoken:** "Four tiles up, four tiles left—one hidden glitch saved your high score for decades."
   - **Frame 1:** A stark L-bracket callout (`4 UP · 4 LEFT`) flashes over the maze grid as Pac-wedge slips past Pinky unharmed.

## Angle B: The 16-bit register overflow

**Stakes:** Inside a 1980 arcade chip, a single stray carry bit broke one of gaming's most famous enemies—and left a permanent blind spot in your favor.

1. **Number with a jolt**
   - **Spoken:** "Multiplying negative one by four in nineteen-eighty gave Pac-Man one thousand and twenty."
   - **Frame 1:** A glowing 16-bit hex register bar `[00 | FF]` doubles twice into `[03 | FC]` as bright carry bits arc across the center divider wall.
2. **Impossible image**
   - **Spoken:** "A single bit crossing this line broke Pac-Man's smartest ghost."
   - **Frame 1:** Macro view of the `H | L` byte divider wall flashing as a carry bit leaps from `L` into `H`, instantly yanking a pink crosshair off the maze corridor.
3. **Contradiction**
   - **Spoken:** "Pac-Man's pink ghost doesn't have bad aim—its sixteen-bit math just overflows."
   - **Frame 1:** Two `ADD HL, HL` bit-shift pulses sweep across a 16-bit register bar while Pinky's target tile jerks diagonally into a wall below.
4. **Question the picture asks**
   - **Spoken:** "How did a two-byte register turn a straight ambush into a diagonal miss?"
   - **Frame 1:** Top half shows `[00 | FF]` shifting to `[03 | FC]`; bottom half shows Pinky's crosshair jumping four tiles up and four tiles left.
5. **Stake**
   - **Spoken:** "When you pack two numbers into one register, one overflow can wreck an entire arcade classic."
   - **Frame 1:** Pac-wedge turns upward on the grid as the 16-bit `HL` bar above it flashes red and spills bits from `L` into `H`.

## Angle C: The ambusher who can't look up

**Stakes:** Pinky was built to be the one ghost that traps you ahead of time—yet a two-instruction shortcut made it helpless whenever you head north.

1. **Contradiction**
   - **Spoken:** "Pinky was built to ambush you four tiles ahead—until you face up."
   - **Frame 1:** Four geometric ghosts on a 28x36 grid: Blinky locks onto Pac-wedge, Pinky aims four tiles ahead, then Pac-wedge turns up and Pinky's reticle snaps sideways.
2. **Stake**
   - **Spoken:** "Every Pac-Man ghost has a job, and one tiny assembly shortcut ruined Pinky's."
   - **Frame 1:** Pinky's capsule silhouette with directional eyes locked on a glowing crosshair that suddenly teleports four tiles left into solid maze wall.
3. **Impossible image**
   - **Spoken:** "Watch the pink ghost's brain break the instant Pac-Man looks up."
   - **Frame 1:** Smooth chase on the grid where Pinky's dashed target vector snaps from straight ahead to a sharp diagonal miss the frame Pac-wedge rotates upward.
4. **Question the picture asks**
   - **Spoken:** "Why do three Pac-Man ghosts work as designed, while Pinky aims at an empty wall?"
   - **Frame 1:** Four color-coded target lines on the maze—red on Pac-wedge, cyan and orange flanking, and pink pointing four tiles into nowhere.
5. **Number with a jolt**
   - **Spoken:** "Two assembly instructions—that's all it took to break Pac-Man's pink ambusher."
   - **Frame 1:** `ADD HL, HL` / `ADD HL, HL` flashes twice over Pinky's capsule as its target crosshair jumps four tiles left.
