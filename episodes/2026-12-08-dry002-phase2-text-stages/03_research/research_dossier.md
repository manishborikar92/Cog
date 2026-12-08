# Research dossier: Why gas pump nozzles shut off by themselves

## Mechanism (precise enough to animate)
1. **Suction.** Fuel rushes through a venturi, a narrowed throat inside the nozzle body. Faster flow means
   lower pressure, so the venturi port pulls a gentle vacuum. (claim 1)
2. **The air bleed.** A thin sensing tube runs from a pinhole near the spout tip back up into the handle,
   to a small chamber over a diaphragm that is joined to that venturi port. While the tip is in air, the
   suction just sips air through the pinhole and the diaphragm stays put. (claims 2, 3)
3. **The trip.** Rising fuel covers the pinhole. Air can't get in, the vacuum over the diaphragm deepens
   sharply, the diaphragm is pulled up, it withdraws a latch pin, and a spring snaps the main poppet valve
   shut: the "click". (claims 9, 10)
4. No battery, wire or chip is involved. (claim 6, medium: single source)

## Numbers
None used. No reliable source gave flow rates, pinhole size or vacuum values; the script stays
qualitative rather than inventing figures.

## Claims table (also in the database: `cog claim list`)
| # | claim | sources | confidence |
| --- | --- | --- | --- |
| 1 | Fuel through a venturi in the nozzle creates suction | ScienceABC; ABC News (2000) | high |
| 2 | A sensing hole near the spout tip connects by a thin tube into the handle | ScienceABC; ABC News | high |
| 3 | While not full, suction pulls air in through the hole | ScienceABC; ABC News | high |
| 9 | Fuel covering the hole stops the air bleed, so vacuum on a diaphragm deepens | ScienceABC; US 5,289,856 | high |
| 10 | The diaphragm releases a latch and a spring closes the valve | ScienceABC; US 5,289,856 | high |
| 6 | Purely mechanical, no electronics | ScienceABC | medium |
| 8 | Splashback over the hole can cause an early click-off | ScienceABC | medium |

Sources:
- ScienceABC, "How Does The Gas Pump Automatically Shut Off When The Tank Is Full?" (2015, updated 2026):
  https://www.scienceabc.com/pure-sciences/how-does-the-gas-pump-automatically-shut-off-when-the-tank-is-full.html
- ABC News, Todd Campbell, "Answer Geek: How Gas Pumps Sense Full Tank" (2000-09-07):
  https://abcnews.com/Technology/story?id=119483 (covers steps 1–2 only)
- US Patent 5,289,856, "Multi-purpose nozzle with liquid pickup", Strock and Hartman, Amoco, filed 1991,
  granted 1994-03-01: https://patents.google.com/patent/US5289856A/en

Corrections log: claim 7 was first recorded with the patent as a second source; the patent does not discuss
splashback, so it was dropped and re-added single-sourced (claim 8). Claims 4 and 5 were re-sourced to the
verified patent page (now 9 and 10). The Hagerty article returned 403 and is not cited.

## Myths and pitfalls
- It is not an electronic or float sensor in the car's tank: the nozzle senses its own tip.
- It is not the pump "counting" litres.
- Don't claim specific vacuum or flow numbers (none sourced).
- Nozzle designs vary; describe "a" typical nozzle, not every nozzle.

## Visual notes (for drawing in code)
- Cutaway of the spout inside a filler neck; a pinhole on the underside near the tip, a hair-thin tube
  running up the spout into the handle.
- Handle cross-section: the main poppet valve, the venturi throat with its port, a round diaphragm with
  a chamber above, the latch pin between two latch balls, a coil spring.
- Air shown as cyan particles drifting into the pinhole; fuel as a rising brass/amber level.
- The click: the diaphragm bows up, the pin withdraws, the spring snaps the poppet shut.
