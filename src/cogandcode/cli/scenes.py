r"""scenes.py: build and maintain HyperFrames scene projects from the render kit (stage 6, Claude Code only).

    cog-scenes kit <project_dir> [--three]       # copy the kit into any project
    cog-scenes init <episode_id> [--family F] [--guides] [--force]
    cog-scenes data <episode_id>                 # refresh data/timeline.js
    cog-scenes sync <episode_id>                 # re-copy the kit
    cog-scenes styletest <family> [--out DIR]    # assemble a family's style test into .build/style-tests/<family>

A project is self-contained so it renders offline and stays reproducible: `kit/` holds a copy of
render/brand, render/lib and the vendored GSAP (and Three.js with --three); `data/timeline.js` holds the
beats and word times as `window.CC_DATA` (a script, never a fetch). `init` writes the storyboard animatic:
one composition per beat (a placeholder card the animator replaces), an overlay with the brand captions,
the gear-iris at the first twist and the finish pass, and the mix from 05_audio when it exists.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import shutil
import subprocess
import sys
from pathlib import Path

from cogandcode.core.episodes import run_cog_json
from cogandcode.core.hyperframes import hyperframes_version
from cogandcode.core.paths import build_dir, render_dir, repo_root

ROOT = repo_root()
RENDER = render_dir(ROOT)
HF_VERSION = hyperframes_version(ROOT)
LIB_ORDER = ["rand", "springs", "camera", "paper", "particles", "counter", "diagrams", "gear-iris", "rig"]
W, H, FPS = 1080, 1920, 60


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


def timeline_data(d: Path, eid: str) -> dict:
    sb = json.loads((d / "04_script" / "storyboard.json").read_text(encoding="utf-8"))
    beats, t = [], 0.0
    for b in sb["beats"]:
        start = float(b["start_s"]) if b.get("start_s") is not None else t
        beats.append({"id": b["id"], "arc": b.get("arc"), "start": round(start, 3),
                      "end": round(start + float(b["duration_s"]), 3), "speaker": b.get("speaker"),
                      "text": b.get("text", ""), "visual": b.get("visual", ""),
                      "on_screen_text": b.get("on_screen_text", ""), "family_hint": b.get("family_hint")})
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
    return {"episode": eid, "duration": duration, "fps": FPS, "source": source, "beats": beats, "words": words,
            "twist_at": twist}


def write_data(project: Path, data: dict) -> None:
    _write(project / "data" / "timeline.js",
           "// generated by cogandcode.cli.scenes from storyboard.json"
           + (" and voice_timeline.json" if data["source"] == "voice_timeline" else " (beat timings)")
           + "; do not edit by hand\nwindow.CC_DATA = " + json.dumps(data, indent=1) + ";\n")


# ------------------------------------------------------------------ episode scaffold
def beat_stub(b: dict, family: dict) -> str:
    base = family["palette"]["base"]
    comp = b["id"].lower()
    vis = html.escape(b["visual"])
    ost = html.escape(b["on_screen_text"] or "")
    dur = round(b["end"] - b["start"], 3)
    return f"""<!-- {b['id']} · {b['arc']} · {dur} s  (animatic placeholder: the animator replaces this scene)
     VISUAL: {vis} -->
<template>
  <style>
    #root {{ position: absolute; inset: 0; overflow: hidden; background: {base[0]}; }}
    #{comp}-bg {{ position: absolute; inset: 0; background: {base[min(1, len(base) - 1)]}; }}
    #{comp}-tag {{ position: absolute; left: 60px; top: 230px; font: 700 34px var(--font-mono); color: var(--slate); }}
    #{comp}-vis {{ position: absolute; left: 60px; width: 880px; top: 420px; font: 400 40px/1.35 var(--font-mono);
      color: var(--slate); opacity: 0.85; }}
    #{comp}-ost {{ position: absolute; left: 60px; width: 880px; top: 840px; text-align: center; }}
    #{comp}-bar {{ position: absolute; left: 60px; top: 300px; width: 880px; height: 6px; background: var(--brass);
      transform-origin: 0 50%; }}
  </style>
  <div id="root" data-composition-id="{comp}" data-width="{W}" data-height="{H}">
    <div id="{comp}-bg"></div>
    <div id="{comp}-tag" data-layout-ignore>{b['id']} · {b['arc'].upper()}</div>
    <div id="{comp}-bar"></div>
    <div id="{comp}-vis" data-layout-ignore>{vis}</div>
    <div id="{comp}-ost" class="cc-title">{ost}</div>
  </div>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      tl.fromTo("#{comp}-bar", {{ scaleX: 0 }}, {{ scaleX: 1, duration: {dur}, ease: "none" }}, 0);
      if (document.querySelector("#{comp}-ost").textContent.trim()) CC.labelIn(tl, document.querySelector("#{comp}-ost"), 0.2);
      CC.register("{comp}", tl);
    }})();
  </script>
</template>
"""


OVERLAY = f"""<!-- Brand overlay: finish pass, kinetic captions and the gear-iris at the twist (brand core).
     Generated by cogandcode.cli.scenes; captions and iris read window.CC_DATA (data/timeline.js). -->
<template>
  <style>
    #root {{ position: absolute; inset: 0; pointer-events: none; }}
  </style>
  <div id="root" data-composition-id="overlay" data-width="{W}" data-height="{H}">
    <div class="cc-finish"><div class="cc-grain"></div><div class="cc-vignette"></div></div>
  </div>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      const root = document.querySelector('[data-composition-id="overlay"]');
      const D = window.CC_DATA;
      CC.captions(tl, root, D.words, {{ beats: D.beats, plate: "__PLATE__" }});
      if (D.twist_at != null) CC.gearIris(tl, root, D.twist_at, {{}});
      tl.set({{}}, {{}}, D.duration);
      CC.register("overlay", tl);
    }})();
  </script>
</template>
"""


def init_episode(eid: str, family: str | None, guides: bool, force: bool) -> Path:
    d = episode_dir(eid)
    proj = d / "06_animation" / "scenes"
    if (proj / "index.html").exists() and not force:
        raise SystemExit(f"scenes: {proj.relative_to(ROOT)} already has index.html (use --force to rebuild the "
                         "scaffold; it overwrites index.html, overlay.html and unchanged beat stubs)")
    data = timeline_data(d, eid)
    fam_name = family or next((b["family_hint"] for b in data["beats"] if b.get("family_hint")), "illustrated-diorama")
    fam_path = RENDER / "families" / fam_name / "family.json"
    if not fam_path.exists():
        raise SystemExit(f"scenes: no family '{fam_name}' in render/families/")
    fam = json.loads(fam_path.read_text(encoding="utf-8"))
    kit = copy_kit(proj, three=bool(fam.get("needs_three")))
    write_data(proj, data)
    project_files(proj, f"{eid}-scenes")
    for b in data["beats"]:
        p = proj / "compositions" / f"{b['id'].lower()}.html"
        if not p.exists() or force and "animatic placeholder" in p.read_text(encoding="utf-8"):
            _write(p, beat_stub(b, fam))
    _write(proj / "compositions" / "overlay.html", OVERLAY.replace("__PLATE__", fam.get("caption_plate", "none")))
    if guides:
        shutil.copy2(RENDER / "brand" / "safezone.html", proj / "compositions" / "safezone.html")
    mix = d / "05_audio" / "mix" / "mix.wav"
    has_mix = mix.exists()
    if has_mix:
        (proj / "assets" / "audio").mkdir(parents=True, exist_ok=True)
        shutil.copy2(mix, proj / "assets" / "audio" / "mix.wav")
    hosts = []
    for b in data["beats"]:
        c = b["id"].lower()
        hosts.append(f"""      <div id="{c}" data-composition-id="{c}" data-composition-src="compositions/{c}.html"
        data-start="{b['start']}" data-duration="{round(b['end'] - b['start'], 3)}" data-track-index="0"
        data-track-kind="graphics" data-width="{W}" data-height="{H}"></div>""")
    dur = data["duration"]
    hosts.append(f"""      <div id="overlay" data-composition-id="overlay" data-composition-src="compositions/overlay.html"
        data-start="0" data-duration="{dur}" data-track-index="1" data-track-kind="captions"
        data-width="{W}" data-height="{H}"></div>""")
    if guides:
        hosts.append(f"""      <div id="safezone" data-composition-id="safezone" data-composition-src="compositions/safezone.html"
        data-start="0" data-duration="{dur}" data-track-index="2" data-track-kind="graphics"
        data-width="{W}" data-height="{H}"></div>""")
    if has_mix:
        hosts.append(f"""      <audio id="mix" src="assets/audio/mix.wav" data-start="0" data-duration="{dur}" data-volume="1"
        data-track-index="3"></audio>""")
    _write(proj / "index.html", f"""<!doctype html>
<!-- {eid}: scene project generated by cogandcode.cli.scenes (family {fam_name}, kit {kit['digest']}).
     Timing comes from data/timeline.js ({data['source']}). Beat scenes live in compositions/bNN.html. -->
<html lang="en">
  <head>
{head_tags(bool(fam.get('needs_three')))}
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: var(--navy); }}
      #root {{ position: relative; width: 100%; height: 100%; font-family: var(--font-text); }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="{W}"
      data-height="{H}" data-fps="{FPS}">
{chr(10).join(hosts)}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
""")
    print(f"scenes: {proj.relative_to(ROOT)} ready: {len(data['beats'])} beats, {dur} s, family {fam_name}, "
          f"timing from {data['source']}, audio {'yes' if has_mix else 'none yet'}, guides {'on' if guides else 'off'}")
    return proj


def style_test(family: str, out_dir: Path | None = None) -> Path:
    """Assemble a family's style test into .build/style-tests/<family>/ (or out_dir) around its authored
    render/families/<family>/style-test/compositions/scene.html and test.json."""
    fdir = RENDER / "families" / family
    src_proj = fdir / "style-test"
    proj = (out_dir.resolve() if out_dir else (build_dir(ROOT) / "style-tests" / family))
    fam = json.loads((fdir / "family.json").read_text(encoding="utf-8"))
    spec = json.loads((src_proj / "test.json").read_text(encoding="utf-8"))
    scene_src = src_proj / "compositions" / "scene.html"
    if not scene_src.exists():
        raise SystemExit(f"scenes: {scene_src} is missing")
    dur = float(spec["duration"])
    ws = spec["text"].split()
    per = (spec["end"] - spec["start"]) / len(ws)
    words = [{"word": w, "start": round(spec["start"] + i * per, 3), "end": round(spec["start"] + (i + 0.85) * per, 3)}
             for i, w in enumerate(ws)]
    data = {"episode": f"style-test:{family}", "duration": dur, "fps": FPS, "source": "style-test",
            "beats": [{"id": "B01", "arc": "hook", "start": 0, "end": dur, "text": spec["text"]}],
            "words": words, "twist_at": spec.get("twist_at")}
    proj.mkdir(parents=True, exist_ok=True)
    (proj / "compositions").mkdir(parents=True, exist_ok=True)
    shutil.copy2(scene_src, proj / "compositions" / "scene.html")
    shutil.copy2(src_proj / "test.json", proj / "test.json")
    copy_kit(proj, three=bool(fam.get("needs_three")))
    write_data(proj, data)
    project_files(proj, f"style-test-{family}")
    _write(proj / "compositions" / "overlay.html", OVERLAY.replace("__PLATE__", spec.get("plate", fam.get("caption_plate", "none"))))
    _write(proj / "index.html", f"""<!doctype html>
<!-- Style test for the {fam['title']} family (render/families/{family}/family.json). Generated by
     cogandcode.cli.scenes styletest; edit render/families/{family}/style-test/compositions/scene.html and test.json. -->
<html lang="en">
  <head>
{head_tags(bool(fam.get('needs_three')))}
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: var(--navy); }}
      #root {{ position: relative; width: 100%; height: 100%; font-family: var(--font-text); }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="{W}"
      data-height="{H}" data-fps="{FPS}">
      <div id="scene" data-composition-id="scene" data-composition-src="compositions/scene.html"
        data-start="0" data-duration="{dur}" data-track-index="0" data-track-kind="graphics"
        data-width="{W}" data-height="{H}"></div>
      <div id="overlay" data-composition-id="overlay" data-composition-src="compositions/overlay.html"
        data-start="0" data-duration="{dur}" data-track-index="1" data-track-kind="captions"
        data-width="{W}" data-height="{H}"></div>
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
""")
    shown = proj.relative_to(ROOT) if proj.is_relative_to(ROOT) else proj
    print(f"scenes: style test for {family} assembled at {shown} ({dur} s)")
    return proj


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("kit"); k.add_argument("project"); k.add_argument("--three", action="store_true")
    i = sub.add_parser("init"); i.add_argument("episode"); i.add_argument("--family")
    i.add_argument("--guides", action="store_true", help="mount the safe-zone overlay (drafts only)")
    i.add_argument("--force", action="store_true")
    dd = sub.add_parser("data"); dd.add_argument("episode")
    s = sub.add_parser("sync"); s.add_argument("episode"); s.add_argument("--three", action="store_true")
    st = sub.add_parser("styletest"); st.add_argument("family"); st.add_argument("--out", type=Path)
    a = ap.parse_args()
    if a.cmd == "styletest":
        style_test(a.family, a.out)
        return 0
    if a.cmd == "kit":
        print(json.dumps(copy_kit(Path(a.project).resolve(), a.three)))
    elif a.cmd == "init":
        init_episode(a.episode, a.family, a.guides, a.force)
    elif a.cmd == "data":
        d = episode_dir(a.episode)
        data = timeline_data(d, a.episode)
        write_data(d / "06_animation" / "scenes", data)
        print(f"scenes: data/timeline.js refreshed ({data['source']}, {data['duration']} s)")
    elif a.cmd == "sync":
        d = episode_dir(a.episode)
        print(json.dumps(copy_kit(d / "06_animation" / "scenes", a.three)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
