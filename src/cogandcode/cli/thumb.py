r"""thumb.py: stage 4 parallel track, 1-design custom coded 9:16 HTML/SVG thumbnail.

    cog-thumb init  <episode_id>                 # scaffold thumbnail/: brief.md, thumbnail.json, designs/main/index.html
    cog-thumb build <episode_id> [--design main] # render 1440x2560 thumbnail.jpg + headline/subject masks
    cog-thumb check <episode_id> [--json]        # automated perceptual + not_a_frame checks -> thumbnail_report.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from cogandcode.core.episodes import THUMBNAIL_DIR, episode_status
from cogandcode.core.hyperframes import cli_cmd, find_cli
from cogandcode.core.paths import repo_root

W, H = 1080, 1920
OUT_W, OUT_H = 1440, 2560
MAX_BYTES = 2 * 1024 * 1024
MAX_WORDS, MAX_LINES, MAX_LINE_CHARS = 5, 2, 14
DEFAULT_DESIGN = "main"
TEXT_TOP, TEXT_BOTTOM = 0.06, 0.80
SUBJECT_MIN_AREA = 0.18
FRAME_CORR_MAX = 0.80
REPEAT_MIN_BITS = 10
REPEAT_MAX_OVERLAP = 0.90
PASSES = {"design": 0.2, "headline": 0.5, "subject": 0.8}


class ThumbError(Exception):
    pass


def episode_dir(eid: str) -> Path:
    root = repo_root()
    return root / episode_status(eid, root=root)["episode"]["folder_path"]


def tdir(eid: str) -> Path:
    return episode_dir(eid) / THUMBNAIL_DIR


def load_spec(eid: str) -> dict:
    p = tdir(eid) / "thumbnail.json"
    if not p.exists():
        raise ThumbError(f"{p} not found; run cog-thumb init {eid}")
    spec = json.loads(p.read_text(encoding="utf-8"))
    if not spec.get("designs"):
        raise ThumbError("thumbnail.json has no designs")
    return spec


def picked(spec: dict) -> dict:
    name = spec.get("pick") or spec["designs"][0]["name"]
    for v in spec["designs"]:
        if v["name"] == name:
            return v
    raise ThumbError(f"pick '{name}' is not one of the designs")


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


BRIEF_MD = """# Thumbnail brief: {eid}

Write 1 focused concept directly from `story/direction.md` and `story/script.md`:
- **Promise / Curiosity gap:** The visual question the video answers (never reveal the twist word-for-word).
- **Focal Subject:** One bold visual subject covering >= 18% of frame, high figure-ground contrast.
- **Title Pairing:** Working title (`thumbnail.json`) + complementary 1-5 word headline (never repeating the title).
- **Honesty:** Depicts only what the Short genuinely delivers.
"""

DESIGN_HTML = """<!doctype html>
<!-- Custom static 9:16 thumbnail ({name}) for {eid}. Never a frame grab, zero AI assets.
     Served with kit/brand tokens & fonts beside it.
     Mark headline with data-thumb="headline" and focal hero subject with data-thumb="subject". -->
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <link rel="stylesheet" href="kit/brand/tokens.css" />
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: var(--navy); }}
      #root {{ position: relative; width: 100%; height: 100%; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="1" data-width="1080" data-height="1920" data-fps="30">
      <div data-thumb="subject"><!-- DESIGN ME: bold hero subject --></div>
      <div data-thumb="headline"><!-- DESIGN ME: 1-5 words --></div>
    </div>
  </body>
</html>
"""


def init(eid: str) -> Path:
    td = tdir(eid)
    td.mkdir(parents=True, exist_ok=True)
    bp = td / "brief.md"
    if not bp.exists():
        bp.write_text(BRIEF_MD.format(eid=eid), encoding="utf-8", newline="\n")
    spec_p = td / "thumbnail.json"
    if not spec_p.exists():
        spec = {
            "working_title": "",
            "pick": DEFAULT_DESIGN,
            "designs": [{"name": DEFAULT_DESIGN, "concept": "", "headline": [], "accent": []}],
        }
        spec_p.write_text(json.dumps(spec, indent=1), encoding="utf-8", newline="\n")
    dp = td / "designs" / DEFAULT_DESIGN / "index.html"
    if not dp.exists():
        dp.parent.mkdir(parents=True, exist_ok=True)
        dp.write_text(DESIGN_HTML.format(name=DEFAULT_DESIGN, eid=eid), encoding="utf-8", newline="\n")
    return td


def scaffold_hash(name: str, eid: str) -> str:
    return hashlib.sha256(DESIGN_HTML.format(name=name, eid=eid).encode("utf-8")).hexdigest()


PASS_CSS = """
<style id="cc-pass">
  html[data-pass="headline"], html[data-pass="subject"] { background: #000 !important; }
  html[data-pass="headline"] body, html[data-pass="subject"] body { background: #000 !important; }
  html[data-pass="headline"] body *, html[data-pass="subject"] body * { visibility: hidden !important; }
  html[data-pass="headline"] [data-thumb="headline"], html[data-pass="headline"] [data-thumb="headline"] *,
  html[data-pass="subject"] [data-thumb="subject"], html[data-pass="subject"] [data-thumb="subject"] *
    { visibility: visible !important; }
</style>
"""
PASS_JS = """
<script id="cc-pass-tl">
  (function () {
    var el = document.documentElement;
    window.__timelines = window.__timelines || {};
    var tl = gsap.timeline({ paused: true });
    tl.set(el, { attr: { "data-pass": "design" } }, 0)
      .set(el, { attr: { "data-pass": "headline" } }, 0.4)
      .set(el, { attr: { "data-pass": "subject" } }, 0.7)
      .set({}, {}, 1);
    window.__timelines["main"] = tl;
  })();
</script>
"""


def _prepare_project(d: Path, design_dir: Path, proj: Path) -> None:
    render = repo_root() / "render"
    shutil.copytree(render / "brand", proj / "kit" / "brand")
    (proj / "kit" / "vendor").mkdir(parents=True, exist_ok=True)
    shutil.copy2(render / "vendor" / "gsap.min.js", proj / "kit" / "vendor" / "gsap.min.js")
    shutil.copytree(design_dir, proj, dirs_exist_ok=True)
    idx = proj / "index.html"
    s = idx.read_text(encoding="utf-8")
    if 'data-composition-id="main"' not in s:
        raise ThumbError(f"{design_dir.name}: root needs data-composition-id=\"main\"")
    if "__timelines" in s:
        raise ThumbError(f"{design_dir.name}: thumbnail composition is static; remove __timelines")
    if "gsap.min.js" not in s:
        s = s.replace("</head>", '<script src="kit/vendor/gsap.min.js"></script>\n</head>', 1)
    s = s.replace("</head>", PASS_CSS + "</head>", 1).replace("</body>", PASS_JS + "</body>", 1)
    idx.write_text(s, encoding="utf-8", newline="\n")


def build_design(d: Path, name: str, td: Path) -> Path:
    cli = find_cli()
    if cli is None:
        raise ThumbError("HyperFrames CLI not found (set HYPERFRAMES_CLI)")
    design_dir = td / "designs" / name
    if not (design_dir / "index.html").exists():
        raise ThumbError(f"no designs/{name}/index.html")
    with tempfile.TemporaryDirectory(prefix="cog_thumb_") as tmp:
        proj = Path(tmp) / "proj"
        proj.mkdir()
        _prepare_project(d, design_dir, proj)
        snaps = Path(tmp) / "snaps"
        at = ",".join(str(t) for t in PASSES.values())
        p = subprocess.run(
            [*cli_cmd(cli), "snapshot", str(proj), "--at", at, "--no-end", "--output", str(snaps), "--zoom", f"0,0,{W},{H}", "--zoom-scale", "2"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=600,
        )
        pngs = sorted(snaps.glob("frame-*.png"))
        if p.returncode or len(pngs) < 3:
            raise ThumbError(f"snapshot failed for design {name}: {(p.stderr or p.stdout)[-600:]}")
        from PIL import Image

        img = Image.open(pngs[0]).convert("RGB").resize((OUT_W, OUT_H), Image.LANCZOS)
        out = td / f"thumbnail_{name}.jpg"
        q = 92
        while True:
            img.save(out, "JPEG", quality=q, optimize=True, progressive=True)
            if out.stat().st_size <= MAX_BYTES or q <= 70:
                break
            q -= 4
        masks = td / "masks"
        masks.mkdir(exist_ok=True)
        for png, kind in zip(pngs[1:3], ("headline", "subject")):
            Image.open(png).convert("L").resize((W // 4, H // 4), Image.BILINEAR).save(masks / f"{name}_{kind}.png")
    return out


def build(eid: str, only: str | None = None) -> list[Path]:
    d, td = episode_dir(eid), tdir(eid)
    spec = load_spec(eid)
    done = [build_design(d, v["name"], td) for v in spec["designs"] if not only or v["name"] == only]
    pv = td / f"thumbnail_{picked(spec)['name']}.jpg"
    if pv.exists():
        shutil.copyfile(pv, td / "thumbnail.jpg")
    return done


def _lum(img) -> np.ndarray:
    a = np.asarray(img.convert("RGB"), dtype=np.float64) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    return 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]


def _colourfulness(img) -> float:
    a = np.asarray(img.convert("RGB"), dtype=np.float64)
    rg, yb = a[..., 0] - a[..., 1], 0.5 * (a[..., 0] + a[..., 1]) - a[..., 2]
    return float(np.hypot(rg.std(), yb.std()) + 0.3 * np.hypot(rg.mean(), yb.mean()))


def dhash(img) -> int:
    g = np.asarray(img.convert("L").resize((9, 8)), dtype=np.int16)
    bits = (g[:, 1:] > g[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def colour_signature(im) -> str:
    raw = im.convert("RGB").resize((64, 64)).tobytes()
    bins = [0] * 64
    for i in range(0, len(raw), 3):
        bins[(raw[i] >> 6) * 16 + (raw[i + 1] >> 6) * 4 + (raw[i + 2] >> 6)] += 1
    n = len(raw) / 3 or 1.0
    return "".join(f"{min(255, round(c / n * 255)):02x}" for c in bins)


def colour_overlap(a: str, b: str) -> float:
    va = [int(a[i : i + 2], 16) for i in range(0, len(a), 2)]
    vb = [int(b[i : i + 2], 16) for i in range(0, len(b), 2)]
    return sum(min(x, y) for x, y in zip(va, vb)) / max(1, min(sum(va), sum(vb)))


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def mask_box(path: Path) -> tuple[float, float, float, float] | None:
    from PIL import Image

    if not path.exists():
        return None
    a = np.asarray(Image.open(path).convert("L"), dtype=np.uint8)
    ys, xs = np.nonzero(a > 24)
    if len(xs) < 20:
        return None
    h, w = a.shape
    return xs.min() / w, ys.min() / h, (xs.max() + 1) / w, (ys.max() + 1) / h


def video_frames(d: Path, size=(72, 128)) -> np.ndarray | None:
    for rel in ("render/final.mp4", "render/picture.mp4"):
        v = d / rel
        if v.exists():
            p = subprocess.run(
                ["ffmpeg", "-v", "error", "-i", str(v), "-vf", f"fps=2,scale={size[0]}:{size[1]},format=gray", "-f", "rawvideo", "-"],
                capture_output=True,
                timeout=300,
            )
            if p.returncode == 0 and p.stdout:
                n = len(p.stdout) // (size[0] * size[1])
                return np.frombuffer(p.stdout[: n * size[0] * size[1]], dtype=np.uint8).reshape(n, size[1], size[0])
    return None


def max_frame_corr(img, frames: np.ndarray, text_box=None) -> float:
    g = np.asarray(img.convert("L").resize((frames.shape[2], frames.shape[1])), dtype=np.float64)
    keep = np.ones_like(g, dtype=bool)
    if text_box:
        x0, y0, x1, y1 = text_box
        keep[int(y0 * g.shape[0]) : int(y1 * g.shape[0]) + 1, int(x0 * g.shape[1]) : int(x1 * g.shape[1]) + 1] = False
    a = g[keep] - g[keep].mean()
    best = 0.0
    for f in frames:
        b = f.astype(np.float64)[keep]
        b = b - b.mean()
        den = np.sqrt((a * a).sum() * (b * b).sum())
        if den > 0:
            best = max(best, float((a * b).sum() / den))
    return best


def other_thumbnails(eid: str) -> list[Path]:
    root = repo_root()
    own_dir = episode_dir(eid).resolve()
    ep_root = root / "episodes"
    found = list(ep_root.glob(f"*/{THUMBNAIL_DIR}/thumbnail.jpg"))
    return [p for p in found if p.parent.parent.resolve() != own_dir]


def check(eid: str) -> dict:
    from PIL import Image

    d, td = episode_dir(eid), tdir(eid)
    path = td / "thumbnail.jpg"
    checks: list[dict] = []
    deferred: list[str] = []

    def add(cid, severity, ok, value, want):
        checks.append({"id": cid, "category": "thumbnail", "severity": severity, "ok": bool(ok), "value": value, "want": want, "detail": ""})

    if not path.exists():
        add("thumbnail_exists", "blocker", False, "missing", f"{THUMBNAIL_DIR}/thumbnail.jpg (cog-thumb build)")
        return {"file": str(path), "verdict": "fail", "checks": checks}

    spec = load_spec(eid)
    v = picked(spec)
    designs = spec["designs"]

    raw = path.read_bytes()
    add("format", "blocker", raw[:3] == b"\xff\xd8\xff" or raw[:8] == b"\x89PNG\r\n\x1a\n", "jpeg/png" if raw[:2] in (b"\xff\xd8", b"\x89P") else "other", "JPEG or PNG")
    img = Image.open(path).convert("RGB")
    w, h = img.size
    add("aspect_9x16", "blocker", abs(w / h - 9 / 16) < 0.01, f"{w}x{h}", "9:16")
    add("resolution", "major", 1080 <= w <= 2160, w, "1080-2160 px wide")
    add("file_size", "major", len(raw) <= MAX_BYTES, f"{len(raw) / 1048576:.2f} MiB", "<= 2 MiB")

    renders = {x["name"]: td / f"thumbnail_{x['name']}.jpg" for x in designs}
    add("design_rendered", "blocker", len(designs) >= 1 and all(p.exists() for p in renders.values()), f"{sum(p.exists() for p in renders.values())}/{len(designs)} rendered", "all declared designs rendered")
    scaffolds = [
        x["name"]
        for x in designs
        if (td / "designs" / x["name"] / "index.html").exists()
        and sha256(td / "designs" / x["name"] / "index.html") == scaffold_hash(x["name"], eid)
    ]
    add("designed_not_scaffold", "blocker", not scaffolds, scaffolds or "designed", "custom design replaces scaffold")

    words = [x for line in v.get("headline", []) for x in line.split()]
    add("headline_words", "major", 1 <= len(words) <= MAX_WORDS, len(words), f"1-{MAX_WORDS} words")
    add("headline_lines", "major", 1 <= len(v.get("headline", [])) <= MAX_LINES and all(len(x) <= MAX_LINE_CHARS for x in v.get("headline", [])), [len(x) for x in v.get("headline", [])], f"<= {MAX_LINES} lines of <= {MAX_LINE_CHARS} chars")

    tb = mask_box(td / "masks" / f"{v['name']}_headline.png")
    add("headline_marked", "major", tb is not None, "found" if tb else "missing", 'data-thumb="headline"')
    if tb:
        add("text_safe_zone", "major", tb[1] >= TEXT_TOP and tb[3] <= TEXT_BOTTOM, f"y {tb[1]:.0%}-{tb[3]:.0%}", f"y {TEXT_TOP:.0%}-{TEXT_BOTTOM:.0%}")
        small = img.resize((180, 320))
        L = _lum(small)
        y0, y1 = int(tb[1] * 320), max(int(tb[3] * 320), int(tb[1] * 320) + 2)
        x0, x1 = int(tb[0] * 180), max(int(tb[2] * 180), int(tb[0] * 180) + 2)
        band = L[y0:y1, x0:x1]
        add("legible_at_shelf_size", "major", float(band.std()) >= 0.18, round(float(band.std()), 3), "headline luminance std >= 0.18 at 180w")

    sb = mask_box(td / "masks" / f"{v['name']}_subject.png")
    add("subject_marked", "major", sb is not None, "found" if sb else "missing", 'data-thumb="subject"')
    if sb:
        area = (sb[2] - sb[0]) * (sb[3] - sb[1])
        add("subject_dominant", "major", area >= SUBJECT_MIN_AREA, f"{area:.0%}", f"subject box >= {SUBJECT_MIN_AREA:.0%}")
        L = _lum(img.resize((270, 480)))
        x0, y0, x1, y1 = int(sb[0] * 270), int(sb[1] * 480), int(sb[2] * 270), int(sb[3] * 480)
        inner = L[y0:y1, x0:x1]
        ring = np.concatenate([
            L[max(y0 - 40, 0) : y0, x0:x1].ravel(),
            L[y1 : y1 + 40, x0:x1].ravel(),
            L[y0:y1, max(x0 - 30, 0) : x0].ravel(),
            L[y0:y1, x1 : x1 + 30].ravel(),
        ])
        sep = (abs(float(inner.mean()) - float(ring.mean())) + abs(float(inner.std()) - float(ring.std()))) if ring.size and inner.size else 0.0
        add("subject_stands_out", "major", sep >= 0.06, round(sep, 3), "separation >= 0.06")

    L = _lum(img)
    add("brightness", "major", 0.06 <= float(L.mean()) <= 0.80, round(float(L.mean()), 3), "mean luminance 0.06-0.80")
    add("contrast", "major", float(L.std()) >= 0.12, round(float(L.std()), 3), "luminance std >= 0.12")
    sq = _lum(img.resize((27, 48)))
    add("squint_read", "major", float(sq.std()) >= 0.12, round(float(sq.std()), 3), "luminance std >= 0.12 at 27x48")
    col = _colourfulness(img)
    add("colourfulness", "minor", col >= 25, round(col, 1), ">= 25")

    frames = video_frames(d)
    if frames is not None:
        corr = max_frame_corr(img, frames, tb)
        add("not_a_frame", "blocker", corr < FRAME_CORR_MAX, round(corr, 3), f"correlation < {FRAME_CORR_MAX}")
    else:
        add("not_a_frame", "major", True, "deferred", "re-run cog-thumb check once render/final.mp4 exists")
        deferred.append("not_a_frame")

    mine, my_col = dhash(img), colour_signature(img)
    dists, overlaps = [], []
    for p in other_thumbnails(eid):
        try:
            with Image.open(p) as other:
                dists.append(hamming(mine, dhash(other)))
                overlaps.append(colour_overlap(my_col, colour_signature(other)))
        except OSError:
            continue
    ok = not dists or (min(dists) >= REPEAT_MIN_BITS and max(overlaps) < REPEAT_MAX_OVERLAP)
    add(
        "not_repeated",
        "minor",
        ok,
        {"min_bits": min(dists), "max_colour_overlap": round(max(overlaps), 3)} if dists else "first",
        f">= {REPEAT_MIN_BITS} bits dHash and < {REPEAT_MAX_OVERLAP:.0%} overlap",
    )

    write_preview(td, spec)
    failed = [c for c in checks if not c["ok"]]
    verdict = "fail" if any(c["severity"] in ("blocker", "major") for c in failed) else "pass"
    rep = {
        "file": str(path.relative_to(repo_root())).replace("\\", "/"),
        "design": v["name"],
        "thumbnail_sha256": sha256(path),
        "verdict": verdict,
        "deferred": deferred,
        "checks": checks,
    }
    (td / "thumbnail_report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    return rep


def write_preview(td: Path, spec: dict) -> None:
    from PIL import Image, ImageDraw

    ds = [x for x in spec["designs"] if (td / f"thumbnail_{x['name']}.jpg").exists()]
    if not ds:
        return
    col_w = 360 + 20 + 180
    sheet = Image.new("RGB", (20 + len(ds) * (col_w + 30) + 360 + 20, 40 + 640 + 30), (17, 17, 17))
    dr = ImageDraw.Draw(sheet)
    x = 20
    for v in ds:
        im = Image.open(td / f"thumbnail_{v['name']}.jpg").convert("RGB")
        sheet.paste(im.resize((360, 640)), (x, 40))
        sheet.paste(im.resize((180, 320)), (x + 380, 40))
        dr.text((x, 12), f"{v['name']} (360w / 180w shelf)", fill=(230, 230, 230))
        x += col_w + 30
    pick = td / "thumbnail.jpg"
    if pick.exists():
        sheet.paste(Image.open(pick).convert("RGB").resize((360, 640)), (x, 40))
        dr.text((x, 12), "thumbnail.jpg", fill=(230, 230, 230))
    sheet.save(td / "preview.jpg", "JPEG", quality=88)


def main() -> int:
    ap = argparse.ArgumentParser(description="Cog & Code 1-design custom coded thumbnail tool")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("init", "build", "check"):
        p = sub.add_parser(name)
        p.add_argument("episode")
        p.add_argument("--json", action="store_true")
        if name == "build":
            p.add_argument("--design")
    a = ap.parse_args()
    try:
        if a.cmd == "init":
            print(init(a.episode))
            return 0
        if a.cmd == "build":
            for p in build(a.episode, a.design):
                print(p)
            return 0
        rep = check(a.episode)
    except ThumbError as exc:
        print(f"thumb: {exc}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(rep, indent=1))
    else:
        for c in rep["checks"]:
            print(f"  {'ok  ' if c['ok'] else 'FAIL'} {c['id']:<22} {str(c['value'])[:28]:<28} want {c['want']}")
        print(f"thumbnail: {rep['verdict'].upper()}")
    return 0 if rep["verdict"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
