# Research dossier: Why building a new road makes traffic worse (`topic_id: 210`)

**Episode:** `2026-12-11-ep003-next-short`  
**Pillar:** C — "What if" and counterintuitive physics or maths  
**Selected topic:** `210` — *Why building a new road makes traffic worse: Braess's paradox* (89.2 / 100)  
**Policy & asset check:** Abstract vector cars, road graphs, and stylised city grids drawn in code only (zero AI/stock media, no real-person likeness, no medical/legal/financial advice).

---

## 1. The mechanism (animation-ready, 3 steps)

Braess's paradox (Dietrich Braess, 1968) occurs when adding a new shortcut road to a congested network gives every individual driver a tempting greedy move—causing everyone to abandon balanced alternate routes and pile onto the same shared bottlenecks until every commuter's trip is slower than before.

1. **Balanced split (before the shortcut):** `4,000` cars leave **Start** for **End** across two symmetric routes:
   - **North route (`Start → A → End`):** a narrow, congestion-sensitive road (`Start → A`, time `= T/100` min where `T` is cars on that segment) followed by a wide, fixed-time highway (`A → End`, `45` min).
   - **South route (`Start → B → End`):** a wide highway (`Start → B`, `45` min) followed by a narrow, congestion-sensitive road (`B → End`, time `= T/100` min).
   - At equilibrium, traffic splits `2,000` North / `2,000` South. Each narrow road takes `2,000 / 100 = 20` min, so **every car arrives in `20 + 45 = 65` min**. Neither side can beat `65` min by switching.
2. **The tempting shortcut (`A → B`):** City planners drop a gleaming `0`-minute express bridge connecting `A` directly to `B`. A driver on `Start → A` checks the new route `Start → A → B → End`: at `2,000` cars per leg, it takes `20 + 0 + 20.01 = 40.01` min (saving nearly `25` min!). Even in the worst possible case—if *all* `4,000` cars jam onto a narrow road—`4,000 / 100 = 40` min is *still* strictly faster than the `45`-minute wide road!
3. **Selfish cascade & gridlock trap:** Because `T/100 ≤ 40 < 45` holds for *any* number of cars up to `4,000`, every driver's individually rational choice at **Start** is `Start → A`, and at **A** is `A → B → End`. Cars cascade off both `45`-minute highways onto the zig-zag path (`Start → A → B → End`). At the tipping point (`2,500` on the shortcut, `1,500` still on `Start → B → End`), shortcut drivers already take `25 + 40 = 65` min while holdouts take `45 + 40 = 85` min—forcing the last holdouts onto the shortcut too. In the new **Nash equilibrium**, all `4,000` cars cram through *both* narrow roads: **`40 + 0 + 40 = 80` minutes for everyone** (`+15` min per driver). Any lone driver trying to go back to an old route now pays `40 + 45 = 85` min. Closing the `A → B` bridge snaps everyone back to `65` min.

**What the viewer must see:**
- Two symmetrical paths glowing calm green (`2,000` cars each, live trip clock ticking `65 min`).
- A golden `0 min` bridge slams between `A` and `B`. One rogue car darts across in `40 min`, flashing green.
- Neighboring cars see the shorter timer and peel off the `45`-minute outer highways onto the zig-zag (`Start → A → B → End`).
- As both narrow roads (`Start → A` and `B → End`) flood to `4,000` cars, their lines swell and pulse coral-red; the global trip timer climbs past `65` to **`80 min`**, while the outer `45`-minute highways sit eerily empty.
- A quick counterfactual beat shows one car peeking at an empty `45`-minute highway—and seeing **`85 min`**—snapping back into the jam; then the bridge lifts/closes and traffic splits back to **`65 min`**.

---

## 2. Claims table

Every factual line the script may use is traced to pages directly fetched and read in HTML (no PDFs). Each key mechanism claim has at least two independent sources.

| # | Claim | Source URL(s) | Quote (the source's exact words) | Confidence |
| --- | --- | --- | --- | --- |
| 1 | Adding a road to a congested network can slow overall traffic flow; German mathematician Dietrich Braess discovered this paradox in 1968. | `https://en.wikipedia.org/wiki/Braess%27s_paradox` ; `https://plus.maths.org/content/want-less-traffic-build-fewer-roads` | Wikipedia: "Braess's paradox is the observation that adding one or more roads to a road network can slow down overall traffic flow through it. The paradox was first discovered by, and later named after, the German mathematician Dietrich Braess in 1968." \| Plus Magazine: "Indeed, in 1968, the mathematician Dietrich Braess... proved that 'an extension of a road network by an additional road can cause a redistribution of the flow in such a way that the travel time increases.'" | high |
| 2 | The paradox happens because drivers independently minimize their own travel time until they reach a Nash equilibrium where no single driver gains by switching alone, even though collective cooperation would be faster. | `https://en.wikipedia.org/wiki/Braess%27s_paradox` ; `https://www.scientificamerican.com/article/removing-roads-and-traffic-lights/` | Wikipedia: "In the case of Braess's paradox, drivers will continue to switch until they reach Nash equilibrium despite the reduction in overall performance." \| SciAm: "drivers seeking the shortest route to a given destination eventually reach what is known as the Nash equilibrium, in which no single driver can do any better by changing his or her strategy unilaterally. The problem is that the Nash equilibrium is less efficient than the equilibrium reached when drivers act unselfishly" | high |
| 3 | In the classic 4,000-driver example (`T/100` min narrow roads + `45` min fixed roads), drivers split evenly at 2,000 per route for a 65-minute trip before any shortcut is added. | `https://en.wikipedia.org/wiki/Braess%27s_paradox` ; `https://www.effortlessmath.com/blog/braess-paradox/` | Wikipedia: "As there are 4,000 drivers, the fact that A + B = 4000 can be used to derive the fact that A = B = 2000 when the system is at equilibrium. Therefore, each route takes 2000/100 + 45 = 65 minutes." \| Effortless Math: "4,000 drivers travel from Start to End every morning... Busy roads take T/100 minutes... Wide roads always take 45 minutes... The drivers split evenly, 2,000 per route. Each trip takes 2000/100 + 45 = 20 + 45 = 65 minutes." | high |
| 4 | Adding a 0-minute shortcut between A and B causes all 4,000 drivers to switch to the `Start→A→B→End` path, raising everyone's trip from 65 to 80 minutes (+15 min), while any driver reverting alone faces 85 minutes. | `https://en.wikipedia.org/wiki/Braess%27s_paradox` ; `https://www.futilitycloset.com/2016/03/08/braess-paradox/` | Wikipedia: "They are obliged to switch to the new route via A too, so it now takes 4000/100 + 4000/100 = 80 minutes. Nobody has any incentive to travel A-End or Start-B because any driver trying them will take 85 minutes. Thus, opening the cross route triggers an irreversible change for everyone, costing them 80 minutes instead of the original 65." \| Futility Closet: "every driver’s trip now takes 4000/100 + 4000/100 = 80 minutes, which is 15 minutes longer than in the original state of affairs. No individual driver has an incentive to change his behavior, since now the two original routes (northern and southern) each take 4000/100 + 45 = 85 minutes." | high |
| 5 | In 1969 in Stuttgart, Germany, road investments worsened downtown traffic until a newly built section of road was closed again. | `https://en.wikipedia.org/wiki/Braess%27s_paradox` ; `https://engines.egr.uh.edu/episode/2814` | Wikipedia: "In Stuttgart, Germany, after investments into the road network in 1969, the traffic situation did not improve until a section of newly built road was closed for traffic again." \| UH Engines 2814: "In 1969, congestion in Stuttgart, Germany improved only after a newly built section of road was shut down." | high |
| 6 | On Earth Day in April 1990, New York City temporarily closed 42nd Street in Manhattan; despite fears of "doomsday" gridlock, traffic flow in the area improved. | `https://www.networkpages.nl/traffic-congestion-iv-braess-paradox/` ; `https://plus.maths.org/content/want-less-traffic-build-fewer-roads` | Network Pages: "On Earth day of that year [1990], the traffic commissioner decided to close down 42nd Street, an always congested street. Quoting the commissioner Riccio: 'Many predicted it would be doomsday'. But, as it turned out, this prediction was completely false, the traffic situation actually improved when the street was closed down!" \| Plus Magazine: "The closing of 42nd street, a very busy crosstown road in New York City, during Earth Day in April 1990, was expected to cause a traffic nightmare. Instead, as reported in The New York Times on December 25, 1990, the flow of traffic actually improved." | high |
| 7 | Between July 2003 and September 2005, Seoul demolished its elevated six-lane Cheonggye Expressway (over 5.6 km long, ~160,000–170,000 vehicles/day) to restore the Cheonggyecheon stream; instead of predicted gridlock, city traffic flow improved as drivers adapted and shifted routes and to transit. | `https://en.wikipedia.org/wiki/Cheonggyecheon` ; `https://www.theguardian.com/world/2025/jan/17/seoul-cheonggyecheon-motorway-turned-into-a-stream` ; `https://www.scientificamerican.com/article/removing-roads-and-traffic-lights/` | Wikipedia Cheonggyecheon: "a 5.6 km-long (3.5 mi)... elevated highway... In July 2003, Mayor of Seoul Lee Myung-bak, initiated a project to remove the elevated highway and restore the stream... opened to the public in September 2005... The project sped up traffic around the city when the motorway was removed." \| Guardian 2025: "an elevated highway carrying 168,000 cars daily... 'Initially, everyone thought it would cause gridlock,' said Park Byung-chul, a local resident. 'But people adapted.'" \| SciAm: "when planners in Seoul tore down a six-lane highway a few years ago and replaced it with a five-mile-long park, many transportation professionals were surprised to learn that the city’s traffic flow had actually improved, instead of worsening." | high |
| 8 | Braess's paradox does not mean every new road slows traffic: it does not occur in uncongested networks, centrally controlled networks, or series-parallel graphs, and on linear-latency networks it can worsen equilibrium travel time by at most a factor of 4/3 (+33.3%). | `https://en.wikipedia.org/wiki/Braess%27s_paradox` ; `https://plus.maths.org/content/want-less-traffic-build-fewer-roads` | Wikipedia: "If the latency functions are linear, adding an edge can never make total travel time at equilibrium worse by a factor of more than 4/3... Mlichtaich proved that Braess's paradox occurs in a two-terminal network if and only if it is not a series-parallel graph." \| Plus Magazine: "when the incoming flow is sufficiently small, the Braess paradox will not occur... Some road networks do have controller systems directing the traffic. In such networks the Braess paradox will not occur." | high |
| 9 | Braess's paradox is distinct from induced demand: induced demand adds *new* vehicle trips when lower travel costs encourage more driving, whereas Braess's paradox slows traffic *even with a fixed number of drivers* via selfish rerouting onto shared bottlenecks. | `https://en.wikipedia.org/wiki/Induced_demand` ; `https://www.networkpages.nl/traffic-congestion-iv-braess-paradox/` | Wikipedia Induced Demand: "on average, a 10 percent increase in lane miles induces an immediate 4 percent increase in vehicle miles travelled, which climbs to 10 percent – the entire new capacity – in a few years." \| Network Pages: "Of course when you build more roads you also give people incentives to use their cars more often because there is more infrastructure available. But that is not the only concern, adding an extra road, which may seem like a shortcut, will redistribute the traffic in the road network. Braess' paradox says that this redistribution of the traffic flow may lead to a larger average travel time!" | high |
| 10 | The same mathematical trap appears in non-road systems, including the multiplayer Prisoner's Dilemma and a mechanical spring-and-rope network where cutting a taut connecting rope causes a hanging weight to rise higher. | `https://en.wikipedia.org/wiki/Braess%27s_paradox` ; `https://brilliant.org/wiki/braess-paradox/` | Wikipedia: "The network change induces a new game structure which leads to a (multiplayer) prisoner's dilemma... A model with springs and ropes can show that a hung weight can rise in height despite a taut rope in the hanging system being cut, and follows from the same mathematical structure as the original Braess's paradox." \| Brilliant: "In the Prisoner's dilemma... The Nash equilibrium state, 'both players defect', is Pareto inefficient... when the added option is so desirable that every actor (or almost every actor) wishes to choose it, leading to a situation where the desirable option becomes so diluted that it may as well have never been there in the first place." | high |

*Note on real-world case boundaries (only keeping what ≥2 independent sources confirm):*
- **Stuttgart (`1969`):** Confirmed by Wikipedia, UH Engines 2814, and Cornell INFO 2040 (`2015/09/22`). Keep it concise: road network investments / a new street in 1969 worsened traffic until a newly built section was closed again. Do **not** cite specific street names (e.g. Schlossplatz/Königstrasse) because our fetched primary HTML pages did not verify them.
- **New York 42nd Street (`1990`):** Confirmed by Wikipedia, Plus Magazine, Network Pages, and Cornell INFO 2040. Closed temporarily on Earth Day in April 1990 (reported by Gina Kolata in *The New York Times*, Dec 25, 1990); expected "doomsday" gridlock did not happen and traffic flow improved.
- **Seoul Cheonggyecheon (`2003–2005`):** Confirmed by Wikipedia (`Cheonggyecheon` & `Braess's paradox`), *The Guardian* (2006 & 2025), *Scientific American* (2009), Plus Magazine (2015), and GDCI. Six-lane elevated highway (`~5.6–5.8 km`, carrying `~160,000–170,000` cars/day) removed July 2003–September 2005 (`27` months); traffic around the city improved rather than collapsing into gridlock. **Important caveat (`Effortless Math`, `Wikipedia Cheonggyecheon`, `Guardian`):** Seoul also expanded bus/subway transit and reduced total vehicle entries into downtown by `2.3%`, so Seoul reflects *both* reduced demand / mode shift and Braess-style rerouting rather than a pure fixed-car experiment.

---

## 3. Numbers table

All derived numbers were computed in Python (`n_split=2000`, `t_before=65.0`, `t_after=80.0`, `delta_min=15.0`, `pct_increase=23.08%`, `total_wasted_hr=1,000.0`, `max_linear_pct=33.33%`). Later stages show only these numbers.

| Quantity | Value | Unit | Source claim / Python derivation |
| --- | ---: | --- | --- |
| Total commuters in classic model | `4,000` | drivers / cars | Claim 3 (Wikipedia, Effortless Math, Futility Closet) |
| Narrow road travel time formula | `T / 100` | minutes | Claim 3 (`Start → A` and `B → End`, `T` = cars on leg) |
| Wide highway travel time (constant) | `45` | minutes | Claim 3 (`Start → B` and `A → End`) |
| Drivers per route before shortcut | `2,000` | drivers / route | Derived in Python: `4,000 / 2 = 2,000` (Claim 3) |
| Narrow road time before shortcut | `20` | minutes | Derived in Python: `2,000 / 100 = 20.0` (Claim 3) |
| Trip time before shortcut | `65` | minutes | Derived in Python: `20 + 45 = 65.0` (Claim 3) |
| Shortcut (`A → B`) travel time | `0` | minutes | Claim 4 (idealized express link) |
| First switcher's shortcut trip time | `40.01` | minutes | Derived in Python: `2,000/100 + 0 + 2,001/100 = 40.01` (Wikipedia) |
| Tipping-point holdout trip time (`1,500` left) | `85` | minutes | Derived in Python: `45 + 4,000/100 = 85.0` (while `2,500` on shortcut get `25 + 40 = 65`) |
| Narrow road time at new equilibrium (`4,000` cars) | `40` | minutes | Derived in Python: `4,000 / 100 = 40.0` (Claim 4) |
| Trip time after shortcut (all `4,000` on `A → B`) | `80` | minutes | Derived in Python: `40 + 0 + 40 = 80.0` (Claim 4) |
| Delay added per driver | `+15` | minutes | Derived in Python: `80 - 65 = 15.0` (Claim 4) |
| Percentage slowdown in classic example | `+23.08%` | percent | Derived in Python: `(15 / 65) × 100 = 23.08%` |
| Total extra time wasted per commute (`4,000` drivers) | `60,000` (`1,000`) | minutes (hours) | Derived in Python: `4,000 × 15 = 60,000` min `= 1,000` hr |
| Lone-defector penalty (trying `45`-min road after shift) | `85` | minutes | Derived in Python: `40 + 45 = 85.0` (`+5` min over `80`, `+20` min over `65`) |
| Worst-case linear-network slowdown factor | `4/3` (`+33.33%`) | factor (percent) | Claim 8 (Wikipedia, Brilliant, Network Pages; `(4/3 - 1) × 100 = 33.33%`) |
| Braess paradox publication year | `1968` | year | Claim 1 (Dietrich Braess, *Unternehmensforschung*) |
| Stuttgart road opening & closure year | `1969` | year | Claim 5 (Wikipedia, UH Engines 2814, Cornell INFO 2040) |
| NYC 42nd Street Earth Day closure year | `1990` | year | Claim 6 (April 1990; NYT report Dec 25, 1990) |
| Seoul Cheonggye Expressway removal window | `2003–2005` (`27`) | years (months) | Claim 7 (July 2003 – September 2005; Guardian 2025, Wikipedia) |
| Cheonggye Expressway daily traffic before removal | `~160,000–170,000` | vehicles / day | Guardian 2006 (`160,000`), Guardian 2025 (`168,000`), GDCI (`>170,000`) |
| Seoul downtown vehicle entry drop post-demolition | `-2.3%` | percent | Wikipedia Cheonggyecheon (vs `+1.4%` bus / `+4.3%` subway initial; `+15.1%` bus / `+3.3%` subway `2003–2008`) |
| Induced demand benchmark (for contrast only) | `10% → 4% → 10%` | percent | Claim 9 (`+10%` lane-miles → `+4%` immediate VMT → `+10%` within a few years) |

---

## 4. Myths and pitfalls

1. **Myth: "Building new roads always makes traffic worse."**  
   *Truth:* False. Braess's paradox only occurs in **congested**, **non-series-parallel** networks where users choose routes selfishly. On uncongested roads, series-parallel layouts (e.g., two purely independent highways), or centrally routed networks, adding capacity speeds traffic up (UH 2814, Plus Magazine, Cornell INFO 2040 / Joel Cohen, Wikipedia). Even when Braess's paradox strikes a linear-latency network, the equilibrium slowdown cannot exceed `4/3` (`+33.33%`).
2. **Myth: "Braess's paradox is the same thing as induced demand."**  
   *Truth:* Different mechanisms. **Induced demand** is an economics effect: wider roads cut travel time at first, which lures *more people* to drive (more total cars on the network). **Braess's paradox** happens **even with the exact same 4,000 cars**—no new drivers join the road at all! Purely selfish rerouting locks the existing drivers into a worse Nash equilibrium. (Real-world cases like Seoul's Cheonggyecheon involved *both*: mode-shifting/reduced demand *and* network redistribution, so never claim Seoul had zero change in car volume.)
3. **Myth: "Drivers in the paradox are acting stupidly or irrationally."**  
   *Truth:* Every driver is making the *strictly smartest* individual choice (`40 ≤ 45`, and later `80 < 85`). That is why it's a multiplayer Prisoner's Dilemma—individual rationality produces collective gridlock unless coordinated or constrained.
4. **Pitfall: Overclaiming Stuttgart or 42nd Street details.**  
   *Guardrail:* Stick strictly to what two independent sources confirm (`1969` Stuttgart opened a new road section, congestion worsened until it closed; `April 1990` Earth Day 42nd Street closure defied "doomsday" predictions and improved flow). Do not invent exact minute savings for Stuttgart or 42nd Street—none of the verified HTML sources report exact travel-time minutes for those two cities.

---

## 5. Story assets

- **Protagonist:** The everyday rush-hour commuter (`4,000` tiny glowing car pulses just trying to shave minutes off a `65`-minute drive—or **you**, tapping the shiny new shortcut on your map).
- **Antagonist / obstacle:** Not bad drivers or broken asphalt—it's the **shiny new `0`-minute express bridge** combined with **everyone else thinking the exact same selfish thought** (a Nash equilibrium trap).
- **Stakes in the viewer's own terms:** *Your* morning commute: you took the "fastest" new ramp on your GPS, nobody crashed, no extra cars even moved to town—and yet **your daily drive just jumped from 65 minutes to 80 minutes**, wasting **15 minutes every single trip** (1,000 hours a day across the town).
- **Best anecdote:** In **April 1990**, New York City closed **42nd Street** for Earth Day; the city's traffic commissioner warned "many predicted it would be doomsday"—and instead midtown traffic flowed *better*. A decade later (**2003–2005**), Seoul tore down a six-lane elevated highway carrying ~168,000 cars a day (`Cheonggyecheon`) after planner Kee Yeon Hwang spotted Braess's paradox when closing one of three city tunnels in 1999—and traffic around the city got *faster*.
- **Everyday analogy for selfish route choice (for the script):** Think of **two supermarket checkout lanes (or two doors out of a stadium)**: each has a slow narrow doorway (`T/100`) and a long steady hallway (`45` min). People split evenly. Then someone opens a **"0-second VIP shortcut"** connecting the two *narrow doorways* together. Every single shopper thinks *"that doorway is still shorter than the long hallway!"*—so everyone abandons the hallways and jams through *both* narrow doorways back-to-back. (Plus the verified physical counterpart from Wikipedia: **two springs joined by a short taut rope**—snipping the taut middle rope actually makes the hanging weight *jump upward*!)
- **Iconic image:** A glowing 4-node diamond road map: two calm green `65 min` outer loops snap into a blazing coral-red zig-zag (`Start → A → B → End`) the moment a golden `0 min` bridge drops across the middle—pushing the live trip counter from **`65` → `80 min`** while the two `45 min` outer highways sit totally empty.
- **Single most surprising number:** **`65 → 80 min` (`+15 min` slower)** from adding a **`0`-minute** shortcut—with **zero extra cars** added to the city.

---

## 6. Visual notes (code-drawn in HyperFrames, zero footage)

- **Hero layout (9:16 vertical):**
  - **Top/middle hero canvas:** Clean, tilted or top-down diamond graph (`Start` at top, `A` on left, `B` on right, `End` at bottom).
  - **Road styling:**
    - `Start → A` and `B → End` (`T/100`): **narrow 1-lane tubes** whose stroke glow & width subtly throb and shift from **mint-green** (`2,000` cars, `20 min`) to **amber** (`2,500–3,200` cars) to **saturated coral-red** (`4,000` cars, `40 min`).
    - `Start → B` and `A → End` (`45 min`): **wide, rigid 4-lane steel/slate highways** with a crisp fixed `45m` badge.
    - `A ↔ B` shortcut (`0 min`): **golden dashed/solid express bridge** that drops in with a mechanical slam, then lifts/fades out when demolished at the end.
- **Motion & pacing cues:**
  - **Car particles:** Hundreds of tiny directional light pills moving smoothly along splines (`Start → A → End` vs `Start → B → End`).
  - **Live HUD counters:** Top-corner **`CARS: 4,000`** lock icon (stays pinned at `4,000` the whole time to visually prove this is *not* induced demand!) beside a bold **`TRIP: 65 min` → `80 min` → `65 min`** odometer.
  - **Leg timers:** Live small labels on each segment (`20m` + `45m` → `40m` + `0m` + `40m`, and `85m` flash on the empty `45m` bypass when a lone probe car tests switching back).
  - **Real-world proof beat:** Minimalist vector city-grid card morphing cleanly from **Stuttgart 1969** (road closes → grid turns green) → **NYC 42nd St 1990** (crosstown bar dims → parallel avenues flow smoothly) → **Seoul Cheonggyecheon 2003–2005** (elevated grey highway slab dissolves into a glowing blue-teal stream ribbon).
  - **Optional spring bonus beat (if writer uses physical analogy):** Two vertical coil-spring vectors with a taut middle link snapping cleanly, causing the weight block at the bottom to bounce *upward*.
