# Camera & Continuity

Safe-zone coordinates (`y: 220–1080` subjects, `y: 1100–1400` captions) and motion bars (`max_hold`, `motion_density`, `loop_seam`) live **once** in **[docs/specs/canonical.md](../specs/canonical.md)**.

## Grammar
- **Motivate every move:** push in to isolate a mechanism/detail, pull back to reveal scale/context, pan horizontally to connect cause and effect. Use `CC.camera.move / push / pan` across 2.5D depth planes (`0.2..1.4`).
- **No fixed cut quotas:** let spoken beats and physical cause-and-effect drive shot length organically.
- **Transitions:** favor visual match cuts, camera wipes, scale pushes, or object-led transitions over generic opacity fades.
- **Non-speaking character continuity:** preserve facing direction (`left`/`right`), eye-line toward the prop/mechanism being explained, consistent scale across shots, and clean grounded contact shadows (`render/brand/characters.js`).
- **Loop seam:** return final framing/lighting energy toward frame 0 so replays flow smoothly.
