r"""elevenlabs_cli.py cast, offline (0 credits): segmenting, the dry run, voice assembly and beat windows.

Fake segment audio comes from the procedural stand-in voice; nothing calls the ElevenLabs API.
    .venv\Scripts\python.exe tests\test_cast_offline.py
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
import elevenlabs_cli as el  # noqa: E402
from audio_kit import standin  # noqa: E402
from audio_kit.dsp import write_wav  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "multi_speaker_script.md"


def main() -> int:
    fails = []
    parsed = el.load_cog_script(str(FIX))
    segs = el.cast_segments(parsed)
    ids = [(s["beat"], s["speaker"], s["pause_after"]) for s in segs]
    want = [("B01", "NARRATOR", 0.0), ("B02", "CHARACTER:Strip", 0.4), ("B02", "CHARACTER:Strip", 0.0),
            ("B03", "NARRATOR", 0.3), ("B03", "NARRATOR", 0.0), ("B05", "CHARACTER:Strip", 0.0)]
    if ids != want:
        fails.append(f"segments {ids} != {want}")
    if any("[pause" in s["text"] for s in segs):
        fails.append("a pause marker leaked into TTS text")
    # dry run through the real CLI: multi-speaker, one voice missing, 0 credits, no key needed
    tmp = Path(tempfile.mkdtemp(prefix="cog_cast_"))
    try:
        (tmp / "cast.json").write_text(json.dumps({"NARRATOR": "voiceNARR"}), encoding="utf-8")
        p = subprocess.run([sys.executable, str(ROOT / "scripts" / "elevenlabs_cli.py"), "--json",
                            "--key-file", str(tmp / "no-key"), "cast", "--script", str(FIX),
                            "--cast", str(tmp / "cast.json"), "--out-dir", str(tmp / "voice"), "--dry-run"],
                           capture_output=True, text=True, encoding="utf-8")
        if p.returncode:
            fails.append(f"dry run failed: {p.stderr[-300:]}")
        else:
            d = json.loads(p.stdout)
            chars = sum(len(s["text"]) for s in segs)
            if d["missing_voices"] != ["CHARACTER:Strip"] or d["estimated_credits"] != chars:
                fails.append(f"dry run report wrong: missing={d['missing_voices']} credits={d['estimated_credits']}")
            if (tmp / "voice").exists():
                fails.append("dry run wrote files")
        # assembly: fake each segment, assemble, check the timeline
        seg_dir = tmp / "voice" / "segments"
        seg_dir.mkdir(parents=True)
        for i, s in enumerate(segs):
            dur = 0.3 + len(s["text"].split()) * 0.33
            s["file"] = f"{s['id']}.wav"
            write_wav(seg_dir / s["file"], standin.babble([(0.02, dur - 0.02)], seed=i, total=dur), bits=16)
            words = s["text"].split()
            s["words"] = [{"word": w, "start": k * dur / len(words), "end": (k + 0.9) * dur / len(words)}
                          for k, w in enumerate(words)]
        tl = el.assemble_voice(segs, seg_dir, tmp / "voice" / "voice.wav")
        tl["beats"] = el.beat_windows(parsed, tl)
        with wave.open(str(tmp / "voice" / "voice.wav")) as w:
            real = w.getnframes() / w.getframerate()
            if w.getframerate() != 48000 or w.getsampwidth() != 3:
                fails.append("voice.wav is not 48 kHz 24-bit")
        if abs(real - tl["duration_s"]) > 0.01:
            fails.append(f"timeline duration {tl['duration_s']} != file {real:.3f}")
        st = tl["segments"]
        if st[1]["start"] - st[0]["end"] < el.CAST_GAP_BEAT_S - 0.01:
            fails.append("beat gap missing")
        if abs((st[2]["start"] - st[1]["end"]) - 0.4) > 0.01:
            fails.append("[pause 0.4] not honoured")
        if any(b["start"] >= b["end"] for b in st) or any(st[i]["start"] < st[i - 1]["end"] for i in range(1, len(st))):
            fails.append("segments overlap or are empty")
        bw = tl["beats"]
        order = ["B01", "B02", "B03", "B04", "B05"]
        if list(bw) != order or any(abs(bw[order[i]]["end"] - bw[order[i + 1]]["start"]) > 1e-6 for i in range(4)):
            fails.append(f"beat windows not contiguous: {bw}")
        if abs(bw["B04"]["duration_s"] - 4.0) > 0.01:
            fails.append(f"wordless beat B04 lost its planned length: {bw['B04']}")
        if bw["B05"]["start"] != st[-1]["start"]:
            fails.append("B05 does not start at its first segment")
        srt = el.words_to_srt([w for s in st for w in s["words"]])
        if "Your kettle" not in srt:
            fails.append("captions missing words")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for f in fails:
        print("FAIL:", f)
    if not fails:
        print(f"ok: {len(segs)} segments from 2 speakers' lines, dry run 0 credits, voice {tl['duration_s']} s, "
              f"beat windows contiguous")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
