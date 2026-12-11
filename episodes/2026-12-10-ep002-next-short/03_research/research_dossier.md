# Research dossier: The 8-bit bug that broke Pac-Man's pink ghost

**Episode:** `2026-12-10-ep002-next-short` · **Topic ID:** `172` · **Pillar:** B  
**Selected score:** 86.0 / 100 (Researcher 87.5 · Blind Judge 84.5)  
**Independent sources:**
1. Jamey Pittman, *The Pac-Man Dossier* — `https://pacman.holenet.info/`
2. Don Hodges, *Pac-Man's Ghost Behaviour Analyzed and Fixed* — `https://donhodges.com/pacman_pinky_explanation.htm`

---

## 1. The mechanism (step-by-step for animation)

1. **Four ghosts, four distinct targeting rules (no pathfinding AI):**  
   In *Pac-Man* (1980), running on a Zilog Z80 CPU, the maze is a **28 × 36** grid of **8 × 8 pixel** tiles (224 × 288 px screen). In **Chase Mode**, each ghost computes a single `(X, Y)` target tile and picks whichever legal turn at the next intersection minimizes straight-line (Euclidean) distance to that target:
   - **Blinky (Red):** targets Pac-Man's **current tile** directly.
   - **Pinky (Pink):** targets **4 tiles ahead** of Pac-Man's current direction to cut him off in an ambush.
   - **Inky (Cyan):** takes the tile **2 tiles ahead** of Pac-Man, draws a vector from Blinky to that tile, and **doubles it**.
   - **Clyde (Orange):** chases Pac-Man's tile when **more than 8 tiles** away, but retreats to his bottom-left corner scatter target when within 8 tiles.

2. **How the Z80 stores and scales Pac-Man's direction:**  
   The Z80 assembly packs Pac-Man's 2D directional step into a single **16-bit register pair `HL`**, where the upper byte `H` holds the `X` offset and the lower byte `L` holds the `Y` offset. Negative steps use 8-bit two's complement (`0xFF` = `-1`).  
   - Facing **Up**, the direction vector is **`0x00FF`** (`H = 0x00`, `L = 0xFF` = `-1`).  
   - To look **4 tiles ahead** for Pinky, the code quadruples `HL` by running the 16-bit instruction `ADD HL, HL` **twice**.

3. **The 16-bit overflow bug (`0x00FF` → `0x03FC`):**  
   Because `ADD HL, HL` treats `HL` as one 16-bit number instead of two separate 8-bit bytes, doubling `0x00FF` twice produces **`0x03FC`** (`255 × 4 = 1,020 = 0x03FC`):
   - The lower byte `L` becomes `0xFC` (`-4` tiles in Y, i.e., **4 tiles up**).
   - The carry from `L` spills into the upper byte `H`, turning `0x00` into **`0x03`** (and combined with the tile-offset math on Pac-Man's coordinate grid, shifting the target **4 tiles to the left** as well).
   - **Result:** Whenever Pac-Man faces **Up**, Pinky's ambush target snaps **4 tiles up AND 4 tiles left** instead of 4 tiles straight ahead. Inky's routine has the same bug (halved to **2 tiles up and 2 tiles left** before doubling the Blinky vector) because it uses `ADD HL, HL` once on `0x00FF`.

**What the viewer must see:**  
- A clean 28×36 tile grid with Blinky locking onto Pac-Man, Clyde peeling away inside an 8-tile radius, and Pinky's glowing crosshair snapping **4 tiles ahead** when Pac-Man moves Left, Down, or Right.  
- The instant Pac-Man turns **Up**, zoom into the 16-bit `HL` register (`[00 | FF]`), run two `ADD HL, HL` shifts, watch the carry bits spill across the byte boundary into `[03 | FC]`, and watch Pinky's crosshair violently snap **4 tiles up and 4 tiles left**—leaving the corridor directly ahead of Pac-Man wide open.

---

## 2. Numbers table

Every number the Short may show or say, in the exact form it may appear. Nothing else goes on screen. Derived values were computed in Python.

| Number | On screen or spoken as | Source or derivation |
| --- | --- | --- |
| Release year | 1980 (Pac-Man's year, not the Z80's) | claim #49 |
| Screen | 224 × 288 px | claim #33 |
| Tile size | 8 × 8 px | claim #33 |
| Maze grid | 28 × 36 tiles | claim #33 |
| Pinky's lookahead | 4 tiles ahead | claim #34 |
| Inky's lookahead | 2 tiles | claim #34 |
| Clyde's radius | 8 tiles | claim #34 |
| The bug | 1 bit | the final carry (claim #38) |
| Register | Z80, 16-bit HL (H and L, 8 bits each) | claim #36 |
| Up vector | 0x00FF (H = 00, L = FF = −1) | claim #36 |
| After one ADD HL,HL | 0x01FE | 0x00FF × 2 (claim #48) |
| After two ADD HL,HL | 0x03FC (H = 03, L = FC) | 0x01FE × 2 (claim #48) |
| Example Pac-Man tile | 0x1118 (H = 0x11 is X, L = 0x18 is Y; hex only) | example position (claim #38) |
| Carry into H | 1 (0x18 + 0xFC = 0x114) | derived |
| Target tile | 0x1514 | 0x1118 + 0x03FC |
| H offset after the carry | 03 → 04 | 03 + 1 |
| Result | 4 up, 4 left | 0x15 − 0x11 = 4 (larger X = left); 0x18 − 0x14 = 4 (claim #35) |

---

## 3. Claims table

| # | Claim | Source URL | Confidence |
| ---: | --- | --- | --- |
| 1 | The original *Pac-Man* arcade screen is 224 × 288 pixels, divided into a 28 × 36 grid of 8 × 8 pixel tiles. | https://pacman.holenet.info/ | high |
| 2 | During Chase Mode, Blinky targets Pac-Man's current tile, Pinky targets 4 tiles ahead, Inky doubles the vector from Blinky to 2 tiles ahead, and Clyde chases until within 8 tiles then retreats to his corner. | https://pacman.holenet.info/ | high |
| 3 | When Pac-Man faces Up, Pinky's actual target shifts 4 tiles up and 4 tiles to the left instead of 4 tiles straight ahead. | https://pacman.holenet.info/ and https://donhodges.com/pacman_pinky_explanation.htm | high |
| 4 | In the Z80 assembly code, the directional vector for Up is stored in the 16-bit `HL` register pair as `0x00FF` (`0xFF` = -1 in 8-bit two's complement). | https://donhodges.com/pacman_pinky_explanation.htm | high |
| 5 | Two 16-bit `ADD HL,HL` instructions quadruple the Up vector `0x00FF`, first to `0x01FE` and then to `0x03FC`, with the bits carrying from L into H. (DB #48; replaces #37, which claimed the doubling alone made the 4-tile left error.) | https://donhodges.com/pacman_pinky_explanation.htm | high |
| 6 | Adding `0x03FC` to Pac-Man's tile position carries one more into H (03 → 04); a larger X is further left, so Pinky's target lands 4 tiles up and 4 tiles left. (DB #38) | https://donhodges.com/pacman_pinky_explanation.htm | high |
| 7 | Pac-Man was released to arcades in Japan on May 22, 1980. (DB #49) Quote: "Finally, on May 22nd, 1980, it was released to arcades in Japan." | https://pacman.holenet.info/ and https://en.wikipedia.org/wiki/Pac-Man | high |

---

## 4. Myths and pitfalls to avoid

- **Myth: "All four ghosts randomly wander or all chase you identically."**  
  False—only Blinky targets Pac-Man directly; the other three use deterministic target formulas.
- **Myth: "The ghosts use A* or complex pathfinding."**  
  False—1980 Z80 hardware had no budget for A*; ghosts simply look one tile ahead at each intersection and pick the turn with the shortest Euclidean distance to their target tile (and cannot reverse direction except on mode transitions).
- **Myth: "The bug was an intentional nerf by the designers."**  
  False—Don Hodges's Z80 disassembly shows it is an unintended 16-bit `ADD HL, HL` carry overflow; Namco even kept it in later ports/remakes for behavioral fidelity.

---

## 5. Story assets

- **Protagonist:** Pinky (the pink ambusher ghost) — designed to cut Pac-Man off 4 tiles ahead before he can escape.
- **Antagonist / Obstacle:** An 8-bit signed byte (`0xFF`) trapped inside a 16-bit Z80 register (`HL`) that spills its carry bits across the byte wall.
- **Stakes in the viewer's own terms:** Every time you turned **up** in *Pac-Man* to dodge a corner ambush, a 1980 assembly math bug silently threw the pink ghost 4 tiles off course—and you probably thought you just got lucky.
- **Best anecdote:** Programmer Don Hodges disassembled the 1980 Z80 ROM in 2008 and proved that fixing the bug takes only a tiny patch—yet *Pac-Man* fans know the "broken" upward blind spot so well that modern remakes keep the bug on purpose. *(Note: keep "modern remakes keep it" framed lightly unless cited, or stick to Don Hodges's 2008 disassembly + patch.)*
- **Iconic image:** A dark vector arcade maze grid where Pinky's glowing pink crosshair locks 4 tiles ahead of Pac-Man—then, the split-second Pac-Man turns **Up**, a 16-bit `[00 | FF]` register flashes, overflows into `[03 | FC]`, and the crosshair snaps 4 tiles sideways into an empty wall.
- **Single most surprising number:** **`0x03FC`** (1,020 instead of `-4`) — one stray carry bit between two bytes inside a 16-bit register.

---

## 6. Visual notes (for drawing in code)

- **Canvas & Grid:** 9:16 vertical frame (1080×1920) featuring a crisp, original code-drawn **28×36 tile grid** (no copyrighted sprites—use abstract geometric Pac-wedge, ghost-capsule silhouettes with directional eyes, and glowing target crosshairs).
- **Register Micro-View:** A horizontal 16-bit binary/hex bar split cleanly into `H (X-byte)` and `L (Y-byte)` with a glowing divider wall. Animate `0x00FF` → `0x01FE` → `0x03FC` with carry bits visibly arcing over the divider wall into `H`.
- **Vector Overlay:** Dashed Euclidean lines from ghosts to their target tiles; an 8-tile dotted circle around Pac-Man for Clyde's retreat trigger; a stark 4-up / 4-left L-bracket callout when Pac-Man faces Up.
