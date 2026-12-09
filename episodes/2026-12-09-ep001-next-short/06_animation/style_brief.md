# Style brief: 2026-12-09-ep001-next-short ("This Ice Won't Shatter")

## Direction
| Item | Choice |
| --- | --- |
| Family | **illustrated-diorama** (storyboard hinted blueprint-cutaway; the owner asked for "stunning 2.5D", and the diorama's layered paper planes with parallax deliver that best, with isometric cut-paper objects as the hero layer) |
| Palette variant | **arctic night**: the family's night variant; base #0a0f1d / #111b31 / #15233f, hero mass = ice cyan (#d9f4ff / #93d3ef / #62b6dd); amber = heat/load (thermometer, meter), brass = mechanism (fibre flash, cellulose web), emerald = "it works" ("blocked") |
| Hero motif | a translucent ice cube under a steel press |
| Signature shot | the camera rides a crack tip through the ice until it stalls on a fibre (B05) |
| Novelty | a growing crack polyline that forks across parallax ice planes; the same crack motif told three ways (stalls → shatters → stalls) |
| Characters | none (objects only; no people, no likeness; Cog never drawn) |
| Visual check | `cog visual check` PASS; stored with `cog visual set` |

Materials: CC.paperDefs paper filter on backdrop and floor planes, hero filter on the hero object; flat fills only; emissive glow only on lamps (moon in B02, dome window in B10). Camera: slow push-ins, a back-out reveal (B05) and a dive-through (B10), parallax depths sky 0.2 / far 0.4 / mid 0.75 / hero 1.0 / near 1.4 with depth-of-field blur. Shared drawing code is in `scenes/ep/ice.js`.

## Beats
| Beat | Window (s) | Shot | Camera | On-screen action | SFX sync (cues.json) |
| --- | --- | --- | --- | --- | --- |
| B01 hook | 0.00–2.09 | iso cube on a floe, press above | push 1.0→1.07 | press already falling on frame 0, slams at 0.09; crack shoots in, decelerates, stalls at 1.18; stall-tick ring; "won't shatter?" | piston_thunk + boom_soft @0.02, gear_ratchet skitter @0.22, glass_tink @1.2 |
| B02 stakes | 2.09–8.54 | night Atlantic, moon, fog | push 1.0→1.07, drift up | ice carrier glides in from the right and rests by 2.9; 600 m ruler draws on "six hundred metres"; light sweep along the hull on "made of ice"; "1943", "600 m of ICE" | whoosh @0, creak @3.0, boom_soft @4.95 |
| B03 obstacle | 8.54–14.25 | plain cube on floor | push 1.0→1.1 | "brittle" @1.75; crack zips down the front edge @2.88 with branches; block bursts into 27 shards @4.7 that fly toward the lens; flash + kick | gear_ratchet @2.88, glass_tink + thud @4.7, tinkles @4.95/5.15 |
| — twist | 14.25 | **gear-iris** (overlay) closes on the debris and opens on B04 | | `twist_at` 14.25 | reveal_hit impact @B04+0.0 |
| B04 twist | 14.25–18.12 | iso glass tank | settle 1.12→1.0 | wood-pulp fibres pour in and swirl; swirl eases to a stop at 2.6 while the water freezes (frost line rising); "14% wood pulp" counts 0→14 | liquid_rush @0.6, rustle @1.0, glass_tink @2.4, ui_pop @2.9 |
| B05 payoff | 18.12–28.10 | **signature**: macro inside fibre ice → back-out to the whole block | follows the crack tip at s 2.4; backs out 4.35–5.4; exterior 1.3→1.0 | crack accelerates to the fibre (1.89, brass flash + twang), bends along it (2.87), stalls (4.0) with micro-branches; "crack: blocked"; outside the crack is contained; press drops 7.25→7.85, the cube dents and squashes 3.8% and stays whole; press lifts | gear_ratchet @0.56, spring_snap @1.89, clock_tick @2.87/3.5, downer @4.0, thud @7.85 |
| B06 payoff | 28.10–32.21 | balance scale | push 1.0→1.05 | big pykrete block vs smaller concrete block (volume ratio ≈ density ratio), "1 kg" each; projectiles hit both @0.4/0.65 with impact rings, neither breaks; beam damps to level; "kilo for kilo", "= concrete" | thuds @0.4/0.65, metal_click @3.28 |
| B07 obstacle | 32.21–36.97 | carrier + thermometer | push 1.0→1.06 | mercury climbs past −15 °C; deck droops (sag 74 px from 1.0 s); "−15 °C or it sags"; scene flattens into a chalk blueprint at 2.6; "SHELVED 1943" stamp slams @4.13 | creak @0.4, whoosh_fall @2.6, piston_thunk @4.13 |
| B08 twist | 36.97–45.54 | microscope viewport | slow zoom inside 1.0→1.38 | "2026"; viewport opens with a scan line; ice pockets on a hex lattice; brass cellulose web draws outward on "nano cellulose"; two-ended protein glue pops in (6.0) and clasps on "glues" (6.78) and "ice" (7.78) | scan_sweep @0, data_blip @4.3/4.75, latch_click @6.78/7.78 |
| B09 payoff | 45.54–50.27 | 2 cm cube in a press + load meter | push 1.0→1.05 | meter passes ICE on "plain ice" (1.84, mark turns cyan) and stops just short of CONCRETE on "concrete" (2.92); "N× plain ice" counts to 10× | riser @0, confirm_beep @1.84, clock_tick @2.92 |
| B10 loop | 50.27–55.08 | composite dome under aurora | push, then dive into the dark doorway 2.6→4.35 | "next: the Arctic"; dark at 4.3; the opening frame (cube under the raised press) settles in from scale 1.14 to 1.0 | wind_bed @0, swell @2.6, Cog motif (BGM) in the last 0.9 s |

## Loop seam
B10 ends on `EP.openingScene` at camera scale 1.0 with the press raised 300 px, which is exactly B01 at t = 0 (verified by snapshot at 55.07 s vs 0.0 s). The last line "ice that refuses to break" answers into B01's "This ice won't shatter", and the press falls on the first frame of the loop.

## Checks
- `hf check`: 0 errors. Warnings: `outside_safe_zone` on the caption overlay (expected) and on top labels at y 206–236 (inside our 200 px top strip, stricter HyperFrames heuristic); `escaped_container` on B05 macro planes (intended camera transforms at scale 2.4).
- Frames reviewed: hook, every beat middle, twist before/at/after the iris, loop seam.
