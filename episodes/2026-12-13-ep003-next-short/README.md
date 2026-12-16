# 2026-12-13-ep003-next-short

Episode folder (creative files only). State lives in PostgreSQL: `cog episode status 2026-12-13-ep003-next-short`. The stage table is in AGENTS.md.

| Folder | Stage | Contract (checked by `cog validate 2026-12-13-ep003-next-short <stage>`) |
| --- | --- | --- |
| 01_analysis/ | 1 analysis | channel_brief.md (automatic: cog-conductor start) |
| 02_pillar/ | 2 pillar | pillar_decision.md; pillar set in DB (automatic: cog-conductor start) |
| 03_research/ | 3 research | topic_candidates.md, research_dossier.md; topic + claims with sources in DB; topic_pick gate |
| 04_script/ | 4 script | story.md, script.md, storyboard.json, direction.md; plus 4b scene_plan.json (plan_check PASS) and 4c 04b_animatic/animatic.mp4 + motion.json (motion gate PASS) + frame_review.json; script_lock gate (hash) |
| 05_audio/ | 5 audio | mix/mix.wav, voice/voice_timeline.json + captions.srt (unless wordless); assets in DB (Claude only) |
| 06_animation/ | 6 animation | shot_plan.md, scenes/index.html, render/draft.mp4; episode_visuals in DB (Claude only) |
| 07_thumbnail/ | 7 thumbnail | brief.md, concepts.md, 3+ designs, thumbnail.jpg; passing checks and design review; asset in DB |
| 08_qa/ | 8 qa | qa_report.md, checks.json; passing qa_run in DB (Claude only, fresh context) |
| 09_publish/ | 9 publish | metadata.json; final_approval gate; video row (unless no upload) |
| render/ | outputs (gitignored) | draft.mp4, picture.mp4, final.mp4 |
