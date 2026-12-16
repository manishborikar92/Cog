# Metadata and publishing standard (Stage 5 prep & Stage 6 upload)

**Status:** binding. During Stage 5, Antigravity writes `06_publish/metadata.json` (`publisher` skill), and `cog-publish` (`src/cogandcode/cli/publish.py`) turns it into the Stage 5 approval packet and Stage 6 scheduled upload.
**Related:** [channel strategy](../strategy/channel.md) · [cog-yt reference](../reference/yt-cli.md) · [QA standard](qa-standard.md)

## `06_publish/metadata.json`

```json
{
  "title": "Why the pump clicks off by itself",
  "description": "A tiny tube inside the nozzle does all the thinking.\n\nSources:\n- …",
  "hashtags": ["#Shorts", "#engineering"],
  "tags": ["gas pump", "venturi", "how it works"],
  "category_id": "28",
  "language": "en-US",
  "made_for_kids": false,
  "synthetic_media": false,
  "publish_at_ist": "2026-12-20 18:00",
  "captions": "03_audio/voice/captions.srt",
  "thumbnail": "04_thumbnail/thumbnail.jpg",
  "caption_lang": "en",
  "notify_subscribers": true,
  "playlist_id": null
}
```

| Field | Rule |
| --- | --- |
| `title` | 1–55 characters, no hashtags. It states the mystery or the payoff in plain words, with no clickbait the video doesn't deliver. It doesn't repeat the first caption word for word. |
| `description` | The first line is a one-sentence hook. Then a short summary (2–3 lines), then a `Sources:` list taken from the episode's claims (`cog claim list <id>`). No links to stock or AI tools. |
| `hashtags` | 1–3 tags, `#Shorts` first. They are appended to the description. |
| `tags` | Search phrases, 500 characters or fewer in total |
| `category_id` | `28` (Science & Technology) unless the topic is clearly another category |
| `language` | `en-US`. Narration, titles, descriptions and captions use neutral global English. |
| `made_for_kids` | Always `false` |
| `synthetic_media` | YouTube's "altered or synthetic content" flag. See the next section. |
| `thumbnail` | **Required.** `04_thumbnail/thumbnail.jpg`, made and checked by the [thumbnail standard](thumbnail-standard.md). `cog-publish` refuses a missing file or one without a passing `thumbnail_report.json`. |
| `publish_at_ist` | The slot in IST (`YYYY-MM-DD HH:MM`). A time in the prompt wins. Without one, `cog-publish` proposes the next day with no scheduled Short at **18:00 IST**, and the owner confirms or changes it in the approval packet. |
| `captions` | The clean English `captions.srt` from the cast run, uploaded with the video. Wordless pieces may omit it. |

`cog validate <id> 6` re-checks the title, hashtags, `made_for_kids`, `synthetic_media`, `final_approval`, `thumbnail_report.json`, and the `videos` row. `cog-publish` also verifies description, tags, captions (`03_audio/voice/captions.srt`), and `render/final.mp4`.

## The synthetic-media flag

YouTube requires the disclosure for **realistic** synthetic or altered content: a real person's cloned voice, altered real footage, or realistic invented events.

Every Cog & Code Short is clearly animated in code, and the narration is a licensed ElevenLabs library voice that is not presented as, and does not imitate, any specific real person. So the default is **`false`**.

Set it to **`true`** if a Short ever includes:

- a realistic depiction someone could mistake for real footage;
- a voice resembling a real person;
- AI music as a focus. This should never happen, because music is procedural.

The approval packet shows the flag, so the owner decides. Disclosure does not reduce reach.

## Time zone and scheduling

- Times without a zone are **IST (Asia/Kolkata, UTC+05:30)**. YouTube receives UTC: `18:00 IST` = `12:30Z` the same day, and `02:00 IST` = `20:30Z` the previous day.
- Scheduling **is YouTube scheduled publishing**: every upload is **private with `status.publishAt`**, and YouTube itself switches it to **public automatically** at that moment. This is the only way the channel publishes. Nothing is ever uploaded public directly.
- A slot in the past is refused, because YouTube would publish it immediately. `publishAt` is accepted only while the video is private and has never been published.
- After the slot, `cog-publish verify <id>` (read-only) confirms the video really went public. Before the slot it confirms the video is still private with the same `publishAt`.
- Cadence: one Short per day, with a buffer of 1–2 finished Shorts.

## Flow and the approval gate

1. During Stage 5, write `metadata.json`, then run `.venv\Scripts\cog-publish.exe plan <id>`. This writes `06_publish/approval_packet.md`, `upload_plan.json` and `description.txt`, and lists any problems.
2. Run `cog-publish dry-run <id>`. It runs `cog-yt videos upload --dry-run` and checks that the payload is private, carries the UTC `publishAt` (so it goes public at the slot) and is not made for kids. It also validates the thumbnail file with `cog-yt videos thumbnail --dry-run`. It makes **no API write**. `tests/unit/test_publish_dry_run.py` proves the conversion and the no-write guarantee.
3. **Gate (public): `final_approval`.**
   - In **pause** mode, show the packet and wait for the owner's clear yes in chat. Then run `cog gate pass <id> final_approval --by user`.
   - In **no-review** mode, the producer passes it after Stage 5 passes cleanly.
   - An episode with the option `"publish": "none"` skips YouTube upload cleanly.
4. On Stage 6 (`cog stage start <id> 6`), run `cog-publish upload <id> --yes` once. It refuses unless `final_approval` has passed. It uploads (with captions), saves `06_publish/upload_receipt.json`, verifies the video with `cog-yt videos get`, registers it with `cog video add` (setting the `+7 d` Stage 7 retro schedule), and applies the custom thumbnail (`06_publish/thumbnail_receipt.json`). A thumbnail failure never repeats the upload.
5. Run `cog stage finish <id> 6`.
6. After the slot, run `cog-publish verify <id>`. The retro runs it too, and a Short that did not go public is reported to the owner at once.
