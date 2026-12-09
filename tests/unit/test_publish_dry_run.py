"""Publish dry run: IST->UTC conversions, private publishAt payload, metadata checks, and no API writes."""
from __future__ import annotations

import datetime as dt
import json
import subprocess

import pytest

from cogandcode.cli import publish


def test_ist_to_utc_conversions() -> None:
    cases = {
        "2026-12-20 18:30": "2026-12-20T13:00:00Z",
        "2026-12-21 02:00": "2026-12-20T20:30:00Z",
        "2026-12-20T18:30:00+05:30": "2026-12-20T13:00:00Z",
        "2026-12-20 18:30 IST": "2026-12-20T13:00:00Z",
        "2026-12-20T13:00:00Z": "2026-12-20T13:00:00Z",
        "2027-01-01 05:29": "2026-12-31T23:59:00Z",
    }
    for ist, want in cases.items():
        assert publish.ist_to_utc(ist) == want


def test_publish_dry_run_and_gate_enforcement(tmp_path, monkeypatch) -> None:
    ep = tmp_path / "ep"
    (ep / "render").mkdir(parents=True)
    (ep / "05_audio" / "voice").mkdir(parents=True)
    (ep / "09_publish").mkdir()
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=60:d=1",
            "-f", "lavfi", "-i", "sine=f=440:d=1", "-shortest", "-pix_fmt", "yuv420p", str(ep / "render" / "final.mp4"),
        ],
        check=True,
    )
    (ep / "05_audio" / "voice" / "captions.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nHello.\n", encoding="utf-8")
    td = ep / "07_thumbnail"
    td.mkdir(parents=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1440x2560", "-frames:v", "1",
                    str(td / "thumbnail.jpg")], check=True)
    (td / "thumbnail_report.json").write_text(json.dumps({"verdict": "pass", "checks": []}), encoding="utf-8")
    md = {
        "title": "Why the pump clicks off by itself",
        "description": "A tiny tube does all the thinking.\n\nSources: …",
        "hashtags": ["#Shorts", "#engineering"],
        "tags": ["gas pump", "venturi"],
        "category_id": "28",
        "language": "en-US",
        "made_for_kids": False,
        "synthetic_media": False,
        "captions": "05_audio/voice/captions.srt",
        "thumbnail": "07_thumbnail/thumbnail.jpg",
    }
    (ep / "09_publish" / "metadata.json").write_text(json.dumps(md), encoding="utf-8")

    monkeypatch.setattr(publish, "ROOT", tmp_path)
    monkeypatch.setattr(
        publish,
        "cog_json",
        lambda *a: {
            "episode": {"id": "test-ep", "folder_path": "ep", "pillar": "A"},
            "topic": {"title": "Gas pump auto shut-off"},
            "gates": [{"gate": "final_approval", "status": "pending"}],
        },
    )
    monkeypatch.setattr(
        publish,
        "YT",
        publish.YT + ["--token", str(tmp_path / "no-token.json"), "--client-secrets", str(tmp_path / "no-secrets.json")],
    )

    day = (dt.datetime.now(publish.IST) + dt.timedelta(days=10)).date()
    slot = f"{day.isoformat()} 18:30"
    want = f"{day.isoformat()}T13:00:00Z"

    r = publish.dry_run("test-ep", slot)
    st = (r.get("preview") or {}).get("body", {}).get("status", {})
    assert r["ok"], f"dry run failed: {r['plan']['errors']} {st}"
    assert st.get("publishAt") == want and st.get("privacyStatus") == "private"
    assert (r.get("preview") or {}).get("dry_run") is True
    packet = ep / "09_publish" / "approval_packet.md"
    text = packet.read_text(encoding="utf-8")
    assert want in text and "Goes public automatically" in text and "thumbnail.jpg" in text

    # the thumbnail is mandatory: missing path, missing file and a failing report are all refused
    no_thumb = {k: v for k, v in md.items() if k != "thumbnail"}
    (ep / "09_publish" / "metadata.json").write_text(json.dumps(no_thumb), encoding="utf-8")
    assert any("thumbnail missing" in e for e in publish.build_plan("test-ep", slot)["errors"])
    (td / "thumbnail_report.json").write_text(json.dumps({"verdict": "fail", "checks": []}), encoding="utf-8")
    (ep / "09_publish" / "metadata.json").write_text(json.dumps(md), encoding="utf-8")
    assert any("passing report" in e for e in publish.build_plan("test-ep", slot)["errors"])
    (td / "thumbnail_report.json").write_text(json.dumps({"verdict": "pass", "checks": []}), encoding="utf-8")

    # a slot in the past would make YouTube publish at once, so it is refused
    assert any("in the past" in e for e in publish.build_plan("test-ep", "2020-01-01 18:00")["errors"])

    with pytest.raises(publish.PublishError):
        publish.upload("test-ep")

    bad = dict(md, title="Why the pump clicks off by itself #shorts and keeps going on and on")
    (ep / "09_publish" / "metadata.json").write_text(json.dumps(bad), encoding="utf-8")
    errs = publish.build_plan("test-ep", slot)["errors"]
    assert any("1-55" in e for e in errs) and any("hashtags" in e for e in errs)
