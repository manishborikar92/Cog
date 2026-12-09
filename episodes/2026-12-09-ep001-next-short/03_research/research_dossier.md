# Research dossier: Super ice (topic 100)

## The mechanism (animate this)
1. **Ice is brittle.** Ice is a crystal. Under load, a tiny flaw becomes a crack, and with nothing in its way the crack races straight through the block, so the block shatters. Pure ice beams failed unpredictably, anywhere from 5 to 35 kg/cm² (Perutz 1948).
2. **Add fibres.** Freeze about 14% wood pulp into the water (pykrete). Fibres now criss-cross the ice.
3. **The crack hits a wall.** A growing crack meets a fibre and is blocked or forced to detour. The energy that would have split the block is spent pulling and bending fibres, so the block deforms and dents instead of exploding. Perutz: the fibres "eliminated brittleness"; pykrete could be machined on a lathe.
4. **The 2026 upgrade.** Hebrew University's BioPykrete swaps pulp for cellulose nanocrystals that freeze into a 3-D network around tiny ice pockets, plus an engineered "molecular glue" protein with one end that grips ice and one that grips cellulose. Result: about 10× pure ice's compressive strength, comparable to concrete, and about 70× the energy absorbed before breaking.
5. **Bonus physics.** As pykrete melts, the wet pulp on the surface forms an insulating skin that slows further melting.

What the viewer must see: the same crack in two blocks. In the plain block it runs straight through and the block shatters. In the fibre block it zig-zags, stalls and the block holds.

## Numbers (with sources)
| value | source |
| --- | --- |
| Pykrete ≈ 14% wood pulp / 86% ice by weight | Wikipedia Pykrete; Perutz 1948 (10–15% pulp mush) |
| Strength rises fast up to ~4% pulp, then levels off | Perutz 1948 |
| Crushing strength: ice 3.4 MPa, pykrete 7.6 MPa, concrete 17.2 MPa | Wikipedia Pykrete (UK National Archives ADM 1/15677) |
| Tensile strength: ice 1.1 MPa, pykrete 4.8 MPa, concrete 1.7 MPa | same |
| Density: ice 910, pykrete 980 kg/m³ | same |
| Sags unless colder than about −15 °C | Wikipedia Pykrete; Wikipedia Habakkuk (−16 °C) |
| Habakkuk II: ~600 m (2,000 ft) long, 2.2 million t, hull ≥ 12 m thick | Wikipedia Habakkuk; UH Engines No. 2720 ("over ten football fields") |
| Patricia Lake prototype: 18 × 9 m, 1,000 t, 1944 | Wikipedia Habakkuk |
| Judged impractical December 1943 | Wikipedia Habakkuk |
| BioPykrete: ~10× pure ice in compression, ~comparable to concrete, ~70× energy absorption; protein doubles both vs cellulose alone | ScienceDaily (1 Dec 2026); AFHU |
| Study: Adar … Shoseyov, Braslavsky, *Colloids and Surfaces B* 2026, 268:116037 | ScienceDaily |

## Claims table (recorded in the DB, claims 18–32)
| # | claim | source URL | confidence |
| --- | --- | --- | --- |
| 18 | Plain ice is brittle; pure-ice beams broke unpredictably at 5–35 kg/cm², and a crack shatters it | https://www.cambridge.org/core/journals/journal-of-glaciology/article/description-of-the-iceberg-aircraft-carrier-and-the-bearing-of-the-mechanical-properties-of-frozen-log-pulp-upon-some-problems-of-glacier-run/BE12BCCE68FE5D9C307299A2F1F2DFC6 ; https://en.wikipedia.org/wiki/Pykrete | high |
| 19 | WWII Project Habakkuk: ice aircraft carrier ~600 m / 2,000 ft long | https://en.wikipedia.org/wiki/Project_Habakkuk ; https://engines.egr.uh.edu/episode/2720 | high |
| 20 | Pykrete ≈ 14% wood pulp, 86% ice; named after Geoffrey Pyke; tested by Max Perutz | Pykrete (Wikipedia); Perutz 1948 | high |
| 21 | Fibres eliminated brittleness; pykrete was ductile, could be machined on a lathe, does not shatter | Perutz 1948; Pykrete | high |
| 22 | Fibres block a growing crack | Perutz 1948; https://www.sciencedaily.com/releases/2026/11/261129014726.htm | high |
| 23 | Pykrete ≈ 2× ice crushing strength (7.6 vs 3.4 MPa), ≈ 4× tensile (4.8 vs 1.1 MPa) | Pykrete; Perutz 1948 | medium |
| 24 | Against projectiles, weight for weight as good as concrete | Perutz 1948; UH Engines 2720 | high |
| 25 | Bullet-shatters-ice / ricochets-off-pykrete demonstration (accounts differ) | Pykrete; Habakkuk; UH Engines 2720 | **low**: legend framing only |
| 26 | Wet pulp skin insulates, slows melting | Pykrete; Habakkuk | medium |
| 27 | Sags unless colder than about −15 °C | Pykrete; Habakkuk | high |
| 28 | Carrier never built; judged impractical Dec 1943 (resources, steel) | Habakkuk; Pykrete | high |
| 29 | 2026 Hebrew University BioPykrete: ice + cellulose nanocrystals + ice-to-cellulose binding protein | ScienceDaily; https://www.afhu.org/2026/09/22/scientists-create-super-ice-that-is-10-times-stronger-and-far-harder-to-shatter/ | high |
| 30 | ~10× pure ice in compression, comparable to concrete, ~70× energy absorbed | ScienceDaily; AFHU | high |
| 31 | In super ice, cracks that meet the cellulose network are blocked or redirected | ScienceDaily; AFHU | high |
| 32 | Proof of concept only; durability, freeze-thaw and creep untested; aimed at polar building | ScienceDaily; AFHU | high |

## Myths and pitfalls
- **"Pykrete is stronger than concrete."** False. Its crushing strength is about 7.6 vs 17 MPa. It matched concrete *weight for weight* against projectiles. Say "nearly as strong" or "as tough as", never "stronger than concrete".
- **"Bulletproof ice."** The ricochet story has conflicting versions (who fired, which room, who got grazed). Frame it as "the story goes". Never show a real person firing.
- **"The 2026 ice is stronger than concrete."** The release says *comparable*, from one lab-scale study of 2 cm samples. Keep "in the lab" and "not ready for buildings yet".
- **"They built an ice ship."** Only a small 18 m prototype (Patricia Lake, 1944), and sources disagree on whether it was pykrete. Don't claim a pykrete ship sailed.
- Don't say "10× stronger than concrete" (some headlines garble this). It is 10× stronger than *ice*.

## Visual notes (descriptions only, for drawing in code)
- Two translucent ice blocks, cool blue, with faceted highlights and internal refraction streaks.
- A crack as a bright white jagged polyline that grows tip-first. In plain ice it forks and the block splits into shards (parallax depth layers flying apart). In fibre ice, thin warm-brown fibre strands (pulp) or a glowing hexagonal-ish nanocrystal web (2026) catch the tip: the line bends, stalls and fizzles.
- A ship silhouette (generic flat-top carrier, no insignia) at scale against stacked football fields for the 600 m beat.
- A compression press (two steel plates) squeezing a 2 cm cube, with a load meter.
- A "molecular glue" close-up: a two-ended protein shape, one end clasping an ice lattice, the other a cellulose rod.
- Mood: night-blue Arctic, frost particles, cold breath.
