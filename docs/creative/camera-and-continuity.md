# Camera and continuity

Motion, transition, and continuity craft rules for Stage 2 (`02_script/direction.md`) and Stage 4 (`04_animation/shot_plan.md`). Read alongside [creative bible](creative-bible.md) and [architecture](../architecture.md).

## 1. Story & Shot Architecture

- **Write cleanly in beats and scenes:** one scene/shot unit flows coherently into the next without jarring spatial resets.
- **Every location or time jump earns a clear bridge:** match cuts, locked lighting transitions, push-throughs into detail/diagrams, or physical foreground wipes—never arbitrary blurry whip-swishes.
- **No fixed cut quotas:** edit cadence serves comprehension and wonder. Let complex reveals breathe, and drive brisk setup when tension rises.

## 2. Camera Craft in HyperFrames

1. **Motivated framing:** push in to examine an inner mechanism, track motion across components, pull out to reveal shocking scale, or hold locked while lighting/time transforms.
2. **Land before the word:** let camera settling or hero object entrance complete cleanly just before the key explanation hits so viewers process picture + voice effortlessly.
3. **Eased weight:** use natural easing curves (`power2.out`, `power3.inOut`, seeded `CC.springEase`); avoid robotic linear slides unless depicting mechanical clocks/trains.
4. **Stay visually alive (`motion_density >= 0.95`):** pair foreground action with subtle parallax, grain/atmosphere, indicator movement, or gentle camera breath so no frame stalls into dead hold (`max_hold <= 1.0 s`).
5. **Safe zones & captions:** keep subjects centered above the caption band (`y < 1080`), labels beside their anchor, and margins clear of YouTube Shorts UI chrome (`top 200`, `bottom 420`, `right 140`, `left 60 px`).

## 3. Allowed Transition Vocabulary

| Transition | Use for | Craft note |
| --- | --- | --- |
| **Continuous move** | Moving smoothly across one unified world or diagram | Settle clearly before the next spoken explanation |
| **Cut on action** | Jumping places while kinetic momentum carries across | Action starts before the cut, completes immediately after; sound bridges it |
| **Locked lighting / time-lapse** | Time passing or truth illuminating the same object | Keep framing steady while light/atmosphere shifts dramatically |
| **Push-through** | Diving into an X-ray view, circuit, UI, or cross-section | Frame passes cleanly through an aperture/edge into the inner world |
| **Match cut** | Comparing historical vs modern or small vs colossal | Match anchor geometry scale and position across frames |
| **Physical wipe** | Scene shift masked by foreground geometry | Solid foreground object crosses cleanly across the frame |
| **Short dissolve (<= 0.3 s)** | Gentle mood/era bridge only when physical bridges don't fit | Use sparingly |

## 4. One-Pass Verification

- `hf check` ensures zero timeline/DOM composition contract violations.
- One `hf snapshot --review` visual check inspects staging, framing, contrast, and text legibility before the single `--quality delivery` render.
- `cog-qa` checks `max_hold`, `motion_density`, `sfx_visual_sync`, `caption_sync`, and spec compliance; `frame-reviewer` conducts one cold visual craft review on `render/final.mp4`.
