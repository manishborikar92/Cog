# Draft review round 1 → draft_r3: what was fixed

Every finding from `frame_review_r1.json`, by id, with what changed. Library changes help every later Short.

| id | sev | fix |
| --- | --- | --- |
| F01 | major | The engine slate is off for draft and delivery (`direct.mjs build --slate none`). `main.js` now writes no scene stamp when the slate is empty. |
| F02 | major | "Shoves" is now a front three-quarter (az 55, 11 m): the disc reads face-on and the plume streams behind it, backlit. The propeller turns 2.7× faster (gear 0.9 → 2.4), with motion-blur ghost blades and a soft speed disc (new in the library). The chain crane now runs outside the blade sweep. |
| F03 | major | A new cut on "It's low gear" lands on a nose MS with the ribbon held limp. It snaps back with an overshoot at 41.65 (new `ribbon_snap` param), on the "cracks taut" pop, and holds 1.5 s after. |
| F04 | major | The limp-ribbon CU holds still through "right here". A new cut on "But" goes to the rear-wheel CU. |
| F05 | major | The plume is denser: 2600 particles, larger and softer, light warm tan, low rise. It streams back off the disc and is seen against the low sun from the front three-quarter at "shoves" and "strong". |
| F06 | major | The wheel CU is raised (contact patch above the band). A clay puff fires at both rear wheels on "drag" (new `puffs` param), on the thud. Then the crane rises to the blast. |
| F07 | major | Hook speed: faster propeller with blur ghosts; wheel dust lives 2.4 s (a rooster tail). The balloon is unchanged. |
| F08 | major | The sky's cloud band is feathered top and bottom (library `vfx.js`), so no straight edge ever shows. |
| F09 | minor | The S2 first key is re-aimed: the lamp lands at x 0.07, y 0.44, where the balloon was. |
| F10 | minor | Not done: the shrug and explain presets are fixed in the cast kit. |
| F11 | minor | Not done: no lamp-to-character light or window glow in this kit. |
| F12 | minor | New plan `sound.dips`: the bed and music dip 12 dB at the written pause (30.3–30.8) and the B06 tail (33.2–33.6). |
| F13 | minor | The second WIND SPEED tag is pinned above the balloon. |
| F14 | minor | Same as F06: the wheel CUs are raised. |
| F15 | minor | The crane and chain CU are moved out to 4.4 / 3.9 m, outside the blade sweep. |
| F16 | minor | The body is lighter (#41454f). |

Motion: the new short CU-to-CU moves failed the gate at 540 (motioncheck_voice_r1–r7). They were fixed with three new cut_on_action cuts on sentence breaks ('But', "It's low gear", 'The ground rushes') — 5 hard cuts in 60 s, inside the 6/min limit. motioncheck_voice_r8: PASS.

# After round 2 (draft_r4; frame review r2: revise; F17 and F18 new majors, all 8 round-1 majors fixed) → draft_r5

| id | sev | what was done |
| --- | --- | --- |
| F18 | major | Fixed (no re-check; my regression): `ribbon_snap` held the ribbon limp at every time before the snap, so the hook (S1) showed a limp ribbon. New `ribbon_hold_from` limits the hold to the record run (from S3); S1 streams back again and matches the loop end. |
| F20 | minor | Dust darker (#b48a5e) and thinner (wash alpha 0.32): no white blotches over the balloon. |
| F17 | major | **Open, to the owner.** The three in-scene cuts (33.57 'But', 41.27 "It's low gear", 43.23 'The ground rushes') are how the close-up-to-close-up moves passed the motion gate. Going back to one continuous path needs either looser framing (losing the CUs the round-1 review asked for) or an owner waiver of the motion gate's flags. |
| F10, F11, F15, F19 | minor | Not done (cast presets; no lamp-to-character light; crane clutter; crisp blades on 'shoves' at low spin rate). |
