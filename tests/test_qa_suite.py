r"""QA suite: passes a clean style-test render and catches planted defects.

Builds a clean delivery file from the Illustrated Diorama style-test render (rendered first if out/draft.mp4 is
missing) and a procedural 7 s mix, runs scripts/qa/run_qa.py on it, then plants one defect at a time:
wrong fps, a loudness miss, a black stretch, a silence gap, caption drift and a remote media URL.
Each must fail the verdict on the check that names it. Needs ffmpeg, node and the pinned HyperFrames CLI.
    .venv\Scripts\python.exe tests\test_qa_suite.py
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "qa"))
from audio_kit import bgm  # noqa: E402
from audio_kit.dsp import write_wav  # noqa: E402
from audio_kit.mixer import mix  # noqa: E402
from finalize import encode_cmd, duration  # noqa: E402
from run_qa import run  # noqa: E402

ST = ROOT / "render" / "families" / "illustrated-diorama" / "style-test"
HF = Path(os.path.expanduser("~/.claude/skills/hyperframes/scripts/plugin-cli.mjs"))


def sh(cmd):
    subprocess.run(cmd, check=True, capture_output=True)


def encode(picture: Path, audio: Path, out: Path, vf: str | None = None, fps: int = 60) -> Path:
    cmd = encode_cmd(picture, audio, out, duration(picture))
    if fps != 60:
        cmd[cmd.index("-r") + 1] = str(fps)
    if vf:
        cmd[cmd.index("-map"):cmd.index("-map")] = ["-vf", vf]
    sh(cmd)
    return out


def failed(res: dict) -> set[str]:
    return {c["id"] for c in res["checks"] if not c["ok"]}


def main() -> int:
    if not HF.exists():
        print("SKIP: HyperFrames CLI not installed")
        return 0
    draft = ST / "out" / "draft.mp4"
    if not draft.exists():
        sh([sys.executable, str(ROOT / "scripts" / "scenes.py"), "styletest", "illustrated-diorama"])
        subprocess.run(["node", str(HF), "render", ".", "--quality", "draft", "--fps", "60", "--output", "out/draft.mp4"],
                       cwd=ST, check=True, capture_output=True, timeout=900)
    if not (ST / "kit").exists():
        sh([sys.executable, str(ROOT / "scripts" / "scenes.py"), "styletest", "illustrated-diorama"])
    tmp = Path(tempfile.mkdtemp(prefix="cog_qa_"))
    fails: list[str] = []
    try:
        st = bgm.render("diorama_night", 7.0, [{"start": 0, "energy": 0.6}], seed=1)
        write_wav(tmp / "bgm.wav", st["mix"])
        mix(tmp / "mix.wav", tmp / "bgm.wav", None, None)
        clean = encode(draft, tmp / "mix.wav", tmp / "clean.mp4")

        # the style test's own words are the voice reference for the caption check
        js = (ST / "data" / "timeline.js").read_text(encoding="utf-8")
        data = json.loads(re.search(r"window\.CC_DATA\s*=\s*(\{.*\})\s*;", js, re.S).group(1))
        (tmp / "ref.json").write_text(json.dumps({"words": data["words"]}), encoding="utf-8")

        res = run(clean, ST, tmp / "ref.json", None, True, skip_hf=False)
        if res["verdict"] != "pass":
            fails.append(f"clean render failed: {res['findings']}")
        print(f"  clean style-test render: {res['verdict']} ({len(res['checks'])} checks)")

        # planted defects in the file
        sh(["ffmpeg", "-y", "-v", "error", "-i", str(tmp / "mix.wav"), "-af", "volume=enable='between(t,2.5,3.6)':volume=0",
            str(tmp / "gap.wav")])
        sh(["ffmpeg", "-y", "-v", "error", "-i", str(tmp / "mix.wav"), "-af", "volume=-6dB", str(tmp / "quiet.wav")])
        planted = {
            "wrong fps": (encode(draft, tmp / "mix.wav", tmp / "fps30.mp4", fps=30), "frame_rate"),
            "loudness miss": (encode(draft, tmp / "quiet.wav", tmp / "quiet.mp4"), "loudness"),
            "black stretch": (encode(draft, tmp / "mix.wav", tmp / "black.mp4",
                                     vf="drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='between(t,3,3.6)'"),
                              "black_frames"),
            "silence gap": (encode(draft, tmp / "gap.wav", tmp / "gap.mp4"), "silence_gaps"),
        }
        for name, (f, cid) in planted.items():
            r = run(f, None, None, None, True, skip_hf=True)
            ok = r["verdict"] == "fail" and cid in failed(r)
            print(f"  {name:<14} {'caught' if ok else 'MISSED'} by {cid} (failed: {', '.join(sorted(failed(r)))})")
            if not ok:
                fails.append(f"{name} not caught by {cid}")

        # planted defects in the scenes project
        proj = tmp / "scenes"
        shutil.copytree(ST, proj, ignore=shutil.ignore_patterns("kit", ".hyperframes", "out"))
        moved = dict(data, words=[dict(w, start=round(w["start"] + 0.25, 3), end=round(w["end"] + 0.25, 3)) for w in data["words"]])
        (proj / "data" / "timeline.js").write_text("window.CC_DATA = " + json.dumps(moved) + ";\n", encoding="utf-8")
        r = run(clean, proj, tmp / "ref.json", None, True, skip_hf=True)
        ok = r["verdict"] == "fail" and "caption_drift" in failed(r)
        print(f"  {'caption drift':<14} {'caught' if ok else 'MISSED'} by caption_drift")
        if not ok:
            fails.append("caption drift not caught")
        (proj / "data" / "timeline.js").write_text(js, encoding="utf-8")
        scene = proj / "compositions" / "scene.html"
        scene.write_text(scene.read_text(encoding="utf-8").replace(
            '<div id="dr-kick">', '<img src="https://example.com/stock.png" alt="" /><div id="dr-kick">', 1), encoding="utf-8")
        r = run(clean, proj, tmp / "ref.json", None, True, skip_hf=True)
        ok = r["verdict"] == "fail" and "remote_urls" in failed(r)
        print(f"  {'remote URL':<14} {'caught' if ok else 'MISSED'} by remote_urls")
        if not ok:
            fails.append("remote media URL not caught")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for f in fails:
        print("FAIL:", f)
    if not fails:
        print("PASS: clean render passes; wrong fps, loudness, black, silence, caption drift and remote URL are caught")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
