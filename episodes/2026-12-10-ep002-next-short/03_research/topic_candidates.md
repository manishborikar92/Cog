# Topic candidates: 2026-12-10-ep002-next-short (Pillar B)

**Pillar:** B — Secret tricks in apps, games and algorithms  
**Status:** Step 8 complete — **ID 172 (*The 8-bit bug that broke Pac-Man's pink ghost*)** selected at **86.0 / 100**.  
**Last Short (avoid repeats):** `2026-12-09-ep001-next-short` — *Super ice: why wood fibres make ice nearly as strong as concrete* (Pillar A).

---

## Candidate pool (10 gathered)

1. **The 100ms time-rewind behind getting shot behind walls** *(Top 5, ID 173)* — Lag compensation & hitbox rewinding in multiplayer shooters.
2. **The 8-bit bug that broke Pac-Man's pink ghost** *(Top 5, ID 172)* — Z80 overflow bug shifting Pinky's target 4 tiles left when Pac-Man faces up.
3. **How Shazam hears one song inside a noisy bar** *(Top 5, ID 175)* — Audio spectrogram constellation mapping and combinatorial hashing.
4. **Why progress bars lie to make waits feel 11% shorter** *(Top 5, ID 174)* — Decelerating backward ribbing creating induced motion (CMU CHI 2010).
5. **The `0x5f3759df` bit-hack that saved Quake III** *(Top 5, ID 176)* — Fast inverse square root treating IEEE-754 float bits as integers.
6. **How Google Maps routes a continent in milliseconds** — Contraction Hierarchies pre-computing highway shortcuts.
7. **Why elevator algorithms starve you (SCAN vs Greedy)** — Disk/elevator scheduling trading local greed for zero starvation.
8. **How JPEG throws away 90% of your photo without you noticing** — 4:2:0 chroma subsampling and 8×8 DCT quantization.
9. **The rubber-banding trick in Mario Kart** — Distance-based item tables and dynamic AI speed scaling.
10. **How Crash Bandicoot tricked a 2 MB PS1 into streaming a 3D jungle** — 64 KB CD-ROM paging and custom memory spooling.

---

## Anti-repetition (`cog topic similar`)

| ID | Candidate | Verdict | Max `trgm` | Max `fts` | Notes |
| ---: | --- | --- | ---: | ---: | --- |
| 173 | The 100ms time-rewind behind getting shot behind walls | `clear` | 0.152 | 0.000 | Distinct from ep001 (pykrete). |
| 172 | The 8-bit bug that broke Pac-Man's pink ghost | `clear` | 0.108 | 0.000 | Distinct from ep001 (pykrete). |
| 175 | How Shazam hears one song inside a noisy bar | `clear` | 0.150 | 0.003 | Distinct from ep001 (pykrete). |
| 174 | Why progress bars lie to make waits feel 11% shorter | `clear` | 0.150 | 0.000 | Distinct from ep001 (pykrete). |
| 176 | The `0x5f3759df` bit-hack that saved Quake III | `clear` | 0.151 | 0.003 | Distinct from ep001 (pykrete). |

---

## Top 5 scored candidates (averaged with blind judge)

| ID | Title | Researcher | Judge | Average | Disagreements (≥ 3) |
| ---: | --- | ---: | ---: | ---: | --- |
| **172** | **The 8-bit bug that broke Pac-Man's pink ghost** *(PICK)* | 87.5 | 84.5 | **86.0** | None |
| **173** | The 100ms time-rewind behind getting shot behind walls | 88.0 | 83.0 | **85.5** | None |
| **176** | The `0x5f3759df` bit-hack that saved Quake III | 81.0 | 75.0 | **78.0** | None |
| **175** | How Shazam hears one song inside a noisy bar | 83.5 | 68.5 | **76.0** | `story` (8 vs 5), `demand` (7 vs 4), `evidence` (9 vs 6) |
| **174** | Why progress bars lie to make waits feel 11% shorter | 82.5 | 68.5 | **75.5** | `story` (8 vs 5), `demand` (8 vs 5) |

### Pick: ID 172 — The 8-bit bug that broke Pac-Man's pink ghost (86.0)
- **Reason:** Highest averaged total (**86.0** vs 85.5 runner-up) and ranked #1 by the blind judge (`verdict: "make it"`). It combines massive verified Shorts demand (24.5M and 55.4k views), a character-driven software bug story, a mute-readable 28×36 tile grid + Z80 `HL` register overflow visual, and two independent primary technical sources.

### Disagreements ≥ 3
- **ID 175 (Shazam):**
  - `story`: Researcher **8** vs Judge **5** — Judge noted the noisy-bar framing lacks a strong protagonist or personal stakes compared to the game-mechanics candidates.
  - `demand`: Researcher **7** vs Judge **4** — Judge penalized low recent Shorts view counts (~1.3k views) despite the 2.7M-view long-form Real Engineering video.
  - `evidence`: Researcher **9** vs Judge **6** — Judge noted both cited links pointed to the same Avery Wang ISMIR 2003 paper rather than two independent sources.
- **ID 174 (Progress bars):**
  - `story`: Researcher **8** vs Judge **5** — Judge felt the UX perception mechanism lacked a compelling protagonist or dramatic conflict.
  - `demand`: Researcher **8** vs Judge **5** — Judge noted the 48k-view German Short covered general progress-bar lies rather than the specific CHI 2010 backward-ribbing finding.

### 1. ID 173 — The 100ms time-rewind behind getting shot behind walls (88.0)
- **One-line story:** You sprint safely behind a concrete wall, yet die anyway—because the game server secretly rewinds your hitbox 100 ms into the past to favor the shooter's screen.
- **Scores:** `story` 9 · `curiosity` 9 · `spectacle` 9 · `demand` 8 · `visual` 9 · `evidence` 9 · `originality` 8 · `feasibility` 8 · `policy` 10
- **Evidence:**
  - Technical sources: [Valve Developer Wiki — Lag Compensation](https://developer.valvesoftware.com/wiki/Lag_Compensation), [Gabriel Gambetta — Lag Compensation](https://www.gabrielgambetta.com/lag-compensation.html)
  - Demand: `https://www.youtube.com/shorts/81sJwxhlHkM` (16,950 views), `https://www.youtube.com/shorts/_64jUiLwZA0` (6,465 views)

### 2. ID 172 — The 8-bit bug that broke Pac-Man's pink ghost (87.5)
- **One-line story:** Toru Iwatani needed four arcade ghosts to feel smart on a 1980 Z80 chip; an 8-bit register overflow accidentally warped Pinky's ambush 4 tiles left whenever Pac-Man turns up.
- **Scores:** `story` 8 · `curiosity` 9 · `spectacle` 9 · `demand` 10 · `visual` 9 · `evidence` 9 · `originality` 7 · `feasibility` 9 · `policy` 10
- **Evidence:**
  - Technical sources: [The Pac-Man Dossier](https://pacman.holenet.info/), [Don Hodges — Pac-Man Ghost Behaviour](https://donhodges.com/pacman_pinky_explanation.htm)
  - Demand: `https://www.youtube.com/shorts/TD3_Na5fmIw` (24,517,974 views; 513,148/day), `https://www.youtube.com/shorts/lW0rRGAeQLs` (55,357 views; 1,237/day)

### 3. ID 175 — How Shazam hears one song inside a noisy bar (83.5)
- **One-line story:** A phone microphone in a loud bar captures mostly chaos, yet Shazam's constellation algorithm strips away 99% of the audio to lock onto a song in seconds.
- **Scores:** `story` 8 · `curiosity` 8 · `spectacle` 9 · `demand` 7 · `visual` 9 · `evidence` 9 · `originality` 8 · `feasibility` 8 · `policy` 10
- **Evidence:**
  - Technical sources: [Avery Wang ISMIR 2003 Paper](https://www.ee.columbia.edu/~dpwe/papers/Wang03-shazam.pdf), [ISMIR 2003 Proceedings](https://ismir2003.ismir.net/papers/Wang.pdf)
  - Demand: `https://www.youtube.com/shorts/hFSm76TyUEY` (1,263 views; 495/day), `https://www.youtube.com/shorts/8UCU7UHZGiU` (1,321 views; 194/day)

### 4. ID 174 — Why progress bars lie to make waits feel 11% shorter (82.5)
- **One-line story:** Users rage-quit when real progress bars stall, so designers decoupled the bar from reality—using backward ripples and fake smoothness to warp perceived time.
- **Scores:** `story` 8 · `curiosity` 8 · `spectacle` 8 · `demand` 8 · `visual` 9 · `evidence` 9 · `originality` 7 · `feasibility` 9 · `policy` 10
- **Evidence:**
  - Technical sources: [Chris Harrison et al. — Faster Progress Bars (CHI 2010)](https://www.chrisharrison.net/index.php/Research/ProgressBars2), [ACM DOI 10.1145/1753326.1753556](https://dl.acm.org/doi/10.1145/1753326.1753556)
  - Demand: `https://www.youtube.com/shorts/1wblO_-XE6o` (48,048 views; 3,785/day), `https://www.youtube.com/shorts/ls6CW362Q-Y` (3,349 views)

### 5. ID 176 — The `0x5f3759df` bit-hack that saved Quake III (81.0)
- **One-line story:** 1999 CPUs choked on square-root divisions needed for 3D lighting—until a mysterious hex constant hijacked IEEE-754 float bits as integers to fake the math.
- **Scores:** `story` 8 · `curiosity` 8 · `spectacle` 8 · `demand` 7 · `visual` 8 · `evidence` 9 · `originality` 8 · `feasibility` 8 · `policy` 10
- **Evidence:**
  - Technical sources: [Quake III Arena `q_math.c`](https://github.com/id-Software/Quake-III-Arena/blob/master/code/game/q_math.c), [Fast inverse square root — Wikipedia](https://en.wikipedia.org/wiki/Fast_inverse_square_root)
  - Demand: `https://www.youtube.com/shorts/VZB_-ItN_rQ` (5,120 views; 284/day), `https://www.youtube.com/shorts/NOE8MvFYDTw` (4,529 views; 227/day)
