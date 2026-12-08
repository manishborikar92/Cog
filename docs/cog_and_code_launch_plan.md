# Cog & Code (`@cogandcode`) — YouTube Shorts Channel Launch Plan

**Status:** Execution Playbook (Channel Name Officially Selected)  
**Date:** December 7, 2026  
**Niche & Scope:** Hidden Mechanics & Clever Systems — Global English, 100% code-rendered YouTube Shorts (HyperFrames / Remotion + GSAP / SVG / Canvas / Three.js + ElevenLabs TTS)  
**Related Docs:** `docs/youtube_shorts_programmatic_strategy.md` (Niche, YPP 2027 & Tech Blueprint) | `docs/youtube_shorts_channel_launch_strategy.md` (Channel Audit & Naming Rationale)

Execute the phases below **in exact order**. Every step is mandatory to take **Cog & Code** from zero to a fully configured, YPP-ready, live YouTube Shorts channel.

## Phase 1: Account Security & Brand Account Creation

1. **Secure the Managing Google Account**
   - Turn on **2-Step Verification (2FA)** on the Google Account that will own the channel (`myaccount.google.com/security`). This is a hard prerequisite for YouTube Partner Program (YPP) eligibility ([YouTube YPP Eligibility](https://support.google.com/youtube/answer/72851?hl=en)).
2. **Create `Cog & Code` as a Dedicated Brand Account**
   - On desktop, sign in to YouTube → click your profile picture → **Settings** → **Account** → **Add or manage channel(s)** → **Create a channel** ([Create a YouTube Channel](https://support.google.com/youtube/answer/1646861?hl=en)).
   - Enter Name: **`Cog & Code`** and Handle: **`@cogandcode`** → click **Create channel**.
   - Confirm `@sutradharchronicles` remains completely separate and untouched on its own channel entry.
3. **Lock External Brand Assets (Immediate)**
   - Register `cogandcode.com` at a domain registrar (e.g., Cloudflare Registrar or Namecheap) if available, and set up a dedicated business contact email (e.g., `hello@cogandcode.com` or a clean Gmail alias) for YouTube's public contact field and future sponsors.

## Phase 2: Channel Branding & Customization

Generate all brand visuals programmatically (clean SVG exported to PNG) so the channel identity matches your code-rendered video aesthetic. Upload under **YouTube Studio → Customization → Profile**.

| Asset / Field | Exact 2026 Specification | Action for Cog & Code |
| :--- | :--- | :--- |
| **Profile Picture** | Square/round PNG or JPG, max 15 MB, renders at 98×98 px ([YouTube Branding Specs](https://support.google.com/youtube/answer/10456525?hl=en&co=GENIE.Platform%3DAndroid)). | Export at **800×800 px** PNG: minimalist high-contrast geometric mark (interlocking gear tooth + `< >` angle brackets) centered on a solid dark background (`#0B0F17`) so it reads crisply at 40×40 px on mobile Shorts. |
| **Channel Banner** | **2560×1440 px** (16:9, max 6 MB; min 2048×1152 px). Keep all text/logos inside the centered safe area (**1235×338 px** at min resolution / ~**1546×423 px** at 2560×1440 px); no outer borders ([YouTube Branding Specs](https://support.google.com/youtube/answer/10456525?hl=en&co=GENIE.Platform%3DAndroid)). | Clean dark-blueprint grid background with centered wordmark **`COG & CODE`** and one-line tagline: **`Hidden Mechanics. Clever Systems. Animated in Code.`** |
| **Name & Handle** | Display Name + `@handle` (editable max twice per 14 days). | Verify Name = **`Cog & Code`** and Handle = **`@cogandcode`**. |
| **Channel Description** | First ~120 characters appear in search and channel header previews. | Paste ready-to-use copy: *"How everyday machines, algorithms, apps, and physics actually work—told as fast, original code-rendered visual stories. From hidden mechanical tricks to clever software systems, every Short unpacks the logic hiding in plain sight."* |
| **Contact Info** | Public email shown on the About page for sponsors and Targeted Shorts Ads inquiries. | Add your dedicated business contact email (`hello@cogandcode.com` or dedicated alias). |

## Phase 3: Essential YouTube Studio & Monetization-Readiness Settings

Configure these settings in **YouTube Studio → Settings** *before* uploading your first Short.

1. **Unlock All Three Feature Eligibility Tiers** (`Settings → Channel → Feature eligibility`)
   - **Standard features:** Enabled automatically.
   - **Intermediate features:** Click **Verify phone number** and complete SMS/call verification (unlocks custom thumbnails and >15-min uploads) ([Feature Eligibility](https://support.google.com/youtube/answer/9891124?hl=en&co=GENIE.Platform%3DAndroid)).
   - **Advanced features:** Click **Access features** and complete **Valid ID** or **Video verification** immediately (typically approved within ~24 hours). Required to apply for YPP, pin comments, add clickable links, use higher daily upload limits, and link a Related Video to a Short ([Creator Feature Access](https://support.google.com/youtube/answer/9890437?hl=en)).
2. **Channel Basic & Advanced Settings** (`Settings → Channel`)
   - **Country of residence:** Select **India** (must match your legal/tax residence for AdSense; this does *not* restrict US/global Shorts distribution).
   - **Keywords:** Add focused English STEM/engineering terms: `hidden mechanics`, `how things work`, `engineering explained`, `clever systems`, `algorithms visualized`, `applied physics`, `ux tricks`, `programmatic animation`.
   - **Audience (Advanced settings):** Select **"No, set this channel as not made for kids."**
   - **Automatic captions:** Leave enabled as fallback, though you will upload clean `.srt` files per Short.
3. **Upload Defaults** (`Settings → Upload defaults`)
   - **Visibility:** Set default to **Unlisted** (allows QA review on mobile before switching to Public).
   - **Category (Advanced settings):** Set to **Science & Technology** (or **Education** per episode).
   - **Video language:** Set to **English (United States)** — critical semantic signal for global Tier-1 English discovery.
   - **Title and description language:** Set to **English (United States)**.
   - **Comments:** Set to **On** (Moderation: **Basic**).
4. **Monetization & AdSense Readiness Rules (Do Not Prematurely Link)**
   - **Do NOT** create a standalone Google AdSense account externally. Per official YouTube policy, create and link AdSense for YouTube **only inside YouTube Studio's Earn tab** once you reach YPP eligibility ([YouTube YPP Eligibility](https://support.google.com/youtube/answer/72851?hl=en)).
   - In **YouTube Studio → Earn**, click **Get notified** to track progress toward the **February 1, 2027** thresholds (**500 subs + 3M engaged Shorts views/90d** for early YPP; **1,000 subs + 20M engaged Shorts views/90d** for full ad share; **10M trailing 90-day engaged views** monthly Creator Pool gate) ([Changes to YPP](https://support.google.com/youtube/answer/12843009?hl=en)).

## Phase 4: Programmatic Render Specs & Pilot Content Preparation

Lock these technical defaults into your HyperFrames or Remotion + FFmpeg build pipeline before rendering Episode 1.

### 1. Mandatory Export & Safe-Zone Specifications

| Parameter | Exact Launch Setting | Source / Purpose |
| :--- | :--- | :--- |
| **Resolution & Aspect Ratio** | **1080×1920 px (9:16)**, square pixels, zero black bars/padding | Native mobile Shorts full-screen ([Video Resolution](https://support.google.com/youtube/answer/6375112?hl=en&co=GENIE.Platform%3DDesktop)). |
| **Frame Rate & Codec** | **60 fps**, **MP4** container (`-movflags +faststart`, no edit lists), **H.264** High Profile, `yuv420p` (4:2:0), **BT.709** color space, VBR **~12 Mbps**, closed GOP 30 (`-g 30`), 2 B-frames (`-bf 2`) | Official YouTube 1080p60 SDR encoding spec ([Recommended Encoding](https://support.google.com/youtube/answer/1722171?hl=en)). |
| **Audio Spec** | **AAC-LC**, Stereo, **48 kHz**, **384 kbps**, integrated loudness **-14 LUFS** (true peak ≤ **-1.0 dBTP**) | Crisp voiceover + SFX without YouTube loudness attenuation ([Recommended Encoding](https://support.google.com/youtube/answer/1722171?hl=en)). |
| **Shorts UI Safe Zone (1080×1920)** | Keep all critical diagrams, labels, and captions inside: **Top ≥ 200 px**, **Bottom ≥ 420 px**, **Right ≥ 140 px**, **Left ≥ 60 px**. Place kinetic captions centered between **y = 1100–1400 px**. | Prevents overlap with YouTube's search bar, right-hand icon stack, and bottom handle/title block ([Shorts Safe Zone 2026](https://filmscribe.ai/en/tools/youtube-shorts-safe-zone)). |
| **Duration Target** | **40–58 seconds** for launch batch (strictly <60s initially for tighter APV; zero copyrighted commercial music in any Short) | Optimizes for ≥100% APV and avoids global copyright blocks on >60s Shorts. |
| **Commercial TTS & Audio** | Paid **ElevenLabs Starter (\$6/mo) or Creator (\$22/mo)** plan (free tier has no commercial rights) + original/ElevenLabs SFX | Commercial YPP compliance; natural neutral US/UK English narration. |

### 2. Pilot Launch Batch & YPP Compliance Prep
1. **Initialize a Clean Git Repository (`cog-and-code-shorts`)**
   - Store each episode in its own folder (`episodes/ep01-.../`) containing `script.md`, scene source code (HTML/CSS/GSAP/Three.js or Remotion), audio stems, and `.srt` captions. This Git history serves as verifiable human creative-direction proof if YouTube ever requests a manual review under the **Inauthentic Content** policy ([Channel Monetization Policies](https://support.google.com/youtube/answer/1311392?hl=en)).
2. **Produce 6 Pilot Shorts Before Publishing Episode 1**
   - Build a balanced launch slate across your four pillars so the channel immediately looks cohesive and non-templated:
     - **2 Shorts — Pillar A (Hidden Everyday Engineering):** e.g., why gas pumps shut off without a sensor; how a mechanical watch ticks without batteries.
     - **2 Shorts — Pillar B (Apps, Games & Algorithms):** e.g., why progress bars lie to you; how noise-canceling headphones erase sound.
     - **1 Short — Pillar C ("What If" / Counterintuitive Physics/Math):** e.g., the probability paradox that breaks casinos.
     - **1 Short — Pillar D (Clever Loophole / System Hack):** e.g., the tiny design flaw or loophole that outsmarted a major system.
   - **Pre-Render Gate on Every Episode:**
     - Frame 1 (0.0s) opens with immediate visual motion + curiosity-gap hook (no intro card, no *"Welcome to Cog & Code"*).
     - Story is 100% understandable **on mute** via visual states and kinetic captions.
     - Final sentence loops seamlessly back into Frame 1.
     - Export clean English `.srt` subtitles alongside every `.mp4`.

## Phase 5: Publishing the First YouTube Shorts & Launch Verification

Skip "channel warm-up" routines (browsing/liking videos on the new account does not train creator upload distribution). Move directly to publishing once Advanced Features are approved and your 6 pilot Shorts are rendered.

### Step-by-Step Upload Workflow (Per Short)
1. **Upload on Desktop YouTube Studio** (`Create → Upload videos`) as **Unlisted** first.
2. **Title (≤ 55 characters):** Write a tight curiosity-gap title that fits on 1–2 lines without truncating (e.g., *"Why Gas Pumps Stop Without a Sensor"*). Do not stuff hashtags into the title.
3. **Description:** Write 2 concise sentences summarizing the mechanism/story in natural English keywords + **2–3 focused hashtags** at the end (`#engineering #howthingswork #shorts`).
4. **Captions (Subtitles):** In the **Subtitles** step, upload your episode's clean English **`.srt`** file (gives YouTube exact text indexing even when kinetic captions are burned into the video).
5. **Altered or Synthetic Content Setting** (`Details → Show more → Altered content`):
   - Select **No** for purely animated, non-realistic code-rendered visuals with an original non-impersonating narrator voice.
   - Select **Yes** only if an episode depicts realistic synthetic scenes, alters real-world footage/events, or clones a real person's voice ([Disclosing GenAI Content](https://support.google.com/youtube/answer/14328491?hl=en&co=GENIE.Platform%3DDesktop)).
6. **Verify Language & Category:** Confirm Video Language = **English (United States)** and Category = **Science & Technology** (inherited from Upload Defaults).
7. **Select Shorts Thumbnail Frame (Mobile QA):** Open the **YouTube Studio mobile app** → **Content** → select the Unlisted Short → tap **Edit** → **Edit thumbnail** → scrub to your cleanest, highest-contrast visual frame (or Frame 1) and save ([Custom Shorts Thumbnails](https://support.google.com/youtube/answer/72431?hl=en&co=GENIE.Platform%3DAndroid)).
8. **Final Mobile Check & Publish:** Watch the Unlisted Short once on a smartphone to verify zero UI-overlap on captions/diagrams and clean audio loudness, then switch visibility to **Public** (or **Schedule**).

### Launch Publishing Cadence & First-14-Day Telemetry Check
- **Cadence:** Publish **Episode 1 immediately**, then maintain **3–4 Shorts/week** (e.g., Mon / Wed / Fri / Sun) using your 6-episode buffer while rendering Batch 2.
- **Do NOT share links with local friends/family** for initial views—this injects non-target domestic seed signals and distorts early Tier-1 English discovery.
- **Mandatory 48-Hour Studio Check (Per Short):** Audit only four metrics in **YouTube Studio → Analytics**:
  1. **Stayed to Watch vs. Swiped Away** (Target: **≥ 70%**; if lower, rework Frame 1 visual motion and first 2 seconds of hook).
  2. **Average Percentage Viewed (APV)** (Target: **≥ 100%**; if lower, tighten mid-video pacing and loop cut).
  3. **Engaged Views** (not public views — the only metric that counts toward the 20M/90d YPP bar).
  4. **Top Geographies** (Target: rising **US / UK / CA / AU / EU** share; verify English captions and titles are clean if India share exceeds 70% across multiple uploads).
