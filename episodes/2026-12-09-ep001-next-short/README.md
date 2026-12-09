# 2026-12-09-ep001-next-short

Episode folder (creative files only). State lives in PostgreSQL: `cog episode status 2026-12-09-ep001-next-short`.

| Folder | Stage | Contract (checked by `cog validate {id} <stage>`) |
| --- | --- | --- |
| 01_analysis/ | 1 Channel analysis | channel_brief.md |
| 02_pillar/ | 2 Pillar | pillar_decision.md; pillar set in DB |
| 03_research/ | 3 Research | topic_candidates.md, research_dossier.md; topic + claims with sources in DB; topic_pick gate |
| 04_script/ | 4 Story & script | story.md, script.md, storyboard.json; script_lock gate (hash) |
| 05_audio/ | 5 Audio (Claude only) | mix/mix.wav, voice/voice_timeline.json + captions.srt (unless wordless); assets in DB |
| 06_animation/ | 6 Animation & VFX (Claude only) | style_brief.md, scenes/index.html, render/draft.mp4; episode_visuals in DB |
| 07_thumbnail/ | 7 Thumbnail (Claude or Antigravity) | brief.md, concepts.md, 3+ designs, thumbnail.jpg; passing checks and design review; asset in DB |
| 08_qa/ | 8 QA (Claude only, fresh context) | qa_report.md, checks.json; passing qa_run in DB |
| 09_publish/ | 9 Publishing | metadata.json; final_approval gate; video row (unless "don't publish") |
| render/ | outputs (gitignored) | draft.mp4, picture.mp4, final.mp4 |
