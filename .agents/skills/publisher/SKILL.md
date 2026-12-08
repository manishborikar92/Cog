---
name: publisher
description: "Stage 8 of a Cog & Code Short: writes metadata, presents the approval packet, uploads private with a UTC schedule through yt_cli.py, verifies and registers the video. Use when an episode is at stage 8."
---

# Publisher (stage 8)

**Runner:** Claude Code or Antigravity.

**Reads:**
- `04_script/script.md` and `story.md`, plus the claims (`cog claim list <id>`);
- `07_qa/qa_report.md`;
- the [metadata standard](../../../docs/standards/metadata.md), the [channel strategy](../../../docs/strategy/channel.md) and the [yt_cli reference](../../../docs/reference/yt-cli.md).

**Writes:** `08_publish/` only, and the database only through `cog`.

`cog` means `.venv\Scripts\python.exe scripts\cog.py`. `pub` means `.venv\Scripts\python.exe scripts\publish.py`.

Read `AGENTS.md` first; its hard rules apply. **Uploading is a public action.** It happens only after the `final_approval` gate has passed, and always as **private with a `publishAt` schedule**, never public directly. If the episode has the option `"publish": "none"`, stop after step 3.

## Steps

1. `cog stage start <id> 8 --runner <claude|antigravity>`. The latest QA round must be `pass`.
2. **Write `08_publish/metadata.json`** to the metadata standard:
   - **Title:** 55 characters or fewer, with no hashtags.
   - **Description:** a hook line, a short summary and a `Sources:` list from the claims.
   - **Hashtags:** 1–3, `#Shorts` first.
   - **Tags.**
   - **Flags:** `made_for_kids: false`, and `synthetic_media` as the standard explains (default `false`).
   - **Captions** path.
   - **`publish_at_ist`:** taken from the prompt (`run_plan.json` → `options.publish_at`), written as an exact `YYYY-MM-DD HH:MM` in IST. Resolve relative phrases ("tomorrow 6 pm", "Friday 18:30") against today's date in IST, and state the result in the approval packet. If the prompt gives no time, leave it out and let `pub plan` propose the next free day at 18:00 IST.
3. **Plan and dry run:**
   - `pub plan <id>`, then `pub dry-run <id>`. Fix every problem they list.
   - The dry run must show `private`, the UTC `publishAt` and no API write.
4. **Gate (public): `final_approval`.**
   - **Pause mode:** show the owner `08_publish/approval_packet.md` (title, schedule in IST and UTC, flags, description, tags) and the path to `render/final.mp4`, then wait for a clear yes in chat. On the yes, run `cog gate pass <id> final_approval --by user`. Any change they ask for goes back to step 2.
   - **No-review mode:** the Conductor passes the gate after a clean QA round.
5. **Upload:** `pub upload <id> --yes`. It:
   - refuses unless the gate has passed;
   - uploads with captions;
   - saves `08_publish/upload_receipt.json`;
   - verifies the video (private, with the right `publishAt`);
   - registers it with `cog video add`, which sets the retro due times.

   Run it **once**. If it fails, report the error; never loop retries.
6. `cog stage finish <id> 8`. It validates the metadata, the gate and the `videos` row.
7. Tell the owner the video id, its Shorts URL, the schedule in IST and when the 48 h retro is due.

## Done when

- `cog validate <id> 8` passes;
- the video is private and scheduled at the approved UTC time, and it is registered in `videos`.
