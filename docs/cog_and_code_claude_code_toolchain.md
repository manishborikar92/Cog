# Cog & Code: Claude Code Animation Toolchain

*Researched Dec 8, 2026 · Fit: YouTube Shorts, 1080×1920 @ 60 fps, 100% code-rendered visuals/SFX/music, ElevenLabs for narration only.*  
**Related Docs:** `docs/cog_and_code_final_decisions.md` (Channel Strategy & Tech Stack) | `docs/audio_and_asset_production_rules.md` (Asset Rules) | `docs/cog_and_code_launch_plan.md` (Launch & Export Specs)

## 1. Recommended stack

**HyperFrames as the renderer, GSAP + Three.js skills for motion and 3D, Manim CE for math sequences, your existing ElevenLabs CLI for voiceover, Playwright CLI + FFmpeg for QA.** Prefer skills and CLIs over MCP servers; almost no MCP server earns its place here.

| Layer | Pick | Why | Official source |
| :--- | :--- | :--- | :--- |
| Renderer + agent skills | **HyperFrames** (Apache 2.0) | HTML/CSS/SVG/GSAP/Three.js to deterministic MP4 via headless Chrome + FFmpeg; ~450 ready-made blocks (captions, transitions, charts, 3D); no per-render fees | [GitHub](https://github.com/heygen-com/hyperframes) · [Claude Code guide](https://hyperframes.heygen.com/guides/with-claude-code) · [Docs](https://hyperframes.heygen.com/introduction) |
| Motion | **GSAP official skills** (GSAP and all plugins are free) | Correct timelines, easing, performance patterns | [greensock/gsap-skills](https://github.com/greensock/gsap-skills) |
| 3D | **threejs-skills** (MIT) | Per-topic skills: scenes, lighting, materials, shaders, post-processing, performance | [CloudAI-X/threejs-skills](https://github.com/CloudAI-X/threejs-skills) · alt: [three-agent-skills](https://github.com/emalorenzo/three-agent-skills) |
| Math / geometry | **Manim Community Edition** (MIT) + best-practices skill | Tested Manim CE patterns; avoids ManimGL/CE API mix-ups | [ManimCommunity/manim](https://github.com/ManimCommunity/manim) · [adithya-s-k/manim_skill](https://github.com/adithya-s-k/manim_skill) |
| Voiceover | **ElevenLabs** via your `elevenlabs_cli.py`; optional official `text-to-speech` skill | Keeps the one-time, script-locked generation rule | [elevenlabs/skills](https://github.com/elevenlabs/skills) · [Agent tooling docs](https://elevenlabs.io/docs/eleven-api/resources/agent-tooling) |
| Music + SFX | **Tone.js `Tone.Offline`** + numpy/scipy + FFmpeg `loudnorm` | Offline rendering is faster than real time; no new service or skill needed | [Tone.js docs](https://tonejs.github.io/) |
| Visual QA | **Playwright CLI + skills** | Frame screenshots and console errors with low token cost | [microsoft/playwright-cli](https://github.com/microsoft/playwright-cli) · [Docs](https://playwright.dev/agent-cli/introduction) |
| Export checks (optional) | **ffmpeg-skill** (community) | Probes and measures the final file against spec | [kajisho5/ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill) |
| Library docs (optional) | **Context7 MCP** (MIT) | Current GSAP/Three.js/Manim docs in context | [upstash/context7](https://github.com/upstash/context7) |

## 2. Renderer comparison

| | **HyperFrames** (recommended) | **Remotion + Three.js** |
| :--- | :--- | :--- |
| Authoring | Plain HTML/CSS + seekable animation (GSAP, Three.js, Lottie, WAAPI); no build step | React/TSX components; bundler |
| License | Apache 2.0, no thresholds | Source-available; free for individuals and teams of up to 3, paid Company License above that |
| Claude Code setup | 9 skills or a plugin | Official plugin plus a full skill set (`remotion-best-practices`, `-create`, `-render`, `-captions`, `-docs`) |
| Cloud rendering | Local, Docker, AWS Lambda | Mature Remotion Lambda (unneeded at $0 local render) |
| Best fit for Cog & Code | Live browser UI mockups, GSAP choreography, agent-written scenes | A typed React component library |
| Risk | Younger project, evolving editor; pin versions | License terms if the team grows past 3 |

**Verdict:** HyperFrames fits "live browser-rendered UI mockups" and agent-written scenes best, and has no license cliff. HyperFrames ships a `remotion-to-hyperframes` skill, so switching later is cheap. Choose Remotion only if you want a React component library.

Remotion install (alternative): `claude plugin marketplace add remotion-dev/claude-code-plugin` then `claude plugin install remotion@remotion`, or `npx skills add remotion-dev/skills`. Sources: [Remotion skills](https://www.remotion.dev/docs/ai/skills) · [License & pricing](https://www.remotion.dev/docs/license/pricing).

## 3. MCP servers: what is worth it

| Server | Verdict | Reason |
| :--- | :--- | :--- |
| Context7 | Optional | Up-to-date docs for fast-moving libraries. `claude mcp add context7 -- npx -y @upstash/context7-mcp` |
| Playwright MCP | Skip, use the CLI | Microsoft recommends CLI + skills for coding agents (fewer tokens). MCP only if you need persistent browser state: `claude mcp add playwright npx @playwright/mcp@latest` |
| ElevenLabs MCP | Skip | Goes beyond speech (images, video) which your rules exclude, and can burn credits. Your CLI already does locked one-time narration |
| HyperFrames connector (beta) | Skip | Cloud authoring inside chat; unnecessary with Claude Code |

## 4. Guardrails: conflicts with your "zero AI media" rule

- **`/media-use` (HyperFrames core set)** sources or generates music, SFX, images, avatars and video with HeyGen or free tools. `npx hyperframes init` and `npx hyperframes skills update` install the core set, so **delete `.claude/skills/media-use`** after init (and skip `/style-sampling` unless you have reviewed it). The Claude Code plugin route auto-discovers the full `skills/` folder, so use the explicit install below instead.
- **ElevenLabs skills repo** also contains `sound-effects` and `music`. Install `--skill text-to-speech` only.
- **Community skills** (e.g., HyperFrames community skills) are labelled review-before-use. Read each `SKILL.md` before installing; skills run with your agent's permissions.
- Add to the project `CLAUDE.md`: *"Follow `docs/audio_and_asset_production_rules.md`. No AI-generated or stock media."*

## 5. Install (copy-paste)

Prerequisites: Node.js 22.19+, FFmpeg, Python 3.10+, a LaTeX distribution (for Manim `MathTex`).

```bash
# Renderer skills (explicit list, skips media-use); or run once per skill
npx skills add heygen-com/hyperframes --skill hyperframes hyperframes-cli hyperframes-registry
npx hyperframes init cog-and-code-shorts      # then remove .claude/skills/media-use

# Motion + 3D
npx skills add greensock/gsap-skills
npx skills add CloudAI-X/threejs-skills

# Math
uv tool install manim                         # or: pip install manim
npx skills add adithya-s-k/manim_skill/skills/manimce-best-practices

# Voiceover (optional; you already have elevenlabs_cli.py)
npx skills add elevenlabs/skills --skill text-to-speech

# QA
npm install -g @playwright/cli@latest && playwright-cli install --skills
npx ffmpeg-skill                              # optional

# Optional docs MCP
claude mcp add context7 -- npx -y @upstash/context7-mcp
```

## 6. Production loop

```text
script.md (locked) → ElevenLabs VO + timestamps (CLI)
  → HyperFrames scene: HTML + GSAP + Three.js, Manim clips as layers
  → procedural SFX/music (Tone.Offline / numpy) → mix
  → npx hyperframes render → FFmpeg final pass (-14 LUFS, spec flags)
  → ffprobe check + Playwright frame screenshots (safe zones, mute-readability)
  → yt_cli.py upload (Unlisted)
```

## 7. Pilot checks (before the 6-episode batch)

1. Render a 10 s test at **1080×1920 / 60 fps**; confirm with `ffprobe` against your export spec (H.264 High, `yuv420p`, BT.709, GOP 30, 2 B-frames, AAC 48 kHz). If HyperFrames does not expose every flag, finish with an FFmpeg re-encode.
2. Confirm a Three.js scene stays **frame-accurate when seeked** (no wall-clock animation).
3. Render a Manim clip with a **transparent background** and composite it into a HyperFrames scene.
4. Confirm no installed skill fetches stock or AI media.

## 8. Also considered

- Manim agent pipelines: [vumichien/manim-skill](https://github.com/vumichien/manim-skill) (4-role plugin), [Yusuke710/manim-skill](https://github.com/Yusuke710/manim-skill) (plan, code, render, iterate). Heavier than needed; start with the best-practices skill.
- Pure-code motion-design skills that fetch stock music or images (e.g., `claude-motion-design`, `showreel`): conflict with your asset rules.
