# Cog & Code (`@cogandcode`) — Final YouTube Channel Strategy & Decisions

**Document Role:** Single Source of Truth (Finalized Decisions Only)  
**Date:** December 8, 2026  
**Scope:** Exclusively YouTube Shorts — Global English, 100% Code-Rendered Programmatic Production

## 1. Channel Identity & Account Architecture

| Decision Area | Finalized Selection |
| :--- | :--- |
| **Channel Name** | **Cog & Code** |
| **YouTube Handle** | **`@cogandcode`** |
| **Primary Domain & Contact** | **`cogandcode.com`** • Dedicated business email (e.g., `hello@cogandcode.com` or clean dedicated Gmail alias) |
| **Channel Creation Decision** | **Brand-new YouTube channel** created under a dedicated **Google Brand Account** (with 2-Step Verification enabled on the owning Google Account). |
| **Existing Channel Status** | Keep **`Sutradhar Chronicles` (`@sutradharchronicles`)** completely separate and untouched; do not merge, rebrand, or cross-promote it with Cog & Code. |

## 2. Channel Description & Visual Brand Identity

### Official Channel Description
> How everyday machines, algorithms, apps, and physics actually work—told as fast, original code-rendered visual stories. From hidden mechanical tricks to clever software systems, every Short unpacks the logic hiding in plain sight.

### Finalized Mascot & Visual Brand System ("Cog" the Tinkerer Frog)
- **Brand Mascot:** **"Cog"** — a charismatic, clever emerald-green tree frog (`#22C55E`) wearing a precision-machined warm brass watchmaker's gear-monocle (`#F59E0B`) with a glowing electric-cyan `</>` code reflection (`#38BDF8`) in the lens and a dark-navy utility collar with a brass cog pin. Connects *Cog/Frog* rhyme, *debugging* (frogs eat bugs), and spring-loaded biological mechanics.
- **Art Style:** Editorial tactile vector-illustration (clean bold silhouettes, subtle matte grain, warm-amber & cool-cyan rim lighting on deep midnight-navy blueprint `#0B1120`).
- **Color Palette:** Frog Emerald (`#22C55E` / `#10B981`), Machined Brass (`#FBBF24` / `#F59E0B`), Electric Code Cyan (`#38BDF8`), Deep Blueprint Navy (`#0B1120`), Chalk White (`#F8FAFC`), Slate Subtitle (`#CBD5E1`).
- **Profile Picture (`assets/branding/cog_and_code_profile_800x800.png`):** **800×800 px** PNG (685 KB; circular-crop verified at 220 px, 98 px, and 40 px on both YouTube Dark and Light themes). Centered portrait of Cog framed by a subtle circular blueprint reticle with generous outer margins.
- **Channel Banner (`assets/branding/cog_and_code_banner_2560x1440.png`):** **2560×1440 px** PNG (16:9). Features Cog paired with crisp `COG & CODE` wordmark (brass `&`), amber-to-cyan divider, `Hidden Mechanics. Clever Systems. Animated in Code.` tagline, and `@cogandcode` badge—all verified **100% inside YouTube's `1546×423 px` mobile safe zone**, flanked on desktop/TV by subtle amber gear schematics (left) and cyan algorithmic spline/node-graph schematics (right).
- **On-Video Aesthetic:** Clean dark/blueprint vector styling, glowing data/flow paths, crisp geometric cutaways, live browser-rendered UI mockups, and stylized 2D-in-3D Three.js scenes.

## 3. Selected Niche, Content Pillars & Genres

**Umbrella Positioning:** **Hidden Mechanics & Clever Systems** — narrative-driven visual stories revealing the hidden engineering, physics, algorithms, and design tricks inside everyday objects, buildings, apps, games, and historical systems.

| Pillar | Target Mix | Content Focus | Example Episode Concepts |
| :--- | :---: | :--- | :--- |
| **Pillar A — Hidden Everyday Engineering & Failures** | **40%** | Cutaway mechanics, everyday devices, and real-world engineering stories | Why gas pumps shut off without a sensor; how a mechanical watch ticks without batteries; why bridges collapse from resonance |
| **Pillar B — Secret Tricks in Apps, Games & Algorithms** | **25%** | Live HTML/CSS/Canvas UI reconstructions, game physics, and CS/AI mechanisms | Why progress bars lie to you; how Google Maps routes in 200ms; how noise-canceling headphones erase sound |
| **Pillar C — "What If" & Counterintuitive Physics/Math** | **20%** | High-viral-ceiling thought experiments, probability paradoxes, and geometric proofs | The probability paradox that breaks casinos; what happens if a submarine hull cracks at 4,000m |
| **Pillar D — Clever Loopholes & Historical System Hacks** | **15%** | Narrative micro-stories of clever system workarounds and design flaws | The tiny design flaw that cost millions; the piece of junk mail that legally outsmarted a bank |

## 4. Target Audience & Content Strategy

- **Target Audience:** Global English-speaking curious minds—tech-curious general viewers, students, engineers, gamers, and designers—optimized to capture **40%+ Tier-1 geographies (US, UK, Canada, Australia, EU)** for maximum Creator Pool RPM, YouTube Premium share, and post-February 2027 Targeted Shorts Ads.
- **Language:** Neutral, crisp, conversational **Global English** narration, titles, descriptions, and uploaded `.srt` captions.
- **Narrative Framework (6-Step Viral Story Arc):**
  1. **Second 0.0–2.0 Hook:** Open immediately on the single most surprising visual + curiosity-gap detail (no channel intros, no greetings).
  2. **Stakes:** Establish who/what is at stake in one concise sentence.
  3. **Obstacle:** Introduce the mechanical constraint, paradox, or impossible rule.
  4. **Twist:** Reveal the hidden mechanism, trick, or counterintuitive insight.
  5. **Payoff:** Deliver the clear visual explanation as the reward at the end.
  6. **Seamless Loop:** Engineer the final audio/visual beat to flow cleanly back into Frame 1.
- **Mandatory Quality Gates:**
  - **Curiosity-Gap Framing:** Never title episodes like dry textbooks; every script must pass the verbal *"Wait, what? How?"* Friends Test before coding.
  - **Mute-Readable Visuals:** Every Short must communicate its visual story cleanly without sound via clear motion states and kinetic captions.
  - **Seed-Audience Hygiene:** Never share published links with local friends/family for initial views, and skip channel "warm-up" routines.
- **Publishing Cadence:** Build a **6-episode pilot batch** (2 Pillar A, 2 Pillar B, 1 Pillar C, 1 Pillar D) before publishing Episode 1, then maintain **3–4 Shorts/week** (Mon/Wed/Fri/Sun).

## 5. Video Formats & Production Approach

- **Format Exclusivity:** **YouTube Shorts only** (no long-form video production).
- **Duration:** **40–58 seconds** for standard episodes (strictly <60s during launch to maximize Average Percentage Viewed); selective **90–120 second** Shorts only for deep paradoxes/stories with zero copyrighted music.
- **100% Programmatic Visual, VFX, SFX & Music Production:** All motion graphics, cutaways, physics simulations, UI mockups, 3D scenes, transitions, VFX, SFX, and background music beds are created programmatically with local tools/libraries. **Zero AI-generated images, video, music, SFX, or VFX.** See `docs/audio_and_asset_production_rules.md` for binding developer and AI agent rules.
- **Modular Originality Architecture:** Build reusable visual and audio primitives (camera rig, cutaway diagram helpers, particle/physics canvas, UI mockup kit, 3D Three.js stage, procedural SFX library, kinetic captions) while authoring bespoke scene choreography per episode to ensure full compliance with YouTube's **Inauthentic Content** policy.
- **Audit Trail:** Track every episode in a structured Git repository (`cog-and-code-shorts/episodes/epXX-.../`) containing `script.md`, scene source code, audio stems, and `.srt` captions as verifiable human creative-direction documentation for YPP review.

### Mandatory Technical Export Specifications

| Parameter | Finalized Specification |
| :--- | :--- |
| **Resolution & Aspect Ratio** | **1080×1920 px (9:16)**, square pixels, zero padding/black bars |
| **Container & Video Codec** | **MP4** (`-movflags +faststart`, no edit lists) • **H.264** High Profile, Progressive, `yuv420p` (4:2:0), **BT.709** color space |
| **Frame Rate & Bitrate** | **60 fps** • VBR **~12 Mbps** • Closed GOP 30 (`-g 30`), 2 consecutive B-frames (`-bf 2`) |
| **Audio Codec & Loudness** | **AAC-LC**, Stereo, **48 kHz**, **384 kbps** • Integrated loudness **-14 LUFS** (true peak **≤ -1.0 dBTP**) |
| **Shorts UI Safe Zone** | Keep critical visuals/text clear of **Top 200 px**, **Bottom 420 px**, **Right 140 px**, **Left 60 px**; center kinetic captions at **y = 1100–1400 px** |
| **Subtitles** | Export and upload clean English **`.srt`** captions on every Short alongside burned-in kinetic highlights |

## 6. Voiceover & Technology Stack Selections

| Layer | Finalized Selection | Role & Licensing |
| :--- | :--- | :--- |
| **Primary Rendering Engine** | **HyperFrames** (HTML/CSS/GSAP + SVG + Three.js, **Apache 2.0**) — *or* **Remotion + Three.js** if standardizing on a React/TypeScript component library | Deterministic 1080×1920 @ 60fps headless Chromium → FFmpeg rendering with \$0 local render cost. |
| **Specialist Math / Geometry Engine** | **Manim Community Edition** (Python, **MIT License**) | Used selectively for equation-heavy or geometric-proof sequences composited into the main renderer. |
| **Voiceover Narration ONLY** | **ElevenLabs** — Latest suitable model on paid **Starter (\$6/mo)** or **Creator (\$22/mo)** plan | Strictly voiceover narration only (one-time generation per episode after researching latest model docs and locking the script; see `docs/audio_and_asset_production_rules.md`). |
| **Music, SFX & Mixing** | **Local Programmatic Synthesis & FFmpeg** (`numpy`/`scipy`/`pydub`, Web Audio API/Tone.js, FFmpeg filtergraphs) | Zero AI music/SFX APIs and zero copyrighted commercial music; reusable procedural sound library with `-14 LUFS` normalization. |

## 7. Channel Settings, Monetization Readiness & KPIs

### Mandatory YouTube Studio Configuration
- **Feature Eligibility:** Complete **Intermediate** (Phone Verification) and **Advanced** (Valid ID or Video Verification) immediately before launching.
- **Country of Residence:** **India** (matches legal/tax residence for AdSense without restricting global English distribution).
- **Channel Keywords:** `hidden mechanics`, `how things work`, `engineering explained`, `clever systems`, `algorithms visualized`, `applied physics`, `ux tricks`, `programmatic animation`.
- **Audience Setting:** **No, set this channel as not made for kids.**
- **Upload Defaults:** Visibility = **Unlisted** (for mobile QA + thumbnail frame selection before publishing); Category = **Science & Technology**; Video Language = **English (United States)**; Title & Description Language = **English (United States)**; Comments = **On (Basic moderation)**.
- **Altered or Synthetic Content Setting:** Select **No** for non-realistic code-rendered animations with an original non-impersonating narrator voice; select **Yes** only if an episode ever depicts realistic synthetic scenes, alters real footage, or clones a real person's voice.
- **Shorts Thumbnail Selection:** Select the cleanest high-contrast visual frame (typically Frame 1) via the **YouTube Studio mobile app** before switching each Short from Unlisted to Public.
- **AdSense & YPP Setup:** Enable **Get notified** in YouTube Studio → Earn. Create and link **AdSense for YouTube strictly inside YouTube Studio** only once YPP thresholds are reached (never create an external standalone AdSense account beforehand).

### 2027 Monetization Targets & Core Launch KPIs
- **YPP Milestones (Effective February 1, 2027):**
  - *Early YPP (Fan Funding / Shopping / Partnerships):* **500 subscribers + 3M qualified engaged Shorts views in 90 days**.
  - *Full YPP (Shorts Creator Pool + Targeted Shorts Ads + Premium):* **1,000 subscribers + 20M qualified engaged Shorts views in 90 days**.
  - *Ongoing Monthly Creator Pool Floor:* **10M qualified engaged Shorts views in trailing 90 days**.
- **48-Hour Per-Short Studio Diagnostics:**
  1. **Stayed to Watch vs. Swiped Away:** Target **≥ 70%** (if lower, fix Frame 1 motion and first 2 seconds).
  2. **Average Percentage Viewed (APV):** Target **≥ 100%** (if lower, tighten pacing and loop cut).
  3. **Engaged Views:** Track Engaged Views (not public view counts) for YPP and revenue forecasting.
  4. **Top Geographies:** Monitor for **40%+ US/UK/CA/AU/EU** viewer share.

## 8. Project Structure

```text
cog-and-code/
├── .gitignore                                    # Protects OAuth credentials, API keys, tokens, .env & caches
├── assets/
│   └── branding/
│       ├── cog_and_code_profile_800x800.png      # Final YouTube profile picture — Cog mascot (800x800 px)
│       └── cog_and_code_banner_2560x1440.png     # Final YouTube channel banner — Cog mascot & lockup (2560x1440 px)
├── docs/
│   ├── audio_and_asset_production_rules.md       # Authoritative ElevenLabs & programmatic asset rules for devs/AI agents
│   ├── cog_and_code_claude_code_toolchain.md     # Claude Code animation toolchain, skills, guardrails & install guide
│   ├── cog_and_code_final_decisions.md           # Definitive single source of truth (this document)
│   ├── cog_and_code_launch_plan.md               # Ordered step-by-step setup, branding, settings & publishing playbook
│   ├── elevenlabs_cli_setup_and_usage_guide.md   # ElevenLabs API key setup, Eleven v4 preflight, timestamps & CLI guide
│   ├── youtube_cli_setup_and_usage_guide.md      # Google Cloud OAuth setup, CLI command reference & 2026 API limits
│   ├── youtube_shorts_channel_launch_strategy.md # @sutradharchronicles audit, rebrand vs. new evaluation & naming analysis
│   └── youtube_shorts_programmatic_strategy.md   # Deep niche research, YPP 2027 audit, reference Shorts & tech comparison
└── scripts/
    ├── elevenlabs_cli.py                         # Zero-dependency ElevenLabs voiceover CLI (eleven_v4, timestamps, lock)
    ├── requirements.txt                          # Official Google YouTube Data & Analytics API Python dependencies
    └── yt_cli.py                                 # Production YouTube CLI (auth, channel, videos, playlists, analytics)
```
