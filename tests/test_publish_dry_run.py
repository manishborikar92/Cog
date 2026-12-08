r"""Publish dry run: IST slots convert to UTC correctly, the upload plan is private with that publishAt, the
metadata rules catch bad titles, and the dry run makes no API write (yt_cli runs with no credentials at all).
    .venv\Scripts\python.exe tests\test_publish_dry_run.py
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import publish  # noqa: E402


def main() -> int:
    fails = []
    cases = {
        "2026-12-20 18:30": "2026-12-20T13:00:00Z",
        "2026-12-21 02:00": "2026-12-20T20:30:00Z",          # crosses midnight backwards
        "2026-12-20T18:30:00+05:30": "2026-12-20T13:00:00Z",
        "2026-12-20 18:30 IST": "2026-12-20T13:00:00Z",
        "2026-12-20T13:00:00Z": "2026-12-20T13:00:00Z",
        "2027-01-01 05:29": "2026-12-31T23:59:00Z",          # crosses the year
    }
    for ist, want in cases.items():
        got = publish.ist_to_utc(ist)
        if got != want:
            fails.append(f"ist_to_utc({ist!r}) = {got}, want {want}")

    tmp = Path(tempfile.mkdtemp(prefix="cog_pub_"))
    try:
        ep = tmp / "ep"
        (ep / "render").mkdir(parents=True)
        (ep / "05_audio" / "voice").mkdir(parents=True)
        (ep / "08_publish").mkdir()
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=60:d=1",
                        "-f", "lavfi", "-i", "sine=f=440:d=1", "-shortest", "-pix_fmt", "yuv420p", str(ep / "render" / "final.mp4")],
                       check=True)
        (ep / "05_audio" / "voice" / "captions.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nHello.\n", encoding="utf-8")
        md = {"title": "Why the pump clicks off by itself", "description": "A tiny tube does all the thinking.\n\nSources: …",
              "hashtags": ["#Shorts", "#engineering"], "tags": ["gas pump", "venturi"], "category_id": "28",
              "language": "en-US", "made_for_kids": False, "synthetic_media": False,
              "captions": "05_audio/voice/captions.srt"}
        (ep / "08_publish" / "metadata.json").write_text(json.dumps(md), encoding="utf-8")

        publish.ROOT = tmp
        publish.cog_json = lambda *a: {"episode": {"id": "test-ep", "folder_path": "ep", "pillar": "A"},
                                       "topic": {"title": "Gas pump auto shut-off"},
                                       "gates": [{"gate": "final_approval", "status": "pending"}]}
        publish.YT = publish.YT + ["--token", str(tmp / "no-token.json"), "--client-secrets", str(tmp / "no-secrets.json")]
        day = (dt.datetime.now(publish.IST) + dt.timedelta(days=10)).date()
        slot = f"{day.isoformat()} 18:30"
        want = f"{day.isoformat()}T13:00:00Z"
        r = publish.dry_run("test-ep", slot)
        st = (r.get("preview") or {}).get("body", {}).get("status", {})
        if not r["ok"]:
            fails.append(f"dry run failed: {r['plan']['errors']} {st}")
        if st.get("publishAt") != want or st.get("privacyStatus") != "private":
            fails.append(f"payload status {st}, want private at {want}")
        if (r.get("preview") or {}).get("dry_run") is not True:
            fails.append("yt_cli did not report a dry run")
        if not (ep / "08_publish" / "approval_packet.md").exists() or want not in (ep / "08_publish" / "approval_packet.md").read_text(encoding="utf-8"):
            fails.append("approval packet missing or without the UTC time")
        try:
            publish.upload("test-ep")
            fails.append("upload ran without the final_approval gate")
        except publish.PublishError:
            pass

        bad = dict(md, title="Why the pump clicks off by itself #shorts and keeps going on and on")
        (ep / "08_publish" / "metadata.json").write_text(json.dumps(bad), encoding="utf-8")
        errs = publish.build_plan("test-ep", slot)["errors"]
        if not any("1-55" in e for e in errs) or not any("hashtags" in e for e in errs):
            fails.append(f"bad title not caught: {errs}")
        print(f"  {len(cases)} IST->UTC conversions; dry run {slot} IST -> {st.get('publishAt')} {st.get('privacyStatus')}, "
              f"no credentials used; bad title caught ({len(errs)} errors); upload refused without approval")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for f in fails:
        print("FAIL:", f)
    if not fails:
        print("PASS: IST->UTC, private schedule, metadata rules, no API write")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
