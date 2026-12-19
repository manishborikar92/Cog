# Channel strategy: Cog & Code (`@cogandcode`)

**Status:** current. Numeric specs live in [docs/specs/canonical.md](../specs/canonical.md); hard rules live in [AGENTS.md](../../AGENTS.md).
**Related:** [decision rules](decision-rules.md) · [creative bible](../creative/creative-bible.md) · [export spec](../standards/export-spec.md) · [asset policy](../standards/asset-policy.md)

## Identity

| Item | Decision |
| --- | --- |
| Channel | **Cog & Code**, handle **`@cogandcode`**, on its own Google Brand Account with 2-Step Verification. |
| Separate channel | `Sutradhar Chronicles` (`@sutradharchronicles`) stays separate. No merging, rebranding or cross-promotion. |
| Domain and contact | `cogandcode.com` and a dedicated business address for the public contact field. |
| Positioning | **Hidden Mechanics & Clever Systems.** Story-driven visual explanations of the hidden engineering, physics, algorithms and design tricks inside everyday objects, buildings, apps, games and historical systems. |
| Format | YouTube Shorts only: 9:16, 1080×1920, 30 fps. No long-form, no other platforms, no dubs (for now). |
| Narrator | One narrator voice, heard and never seen. |
| Mascot | The frog mascot is channel branding only (profile picture, banner). It never appears in a video, and neither does any brand mark. See the [creative bible](../creative/creative-bible.md). |

**Channel description (as published):**

> How everyday machines, algorithms, apps, and physics actually work, told as fast, original code-rendered visual stories. From hidden mechanical tricks to clever software systems, every Short unpacks the logic hiding in plain sight.

## Content pillars

| Pillar | Target share | Focus | Example ideas |
| --- | :---: | --- | --- |
| **A**: Hidden everyday engineering and failures | 40% | Cutaway mechanics, everyday devices, real engineering stories | Why gas pumps shut off without a sensor; how a mechanical watch ticks without batteries; why bridges fail from resonance |
| **B**: Secret tricks in the apps and games you use | 25% | Reconstructed UIs, game moments, the hidden trick behind something everyone has used | Why progress bars lie; how map routing answers in 200 ms; how noise-cancelling headphones erase sound |
| **C**: "What if" and counterintuitive physics or maths | 20% | Thought experiments, probability paradoxes, geometric proofs | The probability paradox that breaks casinos; what happens if a submarine hull cracks at 4,000 m |
| **D**: Clever loopholes and historical system hacks | 15% | Narrative micro-stories of workarounds and design flaws | The tiny design flaw that cost millions; the junk mail that legally outsmarted a bank |

How the next pillar is chosen (deficit score, performance multiplier, run limits) is in [decision rules](decision-rules.md).

## Audience and language

- **Smart, curious adults with no background in the subject**, anywhere English is spoken. Every Short must work for a viewer who has never studied the topic, and still reward one who has.
- **Mature, never childish.** Respect the viewer's intelligence, not their vocabulary: keep the depth, drop the jargon (one technical term at most, and only with a vivid everyday picture). Lead with a human story: someone who wanted something, a surprising failure or trick, real stakes. The tone is confident, witty and cinematic; never cute, never talking down, never a lecture.
- **The dinner-table test:** a viewer can retell the Short to a friend in one sentence, and the friend leans in.
- Aim for **40% or more Tier-1 viewers** (US, UK, Canada, Australia, EU).
- Neutral, crisp, conversational global English in narration, titles, descriptions and `.srt` captions.
- **Seed hygiene:** never share new Shorts with local friends or family for first views, and skip channel "warm-up" routines.

## Production stance

- Every visual, VFX, SFX and music element is made in code or is a vetted CC0 stem. ElevenLabs is used for voice only. See [asset policy](../standards/asset-policy.md).
- **Originality architecture:** one shared house style and studio library (creative bible, section 4), with an original story, subject drawings, set pieces, signature shot and score for each Short, all made in code. Thumbnails are checked against earlier ones (`cog-thumb check`). Original stories and code-made visuals are the defence against YouTube's inauthentic-content policy.
- **Audit trail:** each episode folder (script, story, scene code, stems, captions, local JSON manifests) plus `episodes/catalog.json` is the record of human creative direction.

## Duration and cadence

| Item | Rule |
| --- | --- |
| Duration | **Story-driven (`<= 180 s` platform ceiling)**—never padded or squeezed into an arbitrary 40–60 s band. Trim fluff while keeping clarity and narrative payoff complete. |
| Cadence | The first Short is the system test. After it, **one Short per day**, with a buffer of 1–2 finished Shorts. |
| Time zone | Times without a zone mean **IST (Asia/Kolkata, UTC+05:30)**. Uploads are scheduled in UTC. |
| Publishing | Every Short stops for owner approval at `final_approval` before upload. QA and one AI video review always run. |

## KPIs

**Per Short, at `+7d` retro** (from `cog metrics pull`, plus manual Studio entries):

| Metric | Target | If missed |
| --- | --- | --- |
| Stayed to watch vs swiped away | ≥ 70% | Rework frame 1 motion and the first 2 s. This is Studio only; enter it with `cog metrics manual`. |
| Average percentage viewed (APV) | ≥ 100% | Tighten mid-video pacing and the loop cut. |
| Engaged views | Trend up | These are the views that count for YPP. |
| Tier-1 share | ≥ 40% | Check that title, captions and language settings are clean. |

**Programme milestones (YPP, effective 2027-02-01):**

- **Early YPP:** 500 subscribers and 3M engaged Shorts views in 90 days.
- **Full YPP** (Shorts Creator Pool, Targeted Shorts Ads, Premium): 1,000 subscribers and 20M engaged Shorts views in 90 days.
- **Ongoing Creator Pool floor:** 10M engaged Shorts views in the trailing 90 days.

AdSense for YouTube is created and linked **only inside YouTube Studio → Earn**, and only once eligible. Never create a standalone AdSense account first.

## Learning loop

Every published Short writes metric snapshots at the `+7d` consolidated retro (plus optional `28d` tracking). The Retro Analyst turns them into `learnings` rows: a heuristic, its evidence, its sample size and its status. Every research brief reads those learnings through `cog brief`. A heuristic only becomes a rule once `n >= 5`. Details are in [decision rules](decision-rules.md).
