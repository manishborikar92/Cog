"""ElevenLabs cast offline (0 credits): segmenting, dry run, voice assembly and beat windows."""
from __future__ import annotations

import argparse
import json
import math
import struct
import subprocess
import sys
import wave
from pathlib import Path

from cogandcode.cli import elevenlabs as el


def _write_test_wav(path: Path, dur_s: float, sr: int = 24000) -> None:
    """Write a short 16-bit mono sine tone WAV using Python stdlib only."""
    nframes = max(int(dur_s * sr), 1)
    step = 2.0 * math.pi * 220.0 / sr
    frames = b"".join(struct.pack("<h", int(8000 * math.sin(i * step))) for i in range(nframes))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(frames)


def test_cast_offline_workflow(root_dir, tmp_path) -> None:
    fix = root_dir / "tests" / "fixtures" / "multi_speaker_script.md"
    parsed = el.load_cog_script(str(fix))
    segs = el.cast_segments(parsed)
    ids = [(s["beat"], s["speaker"], s["pause_after"]) for s in segs]
    want = [
        ("B01", "NARRATOR", 0.0),
        ("B02", "CHARACTER:Strip", 0.4),
        ("B02", "CHARACTER:Strip", 0.0),
        ("B03", "NARRATOR", 0.3),
        ("B03", "NARRATOR", 0.0),
        ("B05", "CHARACTER:Strip", 0.0),
    ]
    assert ids == want
    assert not any("[pause" in s["text"] for s in segs), "a pause marker leaked into TTS text"

    (tmp_path / "cast.json").write_text(json.dumps({"NARRATOR": "voiceNARR"}), encoding="utf-8")
    p = subprocess.run(
        [
            sys.executable,
            "-m",
            "cogandcode.cli.elevenlabs",
            "--json",
            "--key-file",
            str(tmp_path / "no-key"),
            "cast",
            "--script",
            str(fix),
            "--cast",
            str(tmp_path / "cast.json"),
            "--out-dir",
            str(tmp_path / "voice"),
            "--dry-run",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert p.returncode == 0, p.stderr[-300:]
    d = json.loads(p.stdout)
    chars = sum(len(s["text"]) for s in segs)
    assert d["missing_voices"] == ["CHARACTER:Strip"]
    assert d["estimated_credits"] == chars
    assert not (tmp_path / "voice").exists(), "dry run wrote files"

    seg_dir = tmp_path / "voice" / "segments"
    seg_dir.mkdir(parents=True)
    for i, s in enumerate(segs):
        dur = 0.3 + len(s["text"].split()) * 0.33
        s["file"] = f"{s['id']}.wav"
        _write_test_wav(seg_dir / s["file"], dur)
        words = s["text"].split()
        s["words"] = [
            {"word": w, "start": k * dur / len(words), "end": (k + 0.9) * dur / len(words)}
            for k, w in enumerate(words)
        ]

    tl = el.assemble_voice(segs, seg_dir, tmp_path / "voice" / "voice.wav")
    tl["beats"] = el.beat_windows(parsed, tl)
    with wave.open(str(tmp_path / "voice" / "voice.wav")) as w:
        real = w.getnframes() / w.getframerate()
        assert w.getframerate() == 48000 and w.getsampwidth() == 3, "voice.wav is not 48 kHz 24-bit"
    assert abs(real - tl["duration_s"]) <= 0.01

    st = tl["segments"]
    assert st[1]["start"] - st[0]["end"] >= el.CAST_GAP_BEAT_S - 0.01
    assert abs((st[2]["start"] - st[1]["end"]) - 0.4) <= 0.01
    assert not any(b["start"] >= b["end"] for b in st)
    assert not any(st[i]["start"] < st[i - 1]["end"] for i in range(1, len(st)))

    bw = tl["beats"]
    order = ["B01", "B02", "B03", "B04", "B05"]
    assert list(bw) == order
    assert not any(abs(bw[order[i]]["end"] - bw[order[i + 1]]["start"]) > 1e-6 for i in range(4))
    assert abs(bw["B04"]["duration_s"] - 4.0) <= 0.01
    assert bw["B05"]["start"] == st[-1]["start"]
    srt = el.words_to_srt([w for s in st for w in s["words"]])
    assert "Your kettle" in srt


def test_history_list_handles_null_fields(monkeypatch, capsys) -> None:
    assert el._truncate(None, 42) == ""
    monkeypatch.setattr(el, "load_api_key", lambda _args: "k")
    monkeypatch.setattr(
        el,
        "api_get_json",
        lambda _path, _key, query=None: {
            "history": [
                {
                    "history_item_id": "id1",
                    "date_unix": 1700000000,
                    "voice_name": None,
                    "model_id": None,
                    "text": None,
                }
            ]
        },
    )
    el.history_list(argparse.Namespace(limit=5, json=True, key_file=None))
    rows = json.loads(capsys.readouterr().out)
    assert rows == [
        {
            "history_item_id": "id1",
            "date_utc": "2023-11-14 22:13",
            "voice_name": "",
            "model_id": "",
            "chars": 0,
            "text_preview": "",
        }
    ]
