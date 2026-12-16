---
name: publisher
description: Stage 5 metadata/approval packet (Antigravity metadata + Producer packet) and Stage 6 single YouTube scheduled upload (Claude Producer after explicit owner final_approval).
---

# Publisher: Stage 5 Prep & Stage 6 Upload (`06_publish/`)

Follow `AGENTS.md`, `GEMINI.md`, and `docs/standards/metadata.md`. **Antigravity executes Stage 5 metadata generation only (`cog-agy turn <id> publisher`) and NEVER uploads, deletes, or updates YouTube state.**

## Part A — Metadata & Dry-Run Approval Packet (Stage 5)

1. **Antigravity (`cog-agy turn <id> publisher`):**
   Read `02_script/script.md`, `01_research/research_dossier.md`, `04_thumbnail/thumbnail.jpg`, and `05_qa/qa_report.md`. Verify every claim in `01_research/research_dossier.md` (`cog claim list <id>`).
   Write:
   - **`06_publish/metadata.json`**: concise punchy Short title (`<= 60` chars ideal, max `100`, honest to the story—never fabricated clickbait), high-signal description naming key primary sources accurately, clean discovery tags, category `Education` or `Science & Technology`, `madeForKids: false`.
   - **`06_publish/upload_plan.json`**: initial visibility `"private"`, planned IST `publishAt` slot, `"thumbnail": "04_thumbnail/thumbnail.jpg"`.
2. **Claude Producer (after `frame-reviewer` + `cog-qa` pass):**
   - Run dry-run packet generator:
     ```powershell
     .venv\Scripts\cog-publish.exe dry-run <id>
     ```
     Writes `06_publish/approval_packet.md`, `upload_plan.json`, and `description.txt`, verifying YouTube payload dry-run cleanly.
   - `.venv\Scripts\cog.exe validate <id> 5` and `.venv\Scripts\cog.exe stage finish <id> 5`.
   - Present **`06_publish/approval_packet.md`** cleanly to the owner for **Gate ★3 (`final_approval`)**.

## Part B — Single Scheduled Upload (Stage 6, Claude Producer Only)

Execute **ONLY AFTER** the owner explicitly approves Gate ★3 (`cog gate pass <id> final_approval`):
1. `.venv\Scripts\cog.exe stage start <id> 6`
2. If `publish=none`, record local completion cleanly (`cog stage finish <id> 6`) without touching YouTube.
3. Otherwise execute the **single** scheduled private upload (includes upload, caption track, `cog-yt videos get` verification, `cog video add` DB registration scheduling `+7 d` retro, and custom thumbnail set):
   ```powershell
   .venv\Scripts\cog-publish.exe upload <id> --yes
   ```
4. Optionally inspect upload state via `cog-publish verify <id>`.
5. `.venv\Scripts\cog.exe stage finish <id> 6`
