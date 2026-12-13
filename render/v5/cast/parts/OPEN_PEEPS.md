# Open Peeps comparison (phase 1a)

**Verdict: keep our parametric drawn parts. Use nothing from Open Peeps.**

Open Peeps by Pablo Stanley is CC0 ("Free for commercial and personal use under CC0 License", openpeeps.com). The owner approved it by name. On 2026-12-12 we downloaded the site's free "grab and go" SVGs into `.build/openpeeps/`, which is untracked. The set was:
- sit-stand-walk;
- three mixes;
- five single peeps;
- "happy".

We set four peeps beside our pilot cast on one page. The page is `.build/opcompare/`, and its image is `.build/v5cast/openpeeps_compare.png`.

## What we found

| | Open Peeps (free SVGs) | Our parts (`parts/`, `face.js`, `hands.js`) |
| --- | --- | --- |
| Structure | One merged drawing per pose, with no joints or layers. The single peeps are head-and-torso busts. | Separate cards on a skeleton: torso, neck, head, two-bone arms and legs, feet, hands |
| Views | One angle per drawing | Front, 3/4, profile and back, mirrored, chosen from the camera each frame |
| Faces | Drawn into the pose | 18 expressions, 11 mouth shapes, blinks and gaze, redrawn each frame |
| Period | Modern clothes (t-shirts, sneakers, an eyepatch) | A parts grammar for an early-1900s cast: hats, waistcoats, frock coats, aprons, dresses, beards |
| Colour and light | Black ink with white fill | Period palette, cel-shaded by the scene's lights, casting shadows |
| Kit | The pose-able parts library (heads, bodies, faces as separate pieces) is a separate download through Gumroad, which was not approved and not used | Code in this repo, under our licence |

## Why we keep our own

- Our walks, the double take and the grip need jointed limbs and views that turn with the camera. A single-pose drawing has neither.
- The modern line-art look would read as a "startup illustration". That fights the period setting and the lit 3D world of D2.
- Getting the parts library would mean a new download through Gumroad, which nobody has approved. Fitting it to the rig would also cost more than the drawing code we already have.

## Kept for reference

- Open Peeps mixes faces from a small set of eye, brow and mouth strokes. Our `face.js` works the same way.
- Its strong silhouettes are worth matching. The frame reviewer checks silhouettes on our cast.
