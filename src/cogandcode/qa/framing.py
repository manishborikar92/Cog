"""framing: where the cast falls in the frame at every camera landing (the Python twin of `direct.mjs probe`).

    cog-framing episodes/<id>/04_script/scene_plan.json

Projects each visible character's head through the camera key (at the landing and at the end of the hold) with the
director engine's pinhole math (render/v5/director/camera.js `projectPoint`) and checks, per the plan of record §3:
  caption band  no figure's face is centred in y 0.64-0.78 (the captions live there)
  subject band  the named subject (key `focus`, or a role named in the key's `subject` text) and every big face
                (>= 5 % of frame height) sit with the face centred in y 0.22-0.60
  subject size  the named subject's face height matches the key's `size` (CU, MCU, MS, MWS, WS, EWS)
Figures with a face under 2 % of frame height (aerials, wide shots) are not judged; the motion gate and the frame
reviewer judge the rest. Exit code 0 = PASS, 1 = FAIL.
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

ASPECT = 9 / 16
SUBJECT_Y = (0.22, 0.60)
CAPTION_Y = (0.64, 0.78)
MIN_FACE = 0.02          # smaller faces are not judged
BIG_FACE = 0.05          # a face this big is a subject whether or not it is named
# face height (skull to chin) as a share of frame height, by shot size
SIZE_BANDS = {"CU": (0.16, 9.0), "MCU": (0.10, 0.22), "MS": (0.035, 0.13), "MWS": (0.015, 0.05), "WS": (0.0, 0.04), "EWS": (0.0, 0.02)}


def _sub(a, b): return [x - y for x, y in zip(a, b)]
def _dot(a, b): return sum(x * y for x, y in zip(a, b))
def _cross(a, b): return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
def _norm(a):
    n = math.sqrt(_dot(a, a)) or 1.0
    return [x / n for x in a]


def project(pos, look, fov, p, aspect: float = ASPECT):
    """Frame fractions (0,0 top left) of world point p, or None when it is behind the camera."""
    f = _norm(_sub(look, pos))
    r = _norm(_cross(f, [0, 1, 0]))
    u = _cross(r, f)
    d = _sub(p, pos)
    z = _dot(d, f)
    if z <= 1e-6:
        return None
    tn = math.tan(math.radians(fov) / 2)
    return [0.5 + _dot(d, r) / z / (tn * aspect) / 2, 0.5 - _dot(d, u) / z / tn / 2, z]


def _cast_dir() -> Path:
    from cogandcode.core.paths import repo_root
    return repo_root() / "render" / "v5" / "cast" / "cast"


def body_of(plan: dict, role: str, cast_dir: Path | None = None) -> tuple[float, float]:
    """(height in metres, heads tall) of a role, from its cast file and the plan's `vary`."""
    spec = plan.get("cast", {}).get(role, role)
    name, vary = (spec, {}) if isinstance(spec, str) else (spec["cast"], spec.get("vary", {}))
    body = {}
    f = (cast_dir or _cast_dir()) / f"{name}.json"
    if f.exists():
        body = dict(json.loads(f.read_text(encoding="utf-8")).get("body", {}))
    body.update(vary.get("body", {}))
    return float(body.get("height", 1.75)), float(body.get("heads", 4.6))


def stand_at(plan: dict, role: str, t: float):
    """(x, y, z) of a role's feet at time t from its blocking, or None when no segment covers t."""
    for sg in plan.get("blocking", {}).get(role, []):
        if sg["t0"] - 1e-9 <= t <= sg["t1"] + 1e-9:
            a = sg.get("at") or sg["from"]
            b = sg.get("at") or sg["to"]
            u = (t - sg["t0"]) / max(1e-9, sg["t1"] - sg["t0"]) if "at" not in sg else 0.0
            y = sg.get("y", 0)
            y0, y1 = (y if isinstance(y, list) else (y, y))
            return a[0] + u * (b[0] - a[0]), y0 + u * (y1 - y0), a[1] + u * (b[1] - a[1])
    return None


def key_views(k: dict):
    """The camera at the landing and at the end of the hold: [(label, t, pos, look)]."""
    land = (f'land {k["t"]}', k["t"] + 0.01, k["pos"], k["look"])
    d = k.get("drift", [0, 0, 0])
    end = (f'end {k["t"]}', k["t"] + k.get("hold", 0) - 0.01, [a + b for a, b in zip(k["pos"], d)], k.get("look_end", k["look"]))
    return [land, end] if k.get("hold") else [land]


def face_in_frame(plan: dict, role: str, t: float, pos, look, fov, cast_dir=None):
    """(face centre y, face height share, head x) of a role at t, or None when not in frame."""
    s = stand_at(plan, role, t)
    if s is None:
        return None
    h, heads = body_of(plan, role, cast_dir)
    hl = h / heads
    top = project(pos, look, fov, [s[0], s[1] + h, s[2]])
    chin = project(pos, look, fov, [s[0], s[1] + h - hl, s[2]])
    feet = project(pos, look, fov, [s[0], s[1], s[2]])
    if not top or not chin or not feet:
        return None
    if not (-0.02 < top[0] < 1.02 and feet[1] > -0.02 and top[1] < 1.02):
        return None
    return (top[1] + chin[1]) / 2, chin[1] - top[1], top[0]


def focus_role(plan: dict, k: dict, cast_dir=None) -> str | None:
    """The role a key is about: its `focus`, else the one role its `subject` text names."""
    if k.get("focus"):
        return k["focus"]
    text = k.get("subject", "").lower()
    hit = []
    for role in plan.get("blocking", {}):
        names = {role.lower()}
        spec = plan.get("cast", {}).get(role, role)
        base = spec if isinstance(spec, str) else spec["cast"]
        names.add(base.lower())
        if any(re.search(rf"\b{re.escape(n)}\b", text) for n in names if n not in ("carpenter",)):
            hit.append(role)
    return hit[0] if len(hit) == 1 else None


def landing_rows(plan: dict, cast_dir=None):
    """Yield (tag, key, role, y, face, x, is_focus, size) for every judged figure at every landing."""
    for sc in plan["scenes"]:
        for k in sc["camera"]:
            if k.get("pass"):
                continue
            foc = focus_role(plan, k, cast_dir)
            for label, t, pos, look in key_views(k):
                for role in plan.get("blocking", {}):
                    r = face_in_frame(plan, role, t, pos, look, k["fov"], cast_dir)
                    if r:
                        yield f'{sc["id"]} {label}', k, role, r[0], r[1], r[2], role == foc, k.get("size")


def size_problems(plan: dict, cast_dir=None) -> list[str]:
    out = []
    for tag, k, role, y, face, x, is_focus, size in landing_rows(plan, cast_dir):
        if is_focus and size in SIZE_BANDS and k.get("hold") and tag.split()[1] == "land":
            lo, hi = SIZE_BANDS[size]
            if not lo - 1e-9 <= face <= hi + 1e-9:
                out.append(f"{tag}: {role}'s face is {face * 100:.1f}% of the frame at {size} (want {lo * 100:.1f}-{min(hi, 1) * 100:.1f}%): "
                           "move the camera or change the size word")
    return out


def check(plan_path: Path, cast_dir=None) -> tuple[list[str], list[str]]:
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    fails: list[str] = []
    warns: list[str] = []
    for tag, k, role, y, face, x, is_focus, size in landing_rows(plan, cast_dir):
        if face < MIN_FACE:
            continue
        if CAPTION_Y[0] < y < CAPTION_Y[1]:
            fails.append(f"{tag}: {role}'s face is centred at y {y:.2f}, inside the caption band {CAPTION_Y[0]}-{CAPTION_Y[1]}")
        elif (is_focus or face >= BIG_FACE) and not SUBJECT_Y[0] <= y <= SUBJECT_Y[1]:
            fails.append(f"{tag}: {'subject ' if is_focus else 'big face '}{role} is centred at y {y:.2f} (want {SUBJECT_Y[0]}-{SUBJECT_Y[1]})")
    fails += size_problems(plan, cast_dir)
    return fails, warns


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    fails, warns = check(Path(argv[0]))
    print("FAIL" if fails else "PASS", f"({len(fails)} to fix, {len(warns)} warnings)")
    for f in fails:
        print("  FAIL", f)
    for w in warns:
        print("  WARN", w)
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
