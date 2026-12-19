# Notes: 2026-12-19-ep004

- Run plan: stop_after 3 (audio), publish none. Owner asked: no animation, thumbnail, QA or render.
- Antigravity not available in this run; the producer (Claude) did research. topic_pick auto: topic 1, Bank of Vernal (85.9).
- Claims 1-8 recorded. Brick count hedged to the USPS Historian figure (~15,000, ~37 tons); retellings say 80,000.
- Story written; viewer cold read: pass (notes: B05 has many numbers; "narrow-gauge" is jargon; B02 a little flat). Not revised.
- Narration preflight: 993 characters, about 993 credits, 62-73 s estimate. Credits left at 2026-12-19 17:35 UTC: 29,109 of 30,010.
- Paused at script_lock (owner gate). Stage 2 is open; stage 3 not started; no ElevenLabs credits spent.
- config/narrator.json has no active narrator yet. "Viraj - Calm Devotional Narrator" (owner's Sutradhar default) is a Hindi voice;
  the channel is English-only, so the narrator choice waits on the owner.
- To resume: `cog gate pass 2026-12-19-ep004 script_lock --by user`, register the narrator with `cog voice add --role narrator ...`,
  `cog stage finish 2026-12-19-ep004 2`, then stage 3 per .agents/skills/audio-producer/SKILL.md.
