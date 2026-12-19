"""cog-scene: scaffold and sync bespoke HyperFrames animation workspaces from script + audio timings."""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
import wave
from pathlib import Path

from ..core.episodes import STAGES, episode_dir, run_cog_json
from ..core.hyperframes import hyperframes_version
from ..core.paths import render_dir, repo_root

FPS = 30
WIDTH = 1080
HEIGHT = 1920


def _wav_duration(path: Path) -> float:
    if not path.exists():
        return 0.0
    with wave.open(str(path), "rb") as w:
        rate = w.getframerate() or 1
        return round(w.getnframes() / rate, 3)


def _load_json(path: Path) -> dict | list | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _slug_id(raw: str, idx: int) -> str:
    clean = re.sub(r"[^a-zA-Z0-9_-]+", "_", (raw or "").strip().lower()).strip("_-")
    if not clean or clean[0].isdigit():
        return f"s{idx:02d}_{clean}" if clean else f"s{idx:02d}"
    return clean


def build_timeline_data(ep_dir: Path, episode_id: str) -> dict:
    """Compute timeline beats and words from story/storyboard.json and audio/."""
    sb_raw = _load_json(ep_dir / STAGES[2] / "storyboard.json")
    storyboard = sb_raw if isinstance(sb_raw, dict) else {}
    sb_beats = list(storyboard.get("beats") or [])

    words_raw = _load_json(ep_dir / STAGES[3] / "voice" / "words.json")
    vt_raw = _load_json(ep_dir / STAGES[3] / "voice" / "voice_timeline.json")
    words_doc = words_raw if isinstance(words_raw, dict) else (vt_raw if isinstance(vt_raw, dict) else {})

    words = [
        {
            "word": str(w.get("word", "")),
            "start": round(float(w.get("start", 0.0)), 3),
            "end": round(float(w.get("end", w.get("start", 0.0))), 3),
        }
        for w in (words_doc.get("words") or [])
        if str(w.get("word", "")).strip()
    ]
    audio_dur = max(
        _wav_duration(ep_dir / STAGES[3] / "mix" / "mix.wav"),
        _wav_duration(ep_dir / STAGES[3] / "voice" / "voice.wav"),
    )
    word_end = max((w["end"] for w in words), default=0.0)

    # Prefer beat segments measured against voice audio when aligned cleanly.
    raw_segments = (
        words_doc.get("beats")
        or words_doc.get("segments")
        or (vt_raw.get("segments") if isinstance(vt_raw, dict) else None)
        or []
    )
    beats: list[dict] = []
    if raw_segments and (not sb_beats or len(raw_segments) == len(sb_beats)):
        for idx, seg in enumerate(raw_segments, 1):
            sb_item = sb_beats[idx - 1] if idx - 1 < len(sb_beats) else {}
            start = round(float(seg.get("start", 0.0)), 3)
            end = round(float(seg.get("end", start)), 3)
            bid = str(seg.get("id") or sb_item.get("id") or f"b{idx:02d}")
            beats.append({
                "id": bid,
                "comp_id": _slug_id(bid, idx),
                "start": start,
                "end": end,
                "duration": round(max(end - start, 0.1), 3),
                "text": str(sb_item.get("text") or seg.get("text") or "").strip(),
                "visual": str(sb_item.get("visual") or "").strip(),
            })
    elif sb_beats:
        sb_total = sum(max(float(b.get("duration_s", 1.0)), 0.1) for b in sb_beats)
        target_span = max(audio_dur, word_end, sb_total)
        scale = (target_span / sb_total) if sb_total > 0 else 1.0
        cur = 0.0
        for idx, b in enumerate(sb_beats, 1):
            dur = round(max(float(b.get("duration_s", 1.0)) * scale, 0.25), 3)
            start = round(cur, 3)
            end = round(start + dur, 3)
            bid = str(b.get("id") or f"b{idx:02d}")
            beats.append({
                "id": bid,
                "comp_id": _slug_id(bid, idx),
                "start": start,
                "end": end,
                "duration": dur,
                "text": str(b.get("text") or "").strip(),
                "visual": str(b.get("visual") or "").strip(),
            })
            cur = end
    elif words or audio_dur > 0:
        span = round(max(audio_dur, word_end, 1.0), 3)
        beats.append({
            "id": "b01",
            "comp_id": "b01",
            "start": 0.0,
            "end": span,
            "duration": span,
            "text": " ".join(w["word"] for w in words),
            "visual": "Primary visual",
        })

    if not beats:
        raise SystemExit(
            f"cog-scene: neither {STAGES[2]}/storyboard.json nor {STAGES[3]}/voice/words.json found; finish story/audio first."
        )

    last_beat_end = max((b["end"] for b in beats), default=0.0)
    duration = round(max(audio_dur, word_end, last_beat_end, 0.5), 3)
    # Stretch final beat tail slightly if mix.wav trails slightly past speech so scenes cover full canvas.
    if beats and beats[-1]["end"] < duration:
        beats[-1]["end"] = duration
        beats[-1]["duration"] = round(max(duration - beats[-1]["start"], 0.1), 3)

    return {
        "episode_id": episode_id,
        "fps": FPS,
        "width": WIDTH,
        "height": HEIGHT,
        "duration": duration,
        "beats": beats,
        "words": words,
    }


def write_timeline_js(scenes_dir: Path, data: dict) -> Path:
    """Write data/timeline.js exposing window.CC_DATA cleanly."""
    out = scenes_dir / "data" / "timeline.js"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, indent=2, ensure_ascii=False)
    out.write_text(
        f"/* Auto-generated by cog-scene from storyboard + aligned audio. Do not hand-edit timings. */\n"
        f"window.CC_DATA = {payload};\n",
        encoding="utf-8",
    )
    return out


def _copy_kit(scenes_dir: Path, root: Path, *, include_three: bool) -> list[str]:
    """Copy Cog & Code brand kit and GSAP (plus Three.js if --three) into scenes/kit/."""
    rdir = render_dir(root)
    kit = scenes_dir / "kit"
    brand_dst = kit / "brand"
    brand_dst.mkdir(parents=True, exist_ok=True)
    shutil.copytree(rdir / "brand", brand_dst, dirs_exist_ok=True)

    vendor_dst = kit / "vendor"
    vendor_dst.mkdir(parents=True, exist_ok=True)
    copied: list[str] = ["kit/brand", "kit/vendor/gsap.min.js"]
    gsap_src = rdir / "vendor" / "gsap.min.js"
    if gsap_src.exists():
        shutil.copy2(gsap_src, vendor_dst / "gsap.min.js")

    if include_three and (rdir / "vendor" / "three").exists():
        shutil.copytree(rdir / "vendor" / "three", vendor_dst / "three", dirs_exist_ok=True)
        copied.append("kit/vendor/three")

    manifest = {
        "source": "render/",
        "hyperframes": hyperframes_version(root),
        "three": include_three,
    }
    (kit / "KIT.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return copied


def _render_scene_stub(beat: dict, idx: int) -> str:
    cid = beat["comp_id"]
    bid = html.escape(beat["id"])
    cue = html.escape((beat.get("visual") or beat.get("text") or f"Scene {idx}")[:90])
    dur = beat["duration"]
    return f"""<!-- Beat {bid} ({beat["start"]:.2f}s .. {beat["end"]:.2f}s): replace placeholder art with bespoke visuals. -->
<template>
  <style>
    #root {{
      position: absolute;
      inset: 0;
      display: flex;
      align-items: center;
      justify-content: center;
      background: radial-gradient(circle at 50% 42%, var(--cc-surface, #131c31) 0%, var(--cc-bg, #090d16) 72%);
      color: var(--chalk, #f8fafc);
      font-family: var(--font-text);
    }}
    #{cid}-stage {{
      width: 880px;
      height: 1120px;
      border-radius: 36px;
      border: 2px solid rgba(148, 163, 184, 0.2);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 24px;
      padding: 48px;
      text-align: center;
    }}
    #{cid}-kicker {{
      font-family: var(--font-mono);
      font-size: 28px;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: var(--code-cyan, #38bdf8);
    }}
    #{cid}-title {{
      font-family: var(--font-display);
      font-size: 52px;
      font-weight: 700;
      line-height: 1.15;
    }}
  </style>
  <div id="root" data-composition-id="{cid}" data-width="{WIDTH}" data-height="{HEIGHT}">
    <div id="{cid}-stage" class="clip" data-start="0" data-duration="{dur:.3f}">
      <div id="{cid}-kicker">{bid}</div>
      <div id="{cid}-title">{cue}</div>
    </div>
  </div>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      tl.fromTo("#{cid}-stage", {{ opacity: 0, y: 24 }}, {{ opacity: 1, y: 0, duration: 0.35, ease: "power3.out" }}, 0);
      tl.set({{}}, {{}}, {dur:.3f});
      CC.register("{cid}", tl);
    }})();
  </script>
</template>
"""


CAPTIONS_HTML = """<!-- Studio captions (reads window.CC_DATA from data/timeline.js). Restyle via --cap-* CSS tokens only. -->
<template>
  <style>
    #root { position: absolute; inset: 0; pointer-events: none; }
  </style>
  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920"></div>
  <script>
    (function () {
      const tl = gsap.timeline({ paused: true });
      const root = document.querySelector('[data-composition-id="captions"]');
      const D = window.CC_DATA || { words: [], beats: [], duration: 1 };
      CC.captions(tl, root, D.words || [], { beats: D.beats || [], plate: "glass" });
      tl.set({}, {}, D.duration || 1);
      CC.register("captions", tl);
    })();
  </script>
</template>
"""

FINISH_HTML = """<!-- Finish overlay (fine luminance grain + vignette from kit/brand/finish.css). -->
<template>
  <div id="root" data-composition-id="finish" data-width="1080" data-height="1920">
    <div class="cc-finish"><div class="cc-grain"></div><div class="cc-vignette"></div></div>
  </div>
  <script>
    (function () {
      const tl = gsap.timeline({ paused: true });
      const dur = (window.CC_DATA && window.CC_DATA.duration) || 1;
      tl.set({}, {}, dur);
      CC.register("finish", tl);
    })();
  </script>
</template>
"""

LOOK_CSS = """/* Episode-specific colour palette, surface accents, and optional finish overrides.
   Defaults come from ../kit/brand/tokens.css. */
:root {
  --cc-bg: #090d16;
  --cc-surface: #131c31;
  --cc-grade: transparent;
  --cc-grain: 0.03;
  --cc-vignette: 0.14;
  --cap-text: #f8fafc;
  --cap-hi-a: #fbbf24;
  --cap-hi-b: #38bdf8;
}
"""


def _render_index_html(data: dict, *, has_audio: bool, include_three: bool) -> str:
    dur = data["duration"]
    eid = html.escape(data["episode_id"])
    three_tag = (
        '    <script type="importmap">{"imports":{"three":"./kit/vendor/three/three.module.js"}}</script>\n'
        if include_three
        else ""
    )
    clips = "\n".join(
        f'      <div id="{b["comp_id"]}" class="clip" data-composition-id="{b["comp_id"]}" '
        f'data-composition-src="compositions/{b["comp_id"]}.html" data-start="{b["start"]:.3f}" '
        f'data-duration="{b["duration"]:.3f}" data-track-index="0" data-track-kind="graphics" '
        f'data-width="{WIDTH}" data-height="{HEIGHT}"></div>'
        for b in data["beats"]
    )
    audio_tag = (
        f'      <audio id="mix" src="assets/audio/mix.wav" data-start="0" data-duration="{dur:.3f}" '
        f'data-volume="1" data-track-index="10"></audio>\n'
        if has_audio
        else ""
    )
    return f"""<!doctype html>
<!-- {eid}: scaffolded by cog-scene from storyboard + aligned audio timings. -->
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={WIDTH}, height={HEIGHT}" />
    <link rel="stylesheet" href="kit/brand/tokens.css" />
    <link rel="stylesheet" href="kit/brand/finish.css" />
    <link rel="stylesheet" href="ep/look.css" />
{three_tag}    <script src="kit/vendor/gsap.min.js"></script>
    <script src="kit/brand/cc-runtime.js"></script>
    <script src="kit/brand/characters.js"></script>
    <script src="kit/brand/captions.js"></script>
    <script src="data/timeline.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: {WIDTH}px; height: {HEIGHT}px; overflow: hidden; background: var(--cc-bg, #090d16); }}
      #root {{ position: relative; width: 100%; height: 100%; font-family: var(--font-text); }}
    </style>
  </head>
  <body>
    <div
      id="root"
      data-composition-id="main"
      data-start="0"
      data-duration="{dur:.3f}"
      data-width="{WIDTH}"
      data-height="{HEIGHT}"
      data-fps="{FPS}"
    >
{clips}
      <div
        id="finish"
        class="clip"
        data-composition-id="finish"
        data-composition-src="compositions/finish.html"
        data-start="0"
        data-duration="{dur:.3f}"
        data-track-index="7"
        data-track-kind="graphics"
        data-width="{WIDTH}"
        data-height="{HEIGHT}"
      ></div>
      <div
        id="captions"
        class="clip"
        data-composition-id="captions"
        data-composition-src="compositions/captions.html"
        data-start="0"
        data-duration="{dur:.3f}"
        data-track-index="8"
        data-track-kind="captions"
        data-width="{WIDTH}"
        data-height="{HEIGHT}"
      ></div>
{audio_tag}    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
"""


def _render_shot_plan(data: dict) -> str:
    rows = "\n".join(
        f"| {b['id']} | {b['start']:.2f}–{b['end']:.2f} s ({b['duration']:.2f} s) | "
        f"{b.get('visual') or b.get('text') or 'TBD'} | Static/Push TBD | — |"
        for b in data["beats"]
    )
    return (
        f"# Shot Plan: {data['episode_id']}\n\n"
        f"- **Format:** {WIDTH}×{HEIGHT} @ {FPS} fps\n"
        f"- **Duration:** {data['duration']:.2f} s (story-driven, aligned to mix audio)\n\n"
        "| Beat | Time window | Visual & staging | Camera & motion | Sound hit |\n"
        "| --- | --- | --- | --- | --- |\n"
        f"{rows}\n"
    )


def scaffold_episode(
    ep_dir: Path,
    episode_id: str,
    *,
    root: Path | None = None,
    include_three: bool = False,
    force: bool = False,
) -> dict:
    """Create or refresh animation/scenes/ + shot_plan.md without clobbering authored scenes unless --force."""
    base = root or repo_root()
    anim_dir = ep_dir / STAGES[4]
    scenes_dir = anim_dir / "scenes"
    comp_dir = scenes_dir / "compositions"
    ep_css_dir = scenes_dir / "ep"
    audio_dst = scenes_dir / "assets" / "audio" / "mix.wav"
    comp_dir.mkdir(parents=True, exist_ok=True)
    ep_css_dir.mkdir(parents=True, exist_ok=True)
    audio_dst.parent.mkdir(parents=True, exist_ok=True)

    data = build_timeline_data(ep_dir, episode_id)
    timeline_js = write_timeline_js(scenes_dir, data)
    kit_items = _copy_kit(scenes_dir, base, include_three=include_three)

    mix_src = ep_dir / STAGES[3] / "mix" / "mix.wav"
    has_audio = False
    if mix_src.exists():
        shutil.copy2(mix_src, audio_dst)
        has_audio = True
    elif audio_dst.exists():
        has_audio = True

    hf_json = {
        "$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
        "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
        "media": {"autoProxy": True},
        "authoringSkill": "hyperframes",
    }
    hf_ver = hyperframes_version(base)
    pkg_json = {
        "name": f"{ep_dir.name}-scenes",
        "private": True,
        "type": "module",
        "scripts": {
            "preview": f"npx --yes hyperframes@{hf_ver} preview",
            "check": f"npx --yes hyperframes@{hf_ver} check",
            "render": f"npx --yes hyperframes@{hf_ver} render",
        },
    }
    (scenes_dir / "hyperframes.json").write_text(json.dumps(hf_json, indent=2) + "\n", encoding="utf-8")
    (scenes_dir / "package.json").write_text(json.dumps(pkg_json, indent=2) + "\n", encoding="utf-8")

    # Always keep kit-backed captions & finish fresh unless intentionally customized? captions/finish read CC_DATA
    (comp_dir / "captions.html").write_text(CAPTIONS_HTML, encoding="utf-8")
    (comp_dir / "finish.html").write_text(FINISH_HTML, encoding="utf-8")

    written: list[str] = [
        str(timeline_js.relative_to(ep_dir)),
        f"{STAGES[4]}/scenes/compositions/captions.html",
        f"{STAGES[4]}/scenes/compositions/finish.html",
    ]

    look_file = ep_css_dir / "look.css"
    if force or not look_file.exists():
        look_file.write_text(LOOK_CSS, encoding="utf-8")
        written.append(f"{STAGES[4]}/scenes/ep/look.css")

    for idx, beat in enumerate(data["beats"], 1):
        comp_file = comp_dir / f"{beat['comp_id']}.html"
        if force or not comp_file.exists():
            comp_file.write_text(_render_scene_stub(beat, idx), encoding="utf-8")
            written.append(f"{STAGES[4]}/scenes/compositions/{beat['comp_id']}.html")

    index_file = scenes_dir / "index.html"
    if force or not index_file.exists():
        index_file.write_text(_render_index_html(data, has_audio=has_audio, include_three=include_three), encoding="utf-8")
        written.append(f"{STAGES[4]}/scenes/index.html")

    shot_plan = anim_dir / "shot_plan.md"
    if force or not shot_plan.exists():
        shot_plan.write_text(_render_shot_plan(data), encoding="utf-8")
        written.append(f"{STAGES[4]}/shot_plan.md")

    return {
        "episode_id": episode_id,
        "scenes_dir": str(scenes_dir),
        "duration": data["duration"],
        "fps": FPS,
        "beats": len(data["beats"]),
        "words": len(data["words"]),
        "audio_copied": has_audio,
        "three_enabled": include_three,
        "kit": kit_items,
        "written": written,
    }


def _resolve_ep(episode: str, episode_dir_arg: str | None) -> tuple[str, Path]:
    if episode_dir_arg:
        return episode, Path(episode_dir_arg).resolve()
    root = repo_root()
    try:
        return episode, episode_dir(episode, root=root)
    except Exception:
        candidate = root / "episodes" / episode
        if candidate.is_dir():
            return episode, candidate
        raise


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="cog-scene", description=__doc__)
    ap.add_argument("--json", action="store_true", help="Print JSON summary.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    for name in ("scaffold", "timeline"):
        p = sub.add_parser(name)
        p.add_argument("episode", help="Episode id (e.g. ep004).")
        p.add_argument("--episode-dir", help="Explicit episode directory (for offline tests).")
        if name == "scaffold":
            p.add_argument("--three", action="store_true", help="Include vendored Three.js in scenes/kit/vendor/.")
            p.add_argument("--force", action="store_true", help="Overwrite existing index.html, look.css, scenes and shot_plan.md.")
            p.add_argument("--register", action="store_true", help="Record starter episode_visuals entry in DB via cog.")

    ns = ap.parse_args(argv)
    eid, ep = _resolve_ep(ns.episode, ns.episode_dir)
    if ns.cmd == "timeline":
        data = build_timeline_data(ep, eid)
        out = write_timeline_js(ep / STAGES[4] / "scenes", data)
        res = {
            "episode_id": eid,
            "timeline_js": str(out),
            "duration": data["duration"],
            "beats": len(data["beats"]),
            "words": len(data["words"]),
        }
    else:
        res = scaffold_episode(ep, eid, include_three=bool(ns.three), force=bool(ns.force))
        if ns.register:
            run_cog_json(
                "visual", "set", eid,
                "--summary", f"HyperFrames bespoke project ({'3D Three.js' if ns.three else '2D/SVG/GSAP'}, {res['beats']} beats)",
            )
            res["registered"] = True

    if ns.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"cog-scene {ns.cmd} OK ({eid}, duration={res['duration']}s, beats={res['beats']}, words={res['words']})")
        if not res.get("audio_copied", True):
            print(f"Note: {STAGES[3]}/mix/mix.wav not found yet; re-run `cog-scene scaffold` or `timeline` after audio.",
                  file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
