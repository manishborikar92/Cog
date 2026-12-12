r"""scenes.py: build and maintain HyperFrames scene projects from the render kit (stage 6, Claude Code only).

    cog-scenes kit <project_dir> [--three]       # copy the kit into any project
    cog-scenes init <episode_id> [--plate none|paper|glass] [--three] [--guides] [--force]
    cog-scenes data <episode_id>                 # refresh data/timeline.js
    cog-scenes sync <episode_id>                 # re-copy the kit

A project is self-contained so it renders offline and stays reproducible: `kit/` holds a copy of
render/brand, render/lib and the vendored GSAP (and Three.js with --three); `data/timeline.js` holds the
beats and word times as `window.CC_DATA` (a script, never a fetch). `init` writes only the frame: the kit,
the timeline data, an empty root with the captions layer (identity: legibility and safe zones) and the mix
from 05_audio when it exists. It writes no per-beat placeholders: the shot plan decides the structure, and the
look (palette, finish, transitions) is the episode's own, from 04_script/direction.md (plan revision 3, I-4).
Episode-specific drawing helpers go in `ep/*.js`, which `sync` never touches.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

from cogandcode.core.episodes import delivery_fps, run_cog_json
from cogandcode.core.hyperframes import hyperframes_version
from cogandcode.core.paths import render_dir, repo_root

ROOT = repo_root()
RENDER = render_dir(ROOT)
HF_VERSION = hyperframes_version(ROOT)
LIB_ORDER = ["rand", "geom", "springs", "camera", "paper", "particles", "counter", "diagrams", "gear-iris", "rig", "light", "fracture", "atmosphere", "generators", "house"]
W, H, FPS = 1080, 1920, 60   # pre-v5 default; an episode's own rate comes from episode_fps() (30 from v5)


def _write(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")


def copy_kit(project: Path, three: bool = False) -> dict:
    kit = project / "kit"
    if kit.exists():
        shutil.rmtree(kit)
    shutil.copytree(RENDER / "brand", kit / "brand")
    shutil.copytree(RENDER / "lib", kit / "lib")
    (kit / "vendor").mkdir(parents=True)
    shutil.copy2(RENDER / "vendor" / "gsap.min.js", kit / "vendor" / "gsap.min.js")
    if three:
        shutil.copytree(RENDER / "vendor" / "three", kit / "vendor" / "three")
    rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    files = sorted(p.relative_to(kit).as_posix() for p in kit.rglob("*") if p.is_file())
    digest = hashlib.sha256(b"".join((kit / f).read_bytes() for f in files)).hexdigest()[:16]
    info = {"source": "render/", "git": rev or None, "hyperframes": HF_VERSION, "three": three,
            "files": len(files), "digest": digest}
    _write(kit / "KIT.json", json.dumps(info, indent=1) + "\n")
    return info


def head_tags(three: bool = False) -> str:
    libs = "\n".join(f'    <script src="kit/lib/{n}.js"></script>' for n in LIB_ORDER)
    return f"""    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <link rel="stylesheet" href="kit/brand/tokens.css" />
    <link rel="stylesheet" href="kit/brand/finish.css" />
    <link rel="stylesheet" href="kit/brand/house.css" />
    <script src="kit/vendor/gsap.min.js"></script>
{libs}
    <script src="kit/brand/captions.js"></script>
    <script src="data/timeline.js"></script>"""


def project_files(project: Path, name: str) -> None:
    _write(project / "hyperframes.json", json.dumps({
        "$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
        "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
        "media": {"autoProxy": True}, "authoringSkill": "hyperframes"}, indent=2) + "\n")
    _write(project / "package.json", json.dumps({
        "name": name, "private": True, "type": "module",
        "scripts": {k: f"npx --yes hyperframes@{HF_VERSION} {k}" for k in ("preview", "check", "render")}},
        indent=2) + "\n")


# ------------------------------------------------------------------ episode data
def _cog_json(*args) -> dict:
    data = run_cog_json(*args, root=ROOT)
    assert isinstance(data, dict)
    return data


def episode_dir(eid: str) -> Path:
    return ROOT / _cog_json("episode", "status", eid)["episode"]["folder_path"]


def episode_fps(eid: str) -> int:
    return delivery_fps(_cog_json("episode", "status", eid)["episode"].get("options"))


def timeline_data(d: Path, eid: str, fps: int = FPS) -> dict:
    sb = json.loads((d / "04_script" / "storyboard.json").read_text(encoding="utf-8"))
    beats, t = [], 0.0
    for b in sb["beats"]:
        start = float(b["start_s"]) if b.get("start_s") is not None else t
        beats.append({"id": b["id"], "arc": b.get("arc"), "start": round(start, 3),
                      "end": round(start + float(b["duration_s"]), 3), "speaker": b.get("speaker"),
                      "text": b.get("text", ""), "visual": b.get("visual", ""),
                      "on_screen_text": b.get("on_screen_text", "")})
        t = start + float(b["duration_s"])
    words, source = [], "beats"
    vt = d / "05_audio" / "voice" / "voice_timeline.json"
    if vt.exists():
        v = json.loads(vt.read_text(encoding="utf-8"))
        for b in beats:
            if b["id"] in v.get("beats", {}):
                b["start"], b["end"] = v["beats"][b["id"]]["start"], v["beats"][b["id"]]["end"]
        words = [{"word": w["word"], "start": w["start"], "end": w["end"]} for s in v["segments"] for w in s["words"]]
        source = "voice_timeline"
    else:   # animatic: spread each beat's spoken words across the beat (same rule as CC.wordsFromBeats)
        for b in beats:
            ws = [w for w in b["text"].split() if not w.startswith("[")]
            if not ws or b["speaker"] in (None, "NONE"):
                continue
            span = max(b["end"] - b["start"] - 0.3, 0.4)
            per = span / len(ws)
            words += [{"word": w, "start": round(b["start"] + 0.1 + i * per, 3),
                       "end": round(b["start"] + 0.1 + (i + 0.85) * per, 3)} for i, w in enumerate(ws)]
    duration = round(max(beats[-1]["end"], words[-1]["end"] + 0.3 if words else 0), 3)
    twist = next((b["start"] for b in beats if b["arc"] == "twist"), None)
    return {"episode": eid, "duration": duration, "fps": fps, "source": source, "beats": beats, "words": words,
            "twist_at": twist}


def write_data(project: Path, data: dict) -> None:
    _write(project / "data" / "timeline.js",
           "// generated by cogandcode.cli.scenes from storyboard.json"
           + (" and voice_timeline.json" if data["source"] == "voice_timeline" else " (beat timings)")
           + "; do not edit by hand\nwindow.CC_DATA = " + json.dumps(data, indent=1) + ";\n")


# ------------------------------------------------------------------ episode scaffold
def captions_layer(plate: str = "none") -> str:
    """The captions layer: the one piece of on-screen identity every Short shares. Its colours come from the
    CSS variables, so an episode restyles it by overriding them in its own stylesheet."""
    return f"""<!-- Captions (brand identity: legibility and safe zones). Generated by cogandcode.cli.scenes; reads
     window.CC_DATA (data/timeline.js). Restyle through the --cap-* CSS variables, never by moving it. -->
<template>
  <style>
    #root {{ position: absolute; inset: 0; pointer-events: none; }}
  </style>
  <div id="root" data-composition-id="captions" data-width="{W}" data-height="{H}"></div>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      const root = document.querySelector('[data-composition-id="captions"]');
      const D = window.CC_DATA;
      CC.captions(tl, root, D.words, {{ beats: D.beats, plate: "{plate}" }});
      tl.set({{}}, {{}}, D.duration);
      CC.register("captions", tl);
    }})();
  </script>
</template>
"""


def init_episode(eid: str, plate: str, three: bool, guides: bool, force: bool) -> Path:
    d = episode_dir(eid)
    proj = d / "06_animation" / "scenes"
    if (proj / "index.html").exists() and not force:
        raise SystemExit(f"scenes: {proj.relative_to(ROOT)} already has index.html (use --force to rewrite index.html "
                         "and the captions layer; your compositions and ep/ are kept)")
    fps = episode_fps(eid)
    data = timeline_data(d, eid, fps)
    kit = copy_kit(proj, three=three)
    write_data(proj, data)
    project_files(proj, f"{eid}-scenes")
    (proj / "ep").mkdir(exist_ok=True)
    (proj / "compositions").mkdir(exist_ok=True)
    _write(proj / "compositions" / "captions.html", captions_layer(plate))
    if guides:
        shutil.copy2(RENDER / "brand" / "safezone.html", proj / "compositions" / "safezone.html")
    mix = d / "05_audio" / "mix" / "mix.wav"
    has_mix = mix.exists()
    if has_mix:
        (proj / "assets" / "audio").mkdir(parents=True, exist_ok=True)
        shutil.copy2(mix, proj / "assets" / "audio" / "mix.wav")
    dur = data["duration"]
    hosts = [f"""      <!-- shots go here, on track 0 and up, as the shot plan (06_animation/shot_plan.md) lays them out -->
      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html"
        data-start="0" data-duration="{dur}" data-track-index="8" data-track-kind="captions"
        data-width="{W}" data-height="{H}"></div>"""]
    if guides:
        hosts.append(f"""      <div id="safezone" data-composition-id="safezone" data-composition-src="compositions/safezone.html"
        data-start="0" data-duration="{dur}" data-track-index="9" data-track-kind="graphics"
        data-width="{W}" data-height="{H}"></div>""")
    if has_mix:
        hosts.append(f"""      <audio id="mix" src="assets/audio/mix.wav" data-start="0" data-duration="{dur}" data-volume="1"
        data-track-index="10"></audio>""")
    _write(proj / "index.html", f"""<!doctype html>
<!-- {eid}: scene project generated by cogandcode.cli.scenes (kit {kit['digest']}).
     Timing comes from data/timeline.js ({data['source']}). The look is this episode's own (04_script/direction.md). -->
<html lang="en">
  <head>
{head_tags(three)}
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: #000; }}
      #root {{ position: relative; width: 100%; height: 100%; font-family: var(--font-text); }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="{W}"
      data-height="{H}" data-fps="{fps}">
{chr(10).join(hosts)}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
""")
    print(f"scenes: {proj.relative_to(ROOT)} ready: {dur} s, timing from {data['source']}, "
          f"audio {'yes' if has_mix else 'none yet'}, guides {'on' if guides else 'off'}; add the shots from the shot plan")
    return proj


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("kit"); k.add_argument("project"); k.add_argument("--three", action="store_true")
    i = sub.add_parser("init"); i.add_argument("episode")
    i.add_argument("--plate", default="none", choices=["none", "paper", "glass"], help="caption backing plate")
    i.add_argument("--three", action="store_true", help="vendor Three.js into the kit")
    i.add_argument("--guides", action="store_true", help="mount the safe-zone overlay (drafts only)")
    i.add_argument("--force", action="store_true")
    dd = sub.add_parser("data"); dd.add_argument("episode")
    s = sub.add_parser("sync"); s.add_argument("episode"); s.add_argument("--three", action="store_true")
    a = ap.parse_args()
    if a.cmd == "kit":
        print(json.dumps(copy_kit(Path(a.project).resolve(), a.three)))
    elif a.cmd == "init":
        init_episode(a.episode, a.plate, a.three, a.guides, a.force)
    elif a.cmd == "data":
        d = episode_dir(a.episode)
        data = timeline_data(d, a.episode, episode_fps(a.episode))
        write_data(d / "06_animation" / "scenes", data)
        print(f"scenes: data/timeline.js refreshed ({data['source']}, {data['duration']} s)")
    elif a.cmd == "sync":
        d = episode_dir(a.episode)
        print(json.dumps(copy_kit(d / "06_animation" / "scenes", a.three)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
