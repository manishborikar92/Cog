# Research dossier: why your seatbelt locks when you yank it

**Episode:** 2026-12-08-ep001-hidden-mechanism · **Pillar:** A · **Topic id:** 40 (score 82.5)

## The mechanism in three steps

1. **The belt lives on a spring-loaded spool.** A coil spring winds the webbing back in and keeps it snug. Pull gently and the spool turns freely, so you can lean forward.
2. **Two mechanical "sensors" watch for trouble.** Neither uses electronics:
   - **Car sensor (vehicle-sensitive):** a small weighted pendulum or steel ball sits in a cup. When the car decelerates hard, inertia carries the weight forward. It rocks and lifts a pawl.
   - **Belt sensor (webbing-sensitive):** a weighted lever rides on the spool. At a gentle pull the spool turns slowly and a light spring holds the lever in. A sharp yank spins the spool fast, centrifugal force flings the lever's weighted end outward, and it catches.
3. **Either sensor jams a pawl into the ratchet.** The spool carries a toothed ratchet wheel. Once the pawl drops into a tooth, the spool cannot unwind, and the belt holds you within about an inch.

### What the viewer must see

- The spool turning freely under a slow pull, with the lever tucked in and the ball resting.
- The same spool under a yank: the spool blurs, the lever swings out, and the click into the tooth.
- A hard stop: the ball rocks forward in its cup, pushes the pawl up, and click.
- Both paths ending at the same ratchet tooth: two triggers, one lock.

## Numbers

| Value | Meaning | Source |
| --- | --- | --- |
| 0.7 g | The deceleration at which a US emergency-locking retractor must lock | FMVSS 209 S4.3(j) (Cornell LII); Engineer Fix ("about 0.7 Gs") |
| 25 mm (about 1 inch) | The most webbing that may pay out before it locks at 0.7 g | FMVSS 209 S4.3(j) (Cornell LII) |
| 15° | The car sensor must **not** lock when the retractor is tilted this much or less | FMVSS 209 S4.3(j) (Cornell LII) |
| 45° | Past this tilt, a retractor made since 22 Feb 2007 must lock (rollover) | FMVSS 209 S4.3(j)(2)(i)(D) (Cornell LII) |
| 2–10 g | Typical webbing acceleration that trips the belt sensor | Engineer Fix only, **low confidence** |
| 1959 | Volvo's first production three-point belt (Nils Bohlin) | Wikipedia only, medium confidence |

## Claims table

| # | claim | source URL | confidence |
| --- | --- | --- | --- |
| 11 | When the car slows suddenly, a weighted pendulum or ball swings forward and drives a pawl into a toothed gear on the spool, so the spool cannot unwind. | https://www.ipm.org/amomentofscience/seatbelts/ · https://engineerfix.com/how-a-seat-belt-works-the-mechanics-explained/ | high |
| 12 | A sudden jerk spins the spool fast enough that a weighted lever on it swings outward by centrifugal force and engages the mechanism that catches the toothed gear. | https://www.ipm.org/amomentofscience/seatbelts/ · https://engineerfix.com/how-a-seat-belt-works-the-mechanics-explained/ | high |
| 13 | A spring attached to the spool keeps the webbing taut and reels it back in. | https://www.ipm.org/amomentofscience/seatbelts/ · https://www.yourmechanic.com/article/how-do-seat-belts-work | high |
| 14 | FMVSS 209 requires an emergency-locking retractor to lock before the webbing extends 25 mm at 0.7 g. | https://www.law.cornell.edu/cfr/text/49/571.209 · https://engineerfix.com/how-a-seat-belt-works-the-mechanics-explained/ | high |
| 15 | A vehicle-sensitive retractor must not lock when tilted 15° or less, and (made since 22 Feb 2007) must lock past 45°. | https://www.law.cornell.edu/cfr/text/49/571.209 | medium (one primary source) |
| 16 | The belt sensor typically trips at 2–10 g of webbing acceleration. | https://engineerfix.com/how-a-seat-belt-works-the-mechanics-explained/ | low: do not state as fact |
| 17 | Nils Bohlin developed the three-point belt at Volvo, first produced in 1959. | https://en.wikipedia.org/wiki/Seat_belt | medium |

## Myths and pitfalls

- **"There's a sensor or chip that locks it."** False for the lock itself. Both triggers are mechanical. Pretensioners, which fire a charge to tighten the belt in a crash, are a separate system and are out of scope for this Short.
- **"The belt locks because you pulled too far."** Distance doesn't trip it; speed does. That is the whole point of the belt sensor. (Some rear-seat belts also have a child-seat "automatic locking" mode when pulled all the way out. Leave it out, because it would muddy the story.)
- **"The belt sensor and the car sensor are the same thing."** They are two separate triggers that share one pawl and ratchet. Don't merge them visually.
- **Don't state the 2–10 g range.** It has one non-primary source.
- **Don't say "every car in the world."** The numbers are the US standard (FMVSS 209). Say "the US safety standard" if a number is used.

## Visual notes (for drawing in code; no images to copy)

- **Retractor housing:** a squat steel box. Inside are a webbing spool (a drum about 3× the belt's thickness) with a ratchet wheel of about 12–16 teeth on one end, and a flat spiral spring on the other side.
- **Car sensor:** a steel ball (or short pendulum) in a shallow cone-shaped cup beneath the ratchet, with a light pawl balanced on top. When the ball rolls up the cone, the pawl tips up into the teeth.
- **Belt sensor:** a small weighted lever pinned to the spool face, held in by a hair spring. It swings out on fast spin.
- **Scale cue:** a hand and the belt webbing. The mechanism is about palm-sized.
- **Family fit:** Blueprint Cutaway, which is chalk on navy with the cut faces hatched. Brass marks force (spring, pawl), cyan marks motion (spool spin), and emerald marks "locked/it works".
