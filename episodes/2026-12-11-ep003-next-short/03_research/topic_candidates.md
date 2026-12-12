# Topic candidates: 2026-12-11-ep003-next-short (Pillar C)

**Pillar:** C — "What if" and counterintuitive physics or maths (deficit +0.200, history n = 2: ep001 wood-fibre ice [A], ep002 Pac-Man pink ghost 8-bit bug [B]).
**Scope:** Stage 3, call 1 (steps 1–5). 8 candidates researched; 7 scored in PostgreSQL via `cog topic add` (all clarity >= 8, total >= 60); 1 dropped for weak demand. No topic selected yet.

## Ranking summary

| Rank | Topic ID | Title | Total | Clarity | Anti-repetition (`cog topic similar`) |
| ---: | :---: | --- | ---: | ---: | --- |
| 1 | `210` | Why building a new road makes traffic worse | **89.2** | 9 | `clear` (max trgm 0.113, fts 0.000) |
| 2 | `211` | How 100 prisoners beat 1-in-a-nonillion odds | **87.0** | 8 | `clear` (max trgm 0.103, fts 0.000) |
| 3 | `212` | The 1982 SAT question every adult gets wrong | **86.2** | 9 | `clear` (max trgm 0.106, fts 0.003) |
| 4 | `213` | Why a longer curve beats a straight line | **85.2** | 9 | `clear` (max trgm 0.135, fts 0.003) |
| 5 | `214` | Why spinning objects flip upside down in zero gravity | **83.9** | 8 | `clear` (max trgm 0.100, fts 0.000) |
| 6 | `215` | Adding 1 meter of rope around the entire Earth | **78.2** | 9 | `clear` (max trgm 0.153, fts 0.003) |
| 7 | `216` | Why falling beads leap upward out of a jar | **76.6** | 8 | `clear` (max trgm 0.102, fts 0.000) |
| — | — | Why your bus is always late (Inspection paradox) | *dropped* | 9 | `clear` (max trgm 0.106, fts 0.000) — weak demand (1.4k–1.8k views) |

---

## Top 5 candidates (full rubric & evidence)

### 1. Why building a new road makes traffic worse (`topic_id: 210` — 89.2 / 100)

- **One-sentence story:** Commuters desperate for a faster drive swarm onto a brand-new express shortcut bridge—only to jam every shared road and slow down everyone's trip until the city closes the road.
- **Mechanism:** When a new shortcut opens in a traffic network, drivers acting selfishly (seeking a Nash equilibrium) abandon balanced side routes and pile onto the shortcut, overloading its shared feeder roads and raising travel time for every commuter (Braess's paradox).
- **Anti-repetition:** `clear` — max trigram 0.113 vs ep002, 0.079 vs ep001; FTS 0.000. Distinct mechanism (network game theory / selfish routing) and visual (top-down road network particle flow).

| Criterion | Weight | Score | Evidence |
| --- | ---: | ---: | --- |
| `story` | 20 | 9 | Commuters racing to work want a faster drive; a shiny new shortcut bridge traps everyone in worse gridlock until the road is closed. |
| `clarity` | 20 | 9 | Adding a shortcut road can make every driver slower because everyone piles onto the same feeder streets—closing it forces traffic to spread out. |
| `curiosity` | 15 | 9 | Building a brand-new shortcut bridge can actually make every single commuter's drive slower. |
| `spectacle` | 10 | 9 | Top-down glowing road network where green car pulses jam into coral gridlock the instant a gold shortcut bridge drops in, then snap back to green when demolished. |
| `demand` | 10 | 9 | Competitor Shorts: `https://www.youtube.com/shorts/FOypnn70xLk` (1,485,353 views, 118,407/day), `https://www.youtube.com/shorts/CSgjtWGygtk` (126,553 views, 11,359/day), `https://www.youtube.com/shorts/bUk13LdMMws` (163,231 views, 4,876/day). |
| `visual` | 10 | 9 | 2D road graph with animated car particles, live trip-time counters, and equilibrium shift HUD—completely mute-readable in code. |
| `evidence` | 5 | 9 | Cornell CS *Networks, Crowds, and Markets* Ch. 8 (`https://www.cs.cornell.edu/home/kleinber/networks-book/networks-book-ch08.pdf`) and Wikipedia (`https://en.wikipedia.org/wiki/Braess%27s_paradox`), citing Seoul Cheonggyecheon and NYC 42nd St closures. |
| `originality` | 5 | 7 | Clear vs channel history; active recent Shorts exist so strong narrative pacing and crisp code graphics are key. |
| `feasibility` | 3 | 9 | Smooth particle cars splitting at junctions and dynamically slowing along congested edges in HyperFrames. |
| `policy` | 2 | 10 | No medical, legal or financial advice, no real-person likeness, no sensitive events. |

---

### 2. How 100 prisoners beat 1-in-a-nonillion odds (`topic_id: 211` — 87.0 / 100)

- **One-sentence story:** 100 prisoners must each silently find their own number hidden among 100 boxes in 50 tries or all fail together—and beat 1-in-10^30 odds by starting at their own box number and following the chain inside.
- **Mechanism:** Every random permutation of 100 numbers decomposes into disjoint closed loops; by opening the box matching their own number and following each slip inside, every prisoner succeeds whenever no loop exceeds length 50, which happens about 31% of the time (1 - ln 2).
- **Anti-repetition:** `clear` — max trigram 0.103 vs ep002, 0.089 vs ep001; FTS 0.000. Distinct mechanism (permutation cycle decomposition) and visual (10x10 locker grid morphing into loop rings).

| Criterion | Weight | Score | Evidence |
| --- | ---: | ---: | --- |
| `story` | 20 | 9 | 100 prisoners face an all-or-nothing warden game with 1-in-10^30 random odds, saved by one silent loop rule. |
| `clarity` | 20 | 8 | If every prisoner starts at their own box number and follows the number inside to the next box, they link their fates into loops that succeed 31 percent of the time. |
| `curiosity` | 15 | 9 | A simple box-number rule turns a 1-in-a-nonillion chance of everyone winning into nearly 1-in-3 without a word spoken. |
| `spectacle` | 10 | 9 | 100 glowing numbered vault lockers morphing into tidy golden rings of 50 or less, then one 51-node crimson loop dragging everyone down. |
| `demand` | 10 | 9 | Competitor Shorts: `https://www.youtube.com/shorts/jO2Pba2SNJ8` (3,297,226 views, 40,007/day), `https://www.youtube.com/shorts/JLnQRn8XinI` (897,760 views, 10,717/day), `https://www.youtube.com/shorts/CoJY-WyJ-AQ` (578,166 views, 9,827/day). |
| `visual` | 10 | 9 | 10x10 locker grid animated into directed cycle loops with golden path tracing—pure code animation. |
| `evidence` | 5 | 9 | Dartmouth Math Peter Winkler puzzles (`https://www.math.dartmouth.edu/~pw/puzzles.pdf`) and Wikipedia (`https://en.wikipedia.org/wiki/100_prisoners_problem`, citing Gál & Miltersen 2003/2007). |
| `originality` | 5 | 7 | Clear vs channel history; well-known math puzzle on Shorts. |
| `feasibility` | 3 | 9 | 100 numbered tiles smoothly rearranging into closed circular loops in HyperFrames. |
| `policy` | 2 | 9 | Abstract puzzle framing with numbered tokens only, no real-person likeness or graphic content. |

---

### 3. The 1982 SAT question every adult gets wrong (`topic_id: 212` — 86.2 / 100)

- **One-sentence story:** On May 1, 1982, 300,000 students and the SAT test-makers picked "3" for how many times a small circle rolls around a circle three times wider—until three teenagers proved the true answer "4" wasn't even on the test and forced a nationwide rescore.
- **Mechanism:** Rolling a circle of radius r around the outside of a circle of radius R rotates it R/r times relative to the line of centers plus 1 extra full rotation because the center itself orbits 360 degrees around the larger circle (coin rotation paradox: N = R/r + 1).
- **Anti-repetition:** `clear` — max trigram 0.106 vs ep001, 0.090 vs ep002; FTS 0.003. Distinct mechanism (rotational + orbital kinematics) and visual (SAT answer sheet + rolling clock-hand circles).

| Criterion | Weight | Score | Evidence |
| --- | ---: | ---: | --- |
| `story` | 20 | 9 | 300,000 high schoolers and the SAT test-makers picked 3, until 3 students proved the real answer 4 wasn't even on the sheet and forced a rescore. |
| `clarity` | 20 | 9 | Rolling a smaller coin around a bigger one adds one hidden full spin just from orbiting the center, so a coin three times smaller turns four times. |
| `curiosity` | 15 | 9 | 300,000 students and the people who wrote the 1982 SAT all missed a geometry question because the right answer wasn't even an option. |
| `spectacle` | 10 | 8 | Glowing small coin with a clock arrow rolling around a 3x ring, ticking 1-2-3-4 turns while the orbit unwraps beside a flat line. |
| `demand` | 10 | 7 | Competitor Shorts: `https://www.youtube.com/shorts/nQoRODJ-6FE` (40,053 views, 14,400/day, 2.8d old), `https://www.youtube.com/shorts/WzDPDrQ_pzE` (55,422 views, 904/day), `https://www.youtube.com/shorts/-8WrZ2DNj4I` (38,963 views). |
| `visual` | 10 | 9 | 2D vector circles, rotating radial arrow, SAT bubble sheet graphic, and unwrapped path comparison—mute-readable in code. |
| `evidence` | 5 | 8 | Wolfram MathWorld (`https://mathworld.wolfram.com/CoinParadox.html`) and Wikipedia (`https://en.wikipedia.org/wiki/Coin_rotation_paradox`). |
| `originality` | 5 | 8 | Clear vs channel history; 1982 SAT whistleblower story adds sharp human stakes over generic coin puzzles. |
| `feasibility` | 3 | 9 | Synchronized epicycloid rolling contact and unwrapped tangent comparison in HyperFrames. |
| `policy` | 2 | 10 | No medical, legal or financial advice, no real-person likeness, no sensitive events. |

---

### 4. Why a longer curve beats a straight line (`topic_id: 213` — 85.2 / 100)

- **One-sentence story:** In 1696, Johann Bernoulli challenged Europe's greatest mathematicians to find the fastest downhill slide for a marble—and the winner wasn't the straight line, but a deeper swooping curve that also solves Christiaan Huygens's hunt for a storm-proof sea clock.
- **Mechanism:** An inverted cycloid trades a slightly longer track for a steep early plunge that converts gravitational potential energy into high speed sooner (brachistochrone), while its geometry ensures marbles released from any height arrive at the bottom simultaneously (tautochrone).
- **Anti-repetition:** `clear` — max trigram 0.135 vs ep001, 0.070 vs ep002; FTS 0.003. Distinct mechanism (variational calculus / cycloid energy trade-off) and visual (3-track marble race + simultaneous drop).

| Criterion | Weight | Score | Evidence |
| --- | ---: | ---: | --- |
| `story` | 20 | 8 | Rival 17th-century mathematicians raced marbles to find the fastest path while trying to make pendulum clocks keep time at sea. |
| `clarity` | 20 | 9 | A curved slide beats a straight line because plunging steeply at the start gives the ball an early speed boost that outweighs the longer track. |
| `curiosity` | 15 | 8 | Drop two marbles from the exact same height—why does the longer swooping track beat the straight line every single time? |
| `spectacle` | 10 | 9 | Three glowing ramps racing side-by-side with speedometers, then three balls dropped from different heights colliding at the finish at the exact same frame. |
| `demand` | 10 | 8 | Competitor Shorts: `https://www.youtube.com/shorts/-Ng1A7R4txM` (705,201 views, 91,137/day), `https://www.youtube.com/shorts/eVjH1ZAx3Ho` (269,674 views, 23,092/day), `https://www.youtube.com/shorts/R0Ay9wV7tjQ` (148,662 views, 20,441/day). |
| `visual` | 10 | 9 | 2D ramp race with velocity vectors, rolling-wheel cycloid trace, and synchronized finish flash—pure code physics. |
| `evidence` | 5 | 9 | MacTutor St Andrews History of Mathematics (`https://mathshistory.st-andrews.ac.uk/HistTopics/Brachistochrone/`) and Wikipedia Brachistochrone curve. |
| `originality` | 5 | 8 | Clear vs channel history. |
| `feasibility` | 3 | 9 | Exact parametric cycloid kinematics and energy-conserving integration in JS. |
| `policy` | 2 | 10 | No medical, legal or financial advice, no real-person likeness, no sensitive events. |

---

### 5. Why spinning objects flip upside down in zero gravity (`topic_id: 214` — 83.9 / 100)

- **One-sentence story:** While rescuing a dead Soviet space station in 1985, a cosmonaut unscrewed a wingnut in zero gravity and watched it spin smoothly, snap 180 degrees upside down with nothing touching it, and flip back over and over.
- **Mechanism:** Under Euler's rigid-body equations, rotation around an object's minimum and maximum principal axes of inertia is stable, whereas rotation around the intermediate axis is unstable—amplifying tiny perturbations into periodic 180-degree flips (Tennis racket theorem / Dzhanibekov effect).
- **Anti-repetition:** `clear` — max trigram 0.100 vs ep001, 0.094 vs ep002; FTS 0.000. Distinct mechanism (3D principal-axis rotational instability) and visual (3D T-handle wingnut & phone flip).

| Criterion | Weight | Score | Evidence |
| --- | ---: | ---: | --- |
| `story` | 20 | 8 | A cosmonaut unscrews a wingnut aboard a dead space station in 1985 and watches it spontaneously flip 180 degrees over and over with nothing touching it. |
| `clarity` | 20 | 8 | Any object with three different lengths has an unstable middle spin axis where any tiny wobble snowballs until it violently flips upside down. |
| `curiosity` | 15 | 9 | In zero gravity with nothing touching it, a spinning wingnut suddenly snaps 180 degrees upside down every few seconds—and your phone does it too. |
| `spectacle` | 10 | 9 | 3D T-handle wingnut spinning in dark space with glowing angular-momentum arrows snapping 180 degrees in slow motion. |
| `demand` | 10 | 10 | Competitor Shorts: `https://www.youtube.com/shorts/_rrR4XBtzQc` (7,068,225 views, 82,316/day), `https://www.youtube.com/shorts/sb5Y3dUzbmA` (4,400,804 views, 113,068/day), `https://www.youtube.com/shorts/fqhL9cxuv5I` (3,174,880 views, 45,876/day). |
| `visual` | 10 | 8 | 3D code-simulated Euler rigid-body rotation of a T-handle and smartphone—requires true 3D math in HyperFrames. |
| `evidence` | 5 | 8 | Wikipedia (`https://en.wikipedia.org/wiki/Tennis_racket_theorem`) and COMSOL / Poinsot rigid-body mechanics. |
| `originality` | 5 | 7 | Clear vs channel history; viral raw-footage Shorts exist, leaving room for a clean explanatory visual. |
| `feasibility` | 3 | 7 | RK4 Euler-equation rigid-body solver driving a 3D mesh with stable vector overlays. |
| `policy` | 2 | 9 | Animate only the wingnut and spacecraft bolt, no real-person likeness. |

---

## Other candidates evaluated

6. **Adding 1 meter of rope around the entire Earth (`topic_id: 215` — 78.2 / 100):** `clear` (max trgm 0.153). Very high clarity (9) and clean code zoom from Earth orbit to a 16 cm cat-sized gap (`Delta r = 1 / 2pi`), but lower story stakes (6) and moderate demand (`https://www.youtube.com/shorts/PZu9tTj0WZA` 37,550 views; `https://www.youtube.com/shorts/x5pBTGX1ntk` 20,841 views).
7. **Why falling beads leap upward out of a jar (`topic_id: 216` — 76.6 / 100):** `clear` (max trgm 0.102). Strong 2014 Cambridge paper (`https://arxiv.org/abs/1310.4056`) and solid views (`https://www.youtube.com/shorts/320_JbGBuKE` 138,746 views), but rigid-link jar pile physics is harder to make feel tactile in pure code than in real footage (visual 7, feasibility 7).
8. **Why your bus is always late — Inspection paradox (*dropped*):** `clear` (max trgm 0.106). Relatable length-biased sampling concept, but weak recent Shorts demand (`https://www.youtube.com/shorts/umltQ_QKLOI` 1,764 views, 94/day; `https://www.youtube.com/shorts/_aHDUir1FO8` 1,389 views, 180/day).

## Top 3 pitches for `topic_pick`

1. **Why building a new road makes traffic worse (`210`, 89.2):** Commuters jump onto a brand-new shortcut bridge—and accidentally lock every driver into slower gridlock until the road is torn down.
2. **How 100 prisoners beat 1-in-a-nonillion odds (`211`, 87.0):** Facing an all-or-nothing box game with zero chance by random luck, 100 prisoners silently follow numbered loops to raise group survival past 31%.
3. **The 1982 SAT question every adult gets wrong (`212`, 86.2):** Three teenagers proved the SAT test-makers wrong on a rolling-circle geometry question—forcing a 300,000-exam rescore because the true answer wasn't even an option.

---

## Selected topic

- **Pick:** `210` — *Why building a new road makes traffic worse* (Braess's paradox, **89.2 / 100**)
- **Reason:** Highest overall rubric score (`89.2 / 100`) and clarity (`9 / 10`), strong Shorts demand (`1.48M+` views on top comparable Short), clear 3-step game-theory mechanism (`4,000` cars jumping from `65 min` to `80 min` on a `0-min` shortcut), rich real-world proof (`Stuttgart 1969`, `NYC 42nd Street 1990`, `Seoul Cheonggyecheon 2003–2005`), and an unmistakable mute-readable 2D network visual in HyperFrames with zero footage needed.
