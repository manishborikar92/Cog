"""publish.py: packet preparation and single scheduled private YouTube upload.

    cog-publish plan    <episode_id> [--at "YYYY-MM-DD HH:MM"]  # packet + plan
    cog-publish dry-run <episode_id> [--at ...]                 # no API write
    cog-publish upload  <episode_id> --yes                      # PUBLIC ACTION (requires final_approval)
    cog-publish verify  <episode_id>                            # read-only check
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

from cogandcode.core.episodes import STAGES, THUMBNAIL_DIR, cog_cmd
from cogandcode.core.paths import repo_root
from cogandcode.core.store import load_catalog

ROOT = repo_root()
PY = sys.executable
COG = cog_cmd()
YT = [PY, "-m", "cogandcode.cli.yt"]
PUB_DIR = STAGES[6]  # "publish"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30), "IST")
DEFAULT_SLOT = "18:00"
TITLE_MAX, TAGS_MAX, DESC_MAX = 55, 500, 5000
CHILD_ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}


class PublishError(Exception):
    pass


def ist_to_utc(text: str) -> str:
    s = text.strip().replace(" IST", "").replace("T", " ")
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        t = dt.datetime.fromisoformat(s)
    except ValueError as exc:
        raise PublishError(f"cannot read time '{text}'; use 'YYYY-MM-DD HH:MM' (IST)") from exc
    if t.tzinfo is None:
        t = t.replace(tzinfo=IST)
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def cog_json(*args: str) -> dict | list:
    p = subprocess.run([*COG, "--json", *args], capture_output=True, text=True, encoding="utf-8", cwd=ROOT, env=CHILD_ENV)
    if p.returncode:
        raise PublishError(f"cog {' '.join(args)} failed: {p.stderr.strip()[:300]}")
    return json.loads(p.stdout)


def next_free_slot(now: dt.datetime | None = None) -> str:
    taken: set[dt.date] = set()
    for e in load_catalog(ROOT)["episodes"]:
        raw = e.get("publish_at")
        if not raw:
            continue
        try:
            ts = dt.datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        except ValueError:
            continue
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=dt.timezone.utc)
        taken.add(ts.astimezone(IST).date())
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
        e.append("synthetic_media must be true or false")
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
    if md.get("captions") and not (d / md["captions"]).exists():
        e.append(f"captions file {md['captions']} not found")
    thumb = md.get("thumbnail")
    if not thumb:
        e.append(f"thumbnail missing: set \"thumbnail\": \"{THUMBNAIL_DIR}/thumbnail.jpg\"")
    elif not (d / thumb).exists():
        e.append(f"thumbnail file {thumb} not found (cog-thumb build)")
    else:
        rep = d / THUMBNAIL_DIR / "thumbnail_report.json"
        if not rep.exists() or json.loads(rep.read_text(encoding="utf-8")).get("verdict") != "pass":
            e.append("thumbnail has no passing report (cog-thumb check)")
        spec_p = d / THUMBNAIL_DIR / "thumbnail.json"
        if spec_p.exists():
            spec = json.loads(spec_p.read_text(encoding="utf-8"))
            pick = next((v for v in spec.get("designs", []) if v.get("name") == spec.get("pick", "main")), {})
            norm = lambda x: " ".join(re.sub(r"[^a-z0-9 ]", " ", x.lower()).split())
            head = norm(" ".join(pick.get("headline", [])))
            if head and head in norm(md.get("title", "")):
                e.append(f"title repeats thumbnail text ('{head}'); make them complement each other")
    if not (d / "render" / "final.mp4").exists():
        e.append("render/final.mp4 not found (cog-finalize creates it)")
    return e


def full_description(md: dict) -> str:
    return md.get("description", "").rstrip() + ("\n\n" + " ".join(md.get("hashtags", [])) if md.get("hashtags") else "")


def build_plan(eid: str, at: str | None = None) -> dict:
    st = cog_json("episode", "status", eid)
    ep = st["episode"]
    d = ROOT / ep["folder_path"]
    mdp = d / PUB_DIR / "metadata.json"
    if not mdp.exists():
        raise PublishError(f"{mdp.relative_to(ROOT)} not found; write it first")
    md = json.loads(mdp.read_text(encoding="utf-8"))
    errors = validate_metadata(md, d)
    slot_ist = at or md.get("publish_at_ist") or next_free_slot()
    utc = ist_to_utc(slot_ist)
    if dt.datetime.fromisoformat(utc.replace("Z", "+00:00")) <= dt.datetime.now(dt.timezone.utc):
        errors.append(f"slot {slot_ist} IST ({utc}) is in the past")
    (d / PUB_DIR).mkdir(parents=True, exist_ok=True)
    desc_file = d / PUB_DIR / "description.txt"
    desc_file.write_text(full_description(md), encoding="utf-8", newline="\n")
    cmd = [
        "videos",
        "upload",
        "--file",
        str(d / "render" / "final.mp4"),
        "--title",
        md.get("title", ""),
        "--description-file",
        str(desc_file),
        "--category",
        str(md.get("category_id", "28")),
        "--language",
        md.get("language", "en-US"),
        "--privacy",
        "private",
        "--publish-at",
        utc,
        "--no-made-for-kids",
        "--synthetic-media" if md.get("synthetic_media") else "--no-synthetic-media",
        "--notify-subscribers" if md.get("notify_subscribers", True) else "--no-notify-subscribers",
    ]
    if md.get("tags"):
        cmd += ["--tags", ",".join(md["tags"])]
    if md.get("captions"):
        cmd += ["--captions", str(d / md["captions"]), "--caption-lang", md.get("caption_lang", "en"), "--caption-name", "English"]
    if md.get("playlist_id"):
        cmd += ["--playlist", md["playlist_id"]]
    plan = {
        "episode": eid,
        "slot_ist": slot_ist,
        "publish_at_utc": utc,
        "privacy": "private",
        "goes_public_at_utc": utc,
        "errors": errors,
        "cog_yt": cmd,
        "title": md.get("title"),
        "synthetic_media": md.get("synthetic_media"),
        "thumbnail": str(d / md["thumbnail"]) if md.get("thumbnail") else None,
        "final": str((d / "render" / "final.mp4").relative_to(ROOT)),
    }
    (d / PUB_DIR / "upload_plan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    (d / PUB_DIR / "approval_packet.md").write_text(packet(ep, st, md, plan, d), encoding="utf-8", newline="\n")
    return plan


def packet(ep: dict, st: dict, md: dict, plan: dict, d: Path) -> str:
    gates = {g["gate"]: g["status"] for g in st.get("gates", [])}
    qa_rel = f"{STAGES[5]}/qa_report.md"
    vr_rel = f"{STAGES[5]}/video_review.json"
    return f"""# Approval packet: {ep['id']}

| | |
| --- | --- |
| Topic | {(st.get('topic') or {}).get('title', '')} (pillar {ep.get('pillar')}) |
| Delivery file | `{plan['final']}` |
| QA report | `{qa_rel}` (present: {(d / qa_rel).exists()}) |
| Video review | `{vr_rel}` (present: {(d / vr_rel).exists()}) |
| Title | {md.get('title', '')} ({len(md.get('title', ''))}/{TITLE_MAX}) |
| Schedule | **Goes public automatically at {plan['slot_ist']} IST** = `{plan['publish_at_utc']}` UTC (private until then) |
| Thumbnail | `{md.get('thumbnail') or 'MISSING'}` |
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

Approve in chat to upload once: `cog gate pass {ep['id']} final_approval --by user`, then `cog-publish upload {ep['id']} --yes`.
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
    ok = (
        preview.get("dry_run") is True
        and status.get("publishAt") == plan["publish_at_utc"]
        and status.get("privacyStatus") == "private"
        and status.get("selfDeclaredMadeForKids") is False
    )
    if plan.get("thumbnail"):
        thumb = yt(["videos", "thumbnail", "DRYRUN", "--file", plan["thumbnail"], "--dry-run"])
        ok = ok and thumb.get("dry_run") is True
    return {"ok": ok, "plan": plan, "preview": preview}


def upload(eid: str) -> dict:
    st = cog_json("episode", "status", eid)
    gate = {g["gate"]: g["status"] for g in st.get("gates", [])}.get("final_approval")
    if gate != "passed":
        raise PublishError("final_approval has not passed; owner must approve packet first")
    d = ROOT / st["episode"]["folder_path"]
    existing_plan_p = d / PUB_DIR / "upload_plan.json"
    preserved_slot = None
    if existing_plan_p.exists():
        try:
            preserved_slot = json.loads(existing_plan_p.read_text(encoding="utf-8")).get("slot_ist")
        except (OSError, json.JSONDecodeError):
            preserved_slot = None
    plan = build_plan(eid, at=preserved_slot)
    if plan["errors"]:
        raise PublishError("metadata problems: " + "; ".join(plan["errors"]))
    receipt = yt(plan["cog_yt"])
    (d / PUB_DIR / "upload_receipt.json").write_text(json.dumps(receipt, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    vid = receipt.get("id") or receipt.get("video_id")
    got = yt(["videos", "get", vid])
    if got.get("privacy") != "private" or (got.get("publish_at") or "").replace(".000", "") != plan["publish_at_utc"]:
        raise PublishError(f"verification failed: {vid} shows privacy {got.get('privacy')} at {got.get('publish_at')}")
    md = json.loads((d / PUB_DIR / "metadata.json").read_text(encoding="utf-8"))
    add_args = [
        "video",
        "add",
        eid,
        "--youtube-id",
        vid,
        "--title",
        plan["title"],
        "--description",
        full_description(md),
        "--privacy",
        "private",
        "--publish-at",
        plan["publish_at_utc"],
        "--receipt",
        str(d / PUB_DIR / "upload_receipt.json"),
    ]
    if md.get("tags"):
        add_args += ["--tags", *md["tags"]]
    cog_json(*add_args)
    try:
        yt(["videos", "thumbnail", vid, "--file", plan["thumbnail"], "--processing-timeout", "900"])
        thumb = {"thumbnail_set": True, "file": plan["thumbnail"]}
    except PublishError as exc:
        thumb = {
            "thumbnail_set": False,
            "error": str(exc)[:400],
            "retry": f".venv\\Scripts\\cog-yt.exe videos thumbnail {vid} --file {plan['thumbnail']}",
        }
    (d / PUB_DIR / "thumbnail_receipt.json").write_text(json.dumps(thumb, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    return {"video_id": vid, "publish_at_utc": plan["publish_at_utc"], "verified": True, **thumb}


def verify(eid: str) -> dict:
    st = cog_json("episode", "status", eid)
    d = ROOT / st["episode"]["folder_path"]
    rp = d / PUB_DIR / "upload_receipt.json"
    if not rp.exists():
        raise PublishError("no upload_receipt.json: nothing uploaded for this episode")
    receipt = json.loads(rp.read_text(encoding="utf-8"))
    vid = receipt.get("id") or receipt.get("video_id")
    plan = json.loads((d / PUB_DIR / "upload_plan.json").read_text(encoding="utf-8"))
    at = dt.datetime.fromisoformat(plan["publish_at_utc"].replace("Z", "+00:00"))
    now = dt.datetime.now(dt.timezone.utc)
    got = yt(["videos", "get", vid])
    if now < at:
        ok = got.get("privacy") == "private" and (got.get("publish_at") or "").replace(".000", "") == plan["publish_at_utc"]
        state = "scheduled" if ok else "schedule changed"
    elif now < at + dt.timedelta(minutes=10):
        ok, state = True, "in publish window (check again after 10 minutes)"
    else:
        ok = got.get("privacy") == "public"
        state = "public" if ok else f"NOT public ({got.get('privacy')}) after publishAt"
    return {
        "ok": ok,
        "video_id": vid,
        "state": state,
        "privacy": got.get("privacy"),
        "publish_at_utc": plan["publish_at_utc"],
        "shorts_url": f"https://youtube.com/shorts/{vid}",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Publishing packet and scheduled upload helper")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "dry-run", "upload", "verify"):
        p = sub.add_parser(name)
        p.add_argument("episode")
        if name in ("plan", "dry-run"):
            p.add_argument("--at", help="slot, 'YYYY-MM-DD HH:MM' in IST")
        elif name == "upload":
            p.add_argument("--yes", action="store_true", help="required: public upload action")
        p.add_argument("--json", action="store_true")
    args = ap.parse_args()
    try:
        if args.cmd == "plan":
            r = build_plan(args.episode, args.at)
            ok = not r["errors"]
            msg = f"plan: goes public at {r['slot_ist']} IST -> {r['publish_at_utc']} UTC (private until then)" + (
                "" if ok else "\n  - " + "\n  - ".join(r["errors"])
            )
        elif args.cmd == "dry-run":
            r = dry_run(args.episode, args.at)
            ok = r["ok"]
            msg = (
                f"dry run: {'PASS' if ok else 'FAIL'}; {r['plan']['slot_ist']} IST -> {r['plan']['publish_at_utc']} UTC, "
                f"private until then, thumbnail checked, no API write"
                + ("" if not r["plan"]["errors"] else "\n  - " + "\n  - ".join(r["plan"]["errors"]))
            )
        elif args.cmd == "verify":
            r = verify(args.episode)
            ok, msg = r["ok"], f"verify {r['video_id']}: {r['state']} (publishAt {r['publish_at_utc']})"
        else:
            if not args.yes:
                raise PublishError("upload is a public action: pass --yes after final_approval")
            r = upload(args.episode)
            ok = True
            msg = (
                f"uploaded {r['video_id']}: scheduled, goes public at {r['publish_at_utc']} UTC; verified and registered; "
                + ("thumbnail applied" if r.get("thumbnail_set") else f"THUMBNAIL NOT APPLIED: {r.get('error')} -> retry: {r.get('retry')}")
            )
    except PublishError as exc:
        print(f"publish: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(r, indent=1) if args.json else msg)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
