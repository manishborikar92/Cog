# Style families: the curated worlds a Short can live in

**Status:** current. Each family is a package in `render/families/<name>/`: a `family.json` and a `style-test/`.
**Related:** [brand core](brand-core.md) · [storytelling](storytelling.md) · [HyperFrames reference](../reference/hyperframes.md) · [audio kit](../reference/audio-kit.md)

A Short is built in three layers:

1. The **brand core**: captions, accents, the gear-iris, the finish pass and the sound identity.
2. One **style family** from this page, which gives the Short its world.
3. The episode's own **direction** in `06_animation/style_brief.md`.

The family is a starting grammar, not a template. The animator picks one per episode at stage 6. The visual anti-repetition check then makes sure the episode's direction differs from recent Shorts in the same family.

## The families

| Family | Folder | Best for | BGM preset | Caption plate |
| --- | --- | --- | --- | --- |
| **Illustrated Diorama** | `illustrated-diorama` | Pillar C what-ifs, physics in the world, everyday places | `diorama_night` | none |
| **Blueprint Cutaway** | `blueprint-cutaway` | Pillar A mechanisms: how a device works inside | `blueprint_pulse` | none |
| **Editorial Paper** | `editorial-paper` | Pillar D history, loopholes, inventions and the people behind them | `editorial_tick` | paper |
| **Micro-world Characters** | `micro-world` | Inside-things stories: a system told by the tiny actors doing its job (packets, cells, parts) | `microworld_bounce` | none |
| **Live Interface** | `live-interface` | Pillar B apps and algorithms: what an interface does behind the screen | `interface_glide` | glass |

The BGM preset names match `audio_kit/bgm.py` and the `style_families` table in the database. The audio scaffold picks the preset from the first beat's `family_hint`.

### Illustrated Diorama

A stack of flat cut-paper planes in a shallow box, lit like a model set:

- **Planes:** 5–7 per shot (sky, far, mid, hero, near). Shapes use flat fills only; depth comes from layer order, drop shadows and depth of field.
- **Camera:** slow dolly and push-ins with parallax between planes, using the depths in `family.json`. It never does a flat 2D pan.
- **Colour:** one hero colour mass per shot.
- **Characters:** paper-cut puppets with oversized heads. Heads lead and arms follow.
- **Transitions:** dive-through, plane slide.

### Blueprint Cutaway

An engineer's drawing that comes alive:

- **Drawing:** chalk lines on navy drafting film. Parts are drawn on by the pen, then cut open, and cut faces are hatched.
- **Colour:** only what moves or matters gets an accent. Brass means force, cyan means air or signal, and emerald means "it works".
- **Camera:** orthographic, with straight push-ins and tracks along a mechanism.
- **Characters:** a single-weight technical figure that shows scale and the human action.
- **Transitions:** redraw, section slide.

### Editorial Paper

A printed magazine spread that moves:

- **Page:** halftone figures and flat spot colours on warm newsprint, with torn-paper edges and paper-strip labels.
- **Characters:** two-colour cut-outs (ink plus one spot colour) acting like puppets. A figure is never a real person's likeness.
- **Camera:** a reader's eye over a page, with scroll tracks and tilts of 3° or less.
- **Variant:** a "night edition" for dark stories.
- **Transitions:** page turn, strip wipe.

### Micro-world Characters

A macro lens dropped into a tiny world, where the system's parts are the cast:

- **World:** soft vinyl-toy actors on a giant-scale ground. Circuit traces are roads, solder joints are boulders, a capacitor is a tower. The oversized environment tells the scale.
- **Depth:** a shallow macro depth of field. The far layer is blurred 4–6 px, the near foreground 8 px, and seeded bokeh discs appear only in the far layer.
- **Colour:** the body colour names the role and stays fixed for the episode. Brass carries load, cyan carries signal, emerald means accepted or working, and alert red means rejected.
- **Camera:** actor height and a low angle, trucking along the road the actors travel, with a push-in on the one actor that breaks the pattern. Never a top-down map.
- **Characters:** bean-shaped actors with big eyes. Every hop has anticipation and a landing squash, and crowds move with seeded offsets so no two match. Every actor has a job the narration names.
- **Transitions:** focus pull, follow-cut.

### Live Interface

An invented, generic interface that comes alive at poster scale:

- **Surfaces:** flat UI panels with soft depth (one shadow, 2 px borders, radius 22–28 px). Placeholder text is rounded bars, never lorem ipsum.
- **Data:** tabular numbers in Space Grotesk that count, with units, and lists that re-sort themselves with a spring.
- **Glow:** one changing element per beat, and only it gets the accent outline (emerald wins, brass is activity, cyan is signal).
- **Camera:** UI-native motion. Springs on every move, staggered reveals, gentle push-ins on the element that changes. The camera never tilts a flat UI into fake 3D.
- **Characters:** a flat-vector person, waist up, beside the screen. They follow the interface with their eyes, point at what changes and react to the reveal.
- **Originality:** never a real app's layout, logo, icon set or brand colours, and never screenshots or stock UI kits.
- **Transitions:** panel swap, zoom-through a UI element into its inner logic.

## What `family.json` holds

| Key | Meaning |
| --- | --- |
| `name`, `title`, `version` | Identity. `name` is the folder and the value the storyboard's `family_hint` uses. |
| `best_for` | The pillars and topics the family suits. The animator uses it when choosing. |
| `medium` | One paragraph describing the physical medium the world is made of |
| `palette` | Base colours, ink, spot colours and the brand accents it uses, plus named `variants` |
| `materials` | How each surface is made, with the `render/lib` call that makes it (for example `CC.paperDefs`) |
| `camera` | The camera grammar, the allowed moves, and parallax depths or depth of field where they apply |
| `transitions` | The family's cuts. The gear-iris at the twist always comes from the brand core. |
| `character` | The look and the acting rules for on-screen people. They are never Cog: Cog is only heard. |
| `type` | How display text and labels look. Captions always come from the brand core. |
| `caption_plate` | `none`, `paper` or `glass`: the only caption setting a family may change |
| `finish` | Grain, vignette and grade values for the brand finish pass |
| `rules.do`, `rules.dont` | The family's hard rules. QA's craft test reads them. |
| `bgm_preset`, `needs_three` | The audio preset, and whether `scenes.py` copies Three.js into the kit |

## The style test

Every family has a 6–8 s 9:16 style test in `style-test/`. It proves that the family works on the kit, with an on-screen character and the brand captions:

- `test.json` sets the duration, the caption text and its time window, and optionally `twist_at` and `plate`.
- `compositions/scene.html` is the hand-written scene.
- Everything else (`index.html`, the overlay, `data/timeline.js`, `kit/`) is generated:

```powershell
.venv\Scripts\python.exe scripts\scenes.py styletest blueprint-cutaway
node $env:USERPROFILE\.claude\skills\hyperframes\scripts\plugin-cli.mjs check --json render\families\blueprint-cutaway\style-test
```

A family is ready when its style test shows 0 errors in `check`, its frames have been reviewed, its draft render passes `scripts/qa/check_spec.py --draft`, and the owner has approved the channel look (Checkpoint D).

## Adding a family

1. Copy the folder of the closest family, then rename it and change `name`.
2. Write `family.json`. Every key in the table above is required.
3. Add a BGM preset to `audio_kit/bgm.py` (or reuse one), and add the family to the `style_families` table in a new migration (`db/migrations/NNN_<name>.sql`).
4. Write `style-test/compositions/scene.html` and `test.json`, then run `scenes.py styletest <name>`.
5. Run `check` and review the frames (`snapshot --at`).
6. Render a draft and run `check_spec.py --draft` on it.
7. Get the owner's approval. Then add the family to the table on this page and set its `style_families.status` from `testing` to `active`. The seed migration already lists every planned family as `testing`.
