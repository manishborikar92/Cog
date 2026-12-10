r"""publish.py: stage 9 helper. Builds the approval packet and the upload plan from 09_publish/metadata.json,
converts the IST slot to UTC, dry-runs the upload, and (only after the final_approval gate) uploads, verifies
and registers the video.

    cog-publish plan <episode_id> [--at "2026-12-20 18:30"]   # packet + plan
    cog-publish dry-run <episode_id> [--at ...]               # no API write
    cog-publish upload <episode_id> --yes                     # PUBLIC ACTION
    cog-publish verify <episode_id>                           # read-only: still scheduled, or public on time?

Times without a zone are IST (Asia/Kolkata, UTC+05:30); YouTube gets UTC (docs/strategy/channel.md).
Scheduling uses YouTube's own scheduled publishing: the upload carries privacyStatus=private plus status.publishAt,
and YouTube itself switches the video to public at that moment. Nothing is ever uploaded public directly, and a
slot in the past is refused (YouTube would publish it at once). The custom thumbnail (mandatory,
docs/standards/thumbnail-standard.md) is applied after the upload is saved and registered, so a thumbnail
failure can never leave an unregistered upload behind.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from cogandcode.core.db import connect
from cogandcode.core.episodes import cog_cmd
from cogandcode.core.paths import repo_root

ROOT = repo_root()
PY = sys.executable
COG = cog_cmd()
YT = [PY, "-m", "cogandcode.cli.yt"]
IST = dt.timezone(dt.timedelta(hours=5, minutes=30), "IST")
DEFAULT_SLOT = "18:00"              # proposed when neither the prompt nor metadata.json names a time
TITLE_MAX, TAGS_MAX, DESC_MAX = 55, 500, 5000
# children print UTF-8 whatever the console code page is (a description with an ellipsis or emoji broke cp1252)
CHILD_ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}


class PublishError(Exception):
    pass


def ist_to_utc(text: str) -> str:
    """'2026-12-20 18:30' (IST) or any ISO time with an offset -> '2026-12-20T13:00:00Z'."""
    s = text.strip().replace(" IST", "").replace("T", " ")
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        t = dt.datetime.fromisoformat(s)
    except ValueError as exc:
        raise PublishError(f"cannot read the time '{text}'; use 'YYYY-MM-DD HH:MM' (IST)") from exc
    if t.tzinfo is None:
        t = t.replace(tzinfo=IST)
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def cog_json(*args: str) -> dict | list:
    p = subprocess.run([*COG, "--json", *args], capture_output=True, text=True, encoding="utf-8", cwd=ROOT, env=CHILD_ENV)
    if p.returncode:
        raise PublishError(f"cog {' '.join(args)} failed: {p.stderr.strip()[:300]}")
    return json.loads(p.stdout)


def next_free_slot(now: dt.datetime | None = None) -> str:
    """The next day (IST) at DEFAULT_SLOT with no scheduled or published Short, as 'YYYY-MM-DD HH:MM'."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT publish_at FROM videos WHERE publish_at IS NOT NULL")
        taken = {r["publish_at"].astimezone(IST).date() for r in cur.fetchall()}
    day = (now or dt.datetime.now(IST)).astimezone(IST).date() + dt.timedelta(days=1)
    while day in taken:
        day += dt.timedelta(days=1)
    return f"{day.isoformat()} {DEFAULT_SLOT}"


def validate_metadata(md: dict, d: Path) -> list[str]:
    e = []
    t = md.get("title", "")
    if not t or len(t) > TITLE_MAX:
        e.append(f"title must be 1-{TITLE_MAX} characters (got {len(t)})")
    if "#" in t:
        e.append("title must not contain hashtags")
    if md.get("made_for_kids") is not False:
        e.append("made_for_kids must be false")
    if not isinstance(md.get("synthetic_media"), bool):
        e.append("synthetic_media must be true or false (see docs/standards/metadata.md)")
    desc = md.get("description", "")
    if not desc.strip():
        e.append("description is empty")
    tags = md.get("hashtags", [])
    if not 1 <= len(tags) <= 3 or any(not re.fullmatch(r"#[A-Za-z0-9_]+", h) for h in tags):
        e.append("hashtags: 1-3 entries like '#Shorts'")
    if len(full_description(md)) > DESC_MAX:
        e.append(f"description with hashtags exceeds {DESC_MAX} characters")
    if len(",".join(md.get("tags", []))) > TAGS_MAX:
        e.append(f"tags exceed {TAGS_MAX} characters in total")
    for key in ("captions",):
        if md.get(key) and not (d / md[key]).exists():
            e.append(f"{key} file {md[key]} not found")
    thumb = md.get("thumbnail")
    if not thumb:
        e.append("thumbnail missing: set \"thumbnail\": \"07_thumbnail/thumbnail.jpg\" (mandatory, stage 7)")
    elif not (d / thumb).exists():
        e.append(f"thumbnail file {thumb} not found (cog-thumb build)")
    else:
        rep = d / "07_thumbnail" / "thumbnail_report.json"
        if not rep.exists() or json.loads(rep.read_text(encoding="utf-8")).get("verdict") != "pass":
            e.append("thumbnail has no passing report (cog-thumb check)")
        spec_p = d / "07_thumbnail" / "thumbnail.json"
        if spec_p.exists():
            spec = json.loads(spec_p.read_text(encoding="utf-8"))
            pick = next((v for v in spec.get("designs", []) if v.get("name") == spec.get("pick")), {})
            norm = lambda x: " ".join(re.sub(r"[^a-z0-9 ]", " ", x.lower()).split())
            head = norm(" ".join(pick.get("headline", [])))
            if head and head in norm(md.get("title", "")):
                e.append(f"the title repeats the thumbnail text ('{head}'); make them complement each other")
    if not (d / "render" / "final.mp4").exists():
        e.append("render/final.mp4 not found (stage 8, QA, makes it)")
    return e


def full_description(md: dict) -> str:
    return md.get("description", "").rstrip() + ("\n\n" + " ".join(md.get("hashtags", [])) if md.get("hashtags") else "")


def build_plan(eid: str, at: str | None = None) -> dict:
    st = cog_json("episode", "status", eid)
    ep = st["episode"]
    d = ROOT / ep["folder_path"]
    mdp = d / "09_publish" / "metadata.json"
    if not mdp.exists():
        raise PublishError(f"{mdp.relative_to(ROOT)} not found; write it first (docs/standards/metadata.md)")
    md = json.loads(mdp.read_text(encoding="utf-8"))
    errors = validate_metadata(md, d)
    slot_ist = at or md.get("publish_at_ist") or next_free_slot()
    utc = ist_to_utc(slot_ist)
    if dt.datetime.fromisoformat(utc.replace("Z", "+00:00")) <= dt.datetime.now(dt.timezone.utc):
        errors.append(f"the slot {slot_ist} IST ({utc}) is in the past")
    (d / "09_publish").mkdir(exist_ok=True)
    desc_file = d / "09_publish" / "description.txt"
    desc_file.write_text(full_description(md), encoding="utf-8", newline="\n")
    cmd = ["videos", "upload", "--file", str(d / "render" / "final.mp4"), "--title", md.get("title", ""),
           "--description-file", str(desc_file), "--category", str(md.get("category_id", "28")),
           "--language", md.get("language", "en-US"), "--privacy", "private", "--publish-at", utc,
           "--no-made-for-kids", "--synthetic-media" if md.get("synthetic_media") else "--no-synthetic-media",
           "--notify-subscribers" if md.get("notify_subscribers", True) else "--no-notify-subscribers"]
    if md.get("tags"):
        cmd += ["--tags", ",".join(md["tags"])]
    if md.get("captions"):
        cmd += ["--captions", str(d / md["captions"]), "--caption-lang", md.get("caption_lang", "en"),
                "--caption-name", "English"]
    if md.get("playlist_id"):
        cmd += ["--playlist", md["playlist_id"]]
    plan = {"episode": eid, "slot_ist": slot_ist, "publish_at_utc": utc, "privacy": "private",
            "goes_public_at_utc": utc, "errors": errors,
            "cog_yt": cmd, "title": md.get("title"), "synthetic_media": md.get("synthetic_media"),
            "thumbnail": str(d / md["thumbnail"]) if md.get("thumbnail") else None,
            "final": str((d / "render" / "final.mp4").relative_to(ROOT))}
    (d / "09_publish" / "upload_plan.json").write_text(json.dumps(plan, indent=1), encoding="utf-8", newline="\n")
    (d / "09_publish" / "approval_packet.md").write_text(packet(ep, st, md, plan), encoding="utf-8", newline="\n")
    return plan


def packet(ep: dict, st: dict, md: dict, plan: dict) -> str:
    gates = {g["gate"]: g["status"] for g in st.get("gates", [])}
    return f"""# Approval packet: {ep['id']}

| | |
| --- | --- |
| Topic | {(st.get('topic') or {}).get('title', '')} (pillar {ep.get('pillar')}) |
| Delivery file | `{plan['final']}` |
| Title | {md.get('title', '')} ({len(md.get('title', ''))}/{TITLE_MAX}) |
| Schedule | **Goes public automatically at {plan['slot_ist']} IST** = `{plan['publish_at_utc']}` UTC (YouTube scheduled publishing: private until then) |
| Thumbnail | `{md.get('thumbnail') or 'MISSING'}` (custom, applied after upload) |
| Made for kids | no |
| Altered or synthetic content | {'yes' if md.get('synthetic_media') else 'no'} |
| Captions | `{md.get('captions') or 'none'}` |
| Gates | {', '.join(f'{k} {v}' for k, v in gates.items())} |

## Description

{full_description(md)}

## Tags

{', '.join(md.get('tags', [])) or 'none'}

## Problems

{chr(10).join('- ' + x for x in plan['errors']) or 'none'}

Approve in chat to upload. On approval: `cog gate pass {ep['id']} final_approval --by user`, then
`cog-publish upload {ep['id']} --yes`.
"""


def yt(args: list[str]) -> dict:
    p = subprocess.run([*YT, "--json", *args], capture_output=True, text=True, encoding="utf-8", cwd=ROOT, env=CHILD_ENV)
    if p.returncode:
        raise PublishError(f"cog-yt {' '.join(args[:2])} failed: {(p.stderr or p.stdout).strip()[:400]}")
    return json.loads(p.stdout)


def dry_run(eid: str, at: str | None = None) -> dict:
    plan = build_plan(eid, at)
    if plan["errors"]:
        return {"ok": False, "plan": plan}
    preview = yt(plan["cog_yt"] + ["--dry-run"])
    status = preview["body"]["status"]
    ok = (preview.get("dry_run") is True and status.get("publishAt") == plan["publish_at_utc"]
          and status.get("privacyStatus") == "private" and status.get("selfDeclaredMadeForKids") is False)
    if plan.get("thumbnail"):
        thumb = yt(["videos", "thumbnail", "DRYRUN", "--file", plan["thumbnail"], "--dry-run"])
        ok = ok and thumb.get("dry_run") is True
    return {"ok": ok, "plan": plan, "preview": preview}


def upload(eid: str) -> dict:
    st = cog_json("episode", "status", eid)
    gate = {g["gate"]: g["status"] for g in st.get("gates", [])}.get("final_approval")
    if gate != "passed":
        raise PublishError("final_approval has not passed; the owner must approve the packet in chat first")
    plan = build_plan(eid)
    if plan["errors"]:
        raise PublishError("metadata problems: " + "; ".join(plan["errors"]))
    receipt = yt(plan["cog_yt"])
    d = ROOT / st["episode"]["folder_path"]
    (d / "09_publish" / "upload_receipt.json").write_text(json.dumps(receipt, indent=1), encoding="utf-8", newline="\n")
    vid = receipt.get("id") or receipt.get("video_id")
    got = yt(["videos", "get", vid])
    if got.get("privacy") != "private" or (got.get("publish_at") or "").replace(".000", "") != plan["publish_at_utc"]:
        raise PublishError(f"verification failed: uploaded {vid} shows privacy {got.get('privacy')} at {got.get('publish_at')}")
    cog_json("video", "add", eid, "--youtube-id", vid, "--title", plan["title"], "--privacy", "private",
             "--publish-at", plan["publish_at_utc"], "--receipt", str(d / "09_publish" / "upload_receipt.json"))
    # the thumbnail goes on only now: the upload is saved, verified and registered, so a failure here is reported
    # with the one retry command and never repeats the upload
    thumb = {"thumbnail_set": False}
    try:
        yt(["videos", "thumbnail", vid, "--file", plan["thumbnail"], "--processing-timeout", "900"])
        thumb = {"thumbnail_set": True, "file": plan["thumbnail"]}
    except PublishError as exc:
        thumb = {"thumbnail_set": False, "error": str(exc)[:400],
                 "retry": f".venv\\Scripts\\cog-yt.exe videos thumbnail {vid} --file {plan['thumbnail']}"}
    (d / "09_publish" / "thumbnail_receipt.json").write_text(json.dumps(thumb, indent=1), encoding="utf-8", newline="\n")
    return {"video_id": vid, "publish_at_utc": plan["publish_at_utc"], "verified": True, **thumb}


def verify(eid: str) -> dict:
    """Read-only check of a scheduled upload: before publishAt it must still be private with the same publishAt;
    after it (plus a 10 min grace) YouTube must have made it public."""
    st = cog_json("episode", "status", eid)
    d = ROOT / st["episode"]["folder_path"]
    rp = d / "09_publish" / "upload_receipt.json"
    if not rp.exists():
        raise PublishError("no upload_receipt.json: nothing was uploaded for this episode")
    receipt = json.loads(rp.read_text(encoding="utf-8"))
    vid = receipt.get("id") or receipt.get("video_id")
    plan = json.loads((d / "09_publish" / "upload_plan.json").read_text(encoding="utf-8"))
    at = dt.datetime.fromisoformat(plan["publish_at_utc"].replace("Z", "+00:00"))
    now = dt.datetime.now(dt.timezone.utc)
    got = yt(["videos", "get", vid])
    if now < at:
        ok = got.get("privacy") == "private" and (got.get("publish_at") or "").replace(".000", "") == plan["publish_at_utc"]
        state = "scheduled" if ok else "schedule changed"
    elif now < at + dt.timedelta(minutes=10):
        ok, state = True, "in the publish window (check again after 10 minutes)"
    else:
        ok = got.get("privacy") == "public"
        state = "public" if ok else f"NOT public ({got.get('privacy')}) after its publishAt"
    return {"ok": ok, "video_id": vid, "state": state, "privacy": got.get("privacy"),
            "publish_at_utc": plan["publish_at_utc"], "shorts_url": f"https://youtube.com/shorts/{vid}"}


def main() -> int:
    ap = argparse.ArgumentParser(description="Stage 9 publishing helper")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "dry-run", "upload", "verify"):
        p = sub.add_parser(name)
        p.add_argument("episode")
        if name in ("plan", "dry-run"):
            p.add_argument("--at", help="slot, 'YYYY-MM-DD HH:MM' in IST (or ISO with an offset)")
        elif name == "upload":
            p.add_argument("--yes", action="store_true", help="required: this is a public action")
        p.add_argument("--json", action="store_true")
    args = ap.parse_args()
    try:
        if args.cmd == "plan":
            r = build_plan(args.episode, args.at)
            ok = not r["errors"]
            msg = f"plan: goes public at {r['slot_ist']} IST -> {r['publish_at_utc']} UTC (private until then)" + ("" if ok else "\n  - " + "\n  - ".join(r["errors"]))
        elif args.cmd == "dry-run":
            r = dry_run(args.episode, args.at)
            ok = r["ok"]
            msg = (f"dry run: {'PASS' if ok else 'FAIL'}; {r['plan']['slot_ist']} IST -> {r['plan']['publish_at_utc']} UTC, "
                   f"private until then, thumbnail checked, no API write" + ("" if not r["plan"]["errors"] else "\n  - " + "\n  - ".join(r["plan"]["errors"])))
        elif args.cmd == "verify":
            r = verify(args.episode)
            ok, msg = r["ok"], f"verify {r['video_id']}: {r['state']} (publishAt {r['publish_at_utc']})"
        else:
            if not args.yes:
                raise PublishError("upload is a public action: pass --yes after the owner approved the packet")
            r = upload(args.episode)
            ok = True
            msg = (f"uploaded {r['video_id']}: scheduled, goes public at {r['publish_at_utc']} UTC; verified and registered; "
                   + ("thumbnail applied" if r.get("thumbnail_set") else f"THUMBNAIL NOT APPLIED: {r.get('error')} -> retry once: {r.get('retry')}"))
    except PublishError as exc:
        print(f"publish: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(r, indent=1) if args.json else msg)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
