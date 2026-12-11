---
name: publisher
description: "Stage 9 of a Cog & Code Short: writes metadata, presents the approval packet, uploads with YouTube scheduled publishing (private until the slot, then public automatically) plus the custom thumbnail, verifies and registers the video. Use when an episode is at stage 9."
---

# Publisher (stage 9)

**Runner:** Antigravity writes the metadata and the approval packet (`cog-agy run <id> 9 --no-finish`); the producer checks them, runs the dry run, holds `final_approval` and makes the one upload. Antigravity never uploads.

**Reads:**
- `04_script/script.md` and `story.md`, plus the claims (`cog claim list <id>`);
- `08_qa/qa_report.md`;
- the [metadata standard](../../../docs/standards/metadata.md), the [channel strategy](../../../docs/strategy/channel.md) and the [cog-yt reference](../../../docs/reference/yt-cli.md).

**Writes:** `09_publish/` only, and the database only through `cog`.

`cog` means `.venv\Scripts\cog.exe`. `pub` means `.venv\Scripts\cog-publish.exe`.

Read `AGENTS.md` first; its hard rules apply. **Uploading is a public action.** It happens only after the `final_approval` gate has passed, and always with **YouTube scheduled publishing**: private with `publishAt`, so YouTube makes it public automatically at the approved time. It is never uploaded public directly. When the owner asks to schedule a Short, this is what "schedule" means. If the episode has the option `"publish": "none"`, stop after step 3.

## Steps

1. `cog stage start <id> 9 --runner <claude|antigravity>`. The latest QA round must be `pass`.
2. **Write `09_publish/metadata.json`** to the metadata standard:
   - **Title:** 55 characters or fewer, with no hashtags.
   - **Description:** a hook line, a short summary and a `Sources:` list from the claims.
   - **Hashtags:** 1–3, `#Shorts` first.
   - **Tags.**
   - **Flags:** `made_for_kids: false`, and `synthetic_media` as the standard explains (default `false`).
   - **Captions** path.
   - **`thumbnail`:** `07_thumbnail/thumbnail.jpg` (mandatory; it must have a passing report).
   - **`publish_at_ist`:** taken from the prompt (`run_plan.json` → `options.publish_at`), written as an exact `YYYY-MM-DD HH:MM` in IST. Resolve relative phrases ("tomorrow 6 pm", "Friday 18:30") against today's date in IST, and state the result in the approval packet. If the prompt gives no time, leave it out and let `pub plan` propose the next free day at 18:00 IST.
3. **Plan and dry run:**
   - `pub plan <id>`, then `pub dry-run <id>`. Fix every problem they list.
   - The dry run must show `private`, the UTC `publishAt`, a valid thumbnail and no API write.
   - `metadata.json` must name `"thumbnail": "07_thumbnail/thumbnail.jpg"` with a passing `thumbnail_report.json` ([thumbnail standard](../../../docs/standards/thumbnail-standard.md)).
4. **Gate (public): `final_approval`.**
   - **Pause mode:** show the owner `09_publish/approval_packet.md` (title, schedule in IST and UTC, flags, description, tags) and the path to `render/final.mp4`, then wait for a clear yes in chat. On the yes, run `cog gate pass <id> final_approval --by user`. Any change they ask for goes back to step 2.
   - **No-review mode:** the producer passes the gate after a clean QA round.
5. **Upload:** `pub upload <id> --yes`. It:
   - refuses unless the gate has passed;
   - uploads with captions;
   - saves `09_publish/upload_receipt.json`;
   - verifies the video (private, with the right `publishAt`);
   - only then applies the custom thumbnail (after processing) and writes `09_publish/thumbnail_receipt.json`. If the thumbnail fails, report it with the receipt's single retry command, and never re-upload;
   - registers it with `cog video add`, which sets the retro due times.

   Run it **once**. If it fails, report the error; never loop retries.
6. `cog stage finish <id> 9`. It validates the metadata, the gate and the `videos` row.
7. Tell the owner the video id, its Shorts URL, when it goes public (IST and UTC), whether the thumbnail was applied, and when the 48 h retro is due.
8. After the slot, run `pub verify <id>` (read-only). It must show `public`; anything else is reported to the owner at once.

## Done when

- `cog validate <id> 9` passes;
- the video is scheduled (private with `publishAt` at the approved UTC time, so it goes public automatically), carries its custom thumbnail, and is registered in `videos`.
