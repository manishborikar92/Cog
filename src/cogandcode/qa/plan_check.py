"""plan_check: validate a stage 4b scene and camera plan before anything is built.

    python -m cogandcode.qa.plan_check episodes/<id>/04_script/scene_plan.json

Checks (docs/proposals/2026-12-11-continuity-and-camera.md, sections 5.3-5.6):
  scenes      contiguous, cover the film, transitions from the allowed list (at most 2 dissolves)
  camera      keys in order; moves >= 0.8 s (shorter moves brake too hard to land smoothly); holds 0.5-3.5 s (time-change holds up to 7 s);
              no cut inside a scene (one key list per scene)
  landings    a key that serves a word lands 0.2-1.5 s before the word and is still held when it is said
  line        the camera stays on its scene's side of the line of action
  time        every time-of-day change happens inside a declared time change, and a relight or
              lapse happens inside a camera hold (the camera does not fly during it)
  blocking    no character jumps (segments join where the last one ended); appearing after a gap needs
              "enter", disappearing needs "exit"; walking speed <= 2.6 m/s
  pan speed   a move turns the view at most 1.2 horizontal fields of view a second on average (warn above 0.6);
              the measured motion gate is the judge of real image speed
  rate        framing changes per minute (landings + cuts): warn below 18
  text        on-screen text held for 1.0 s + 0.3 s a word: warn if shorter
Exit code 0 = PASS (warnings allowed), 1 = FAIL.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ALLOWED_IN = {"start", "continuous", "cut_on_action", "relight", "lapse", "push_through", "wipe", "match_cut", "dissolve", "rewind"}
MIN_MOVE, MIN_HOLD, MAX_HOLD, MAX_LAPSE_HOLD = 0.8, 0.5, 3.5, 7.0   # a move eases out over >= 12 frames
LAND_MIN, LAND_MAX = 0.2, 1.5          # seconds before the word
MAX_WALK = 2.6                          # m/s
ASPECT = 9 / 16                         # vertical delivery


def _hfov(vfov: float) -> float:
    return math.degrees(2 * math.atan(math.tan(math.radians(vfov) / 2) * ASPECT))


def _angle(a: list[float], b: list[float]) -> float:
    na, nb = math.hypot(*a), math.hypot(*b)
    return math.degrees(math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b)) / (na * nb)))))


def _words(plan_path: Path, plan: dict) -> dict[str, float]:
    p = plan_path.parent.parent / plan["words"]
    out: dict[str, float] = {}
    for w in json.loads(p.read_text(encoding="utf-8")):
        out.setdefault(f'{w["beat"]}:{w["w"]}', w["s"])
    return out


# ---------------------------------------------------------------- characters against buildings (set footprints)
BODY_R = 0.25          # a character's half-width on the ground, metres
# house_victorian in its own frame (porch toward +x): the solid body; the porch floor (0.6 m up, walkable only at
# height >= 0.5); the front steps, walkable at any height. Kept in step with render/v5/director/sets/pieces.js.
HOUSE_BODY = (-5.6, 5.6, -5.1, 5.1)
HOUSE_PORCH = (5.5, 8.35, -5.4, 5.4)
HOUSE_STEPS = (7.6, 9.4, -1.0, 1.0)


def _present(piece: dict, t: float) -> bool:
    """A piece is in the world unless its events (or "present": false) say it is gone; transitions count as there."""
    on = piece.get("present", True) is not False
    for e in sorted(piece.get("events", []), key=lambda e: e["t0"]):
        if t < e["t0"]:
            break
        if t < e.get("t1", e["t0"] + 0.3):
            return True
        on = e["do"] == "enter"
    return on


def _local(pt, at, ry_deg):
    x, z = pt[0] - at[0], pt[1] - at[1]
    c, s = math.cos(math.radians(ry_deg)), math.sin(math.radians(ry_deg))
    return x * c - z * s, x * s + z * c


def _inside(r, x, z, pad=BODY_R):
    return r[0] - pad <= x <= r[1] + pad and r[2] - pad <= z <= r[3] + pad


def solids(plan: dict) -> list[tuple[str, dict, callable]]:
    """Every building-like piece as (name, piece, hit(x, z, y) -> bool)."""
    out = []
    for p in plan.get("set", {}).get("pieces", []):
        if p["type"] == "house_victorian":
            at, ry = p["at"], p.get("ry", 0)
            def hit(x, z, y, at=at, ry=ry):
                lx, lz = _local((x, z), at, ry)
                if _inside(HOUSE_BODY, lx, lz):
                    return True
                return _inside(HOUSE_PORCH, lx, lz) and y < 0.5 and not _inside(HOUSE_STEPS, lx, lz, 0)
            out.append((p["id"], p, hit))
        elif p["type"] == "kenney":
            for k, it in enumerate(p.get("items", [])):
                tree = "tree" in it["model"]
                half = it.get("footprint_r", p.get("footprint_r", 0.5 if tree else 0.45 * (it.get("height") or p.get("height") or 8)))
                def hit(x, z, y, c=it["at"], h=half):
                    return abs(x - c[0]) <= h + BODY_R and abs(z - c[1]) <= h + BODY_R
                out.append((f'{p["id"]}:{it["model"]}#{k}', p, hit))
    return out


def building_overlaps(plan: dict, step: float = 0.1) -> list[str]:
    """Where a character's blocking puts it inside a building that is there at that moment."""
    found = []
    sol = solids(plan)
    for who, segs in plan.get("blocking", {}).items():
        for sg in segs:
            n = max(1, int(math.ceil((sg["t1"] - sg["t0"]) / step)))
            a = sg.get("at") or sg["from"]
            b = sg.get("at") or sg["to"]
            y = sg.get("y", 0)
            y0, y1 = (y if isinstance(y, list) else (y, y))
            hit_at = None
            for i in range(n + 1):
                u = i / n
                t = sg["t0"] + u * (sg["t1"] - sg["t0"])
                x, z, yy = a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1]), y0 + u * (y1 - y0)
                for name, piece, hit in sol:
                    if _present(piece, t) and hit(x, z, yy):
                        hit_at = (t, name, x, z)
                        break
                if hit_at:
                    break
            if hit_at:
                t, name, x, z = hit_at
                found.append(f"{who} {sg['t0']}-{sg['t1']}: inside {name} at {t:.2f} s ({x:.1f}, {z:.1f}); route the walk round it or move the mark")
    return found


# ---------------------------------------------------------------- line of action, prop jumps, pops
def _on_side(side: str, p) -> bool:
    """The camera is on its scene's side: south z < 0, north z > 0, west x < 0, east x > 0."""
    return {"south": p[2] < 0, "north": p[2] > 0, "west": p[0] < 0, "east": p[0] > 0}.get(side, True)


def line_crossings(plan: dict) -> list[str]:
    """The camera stays on its scene's side of the line of action, on every key, drift and move between keys, and a
    cut between scenes does not flip the side (unless the transition hides it)."""
    out = []
    scenes = plan["scenes"]
    for s in scenes:
        side = s.get("line_of_action", {}).get("camera_side")
        if not side:
            continue
        keys = s["camera"]
        pts = []
        for i, k in enumerate(keys):
            pts.append((k["t"], k["pos"]))
            if "drift" in k:
                end = [a + d for a, d in zip(k["pos"], k["drift"])]
                pts.append((k["t"] + k.get("hold", 0), end))
        for i in range(len(pts) - 1):                         # a straight run between points, sampled
            for u in (0.25, 0.5, 0.75):
                pts.append((pts[i][0], [a + u * (b - a) for a, b in zip(pts[i][1], pts[i + 1][1])]))
        for t, p in pts:
            if not _on_side(side, p):
                out.append(f'{s["id"]} @{t:.2f}: the camera crosses the line of action ({side} side only) at {[round(v, 2) for v in p]}')
                break
    hidden = {"dissolve", "wipe", "push_through", "relight", "lapse", "rewind", "start"}
    for a, b in zip(scenes, scenes[1:]):
        sa, sb = (x.get("line_of_action", {}).get("camera_side") for x in (a, b))
        if sa and sb and sa != sb and b["transition_in"]["type"] not in hidden:
            out.append(f'{a["id"]} -> {b["id"]}: the cut jumps the line of action ({sa} to {sb}); use a dissolve, a wipe or a push-through')
    return out


def prop_jumps(plan: dict) -> list[str]:
    """A prop placed at a point moves to the next point at no more than walking pace."""
    out = []
    for who, a in plan.get("acting", {}).items():
        for pr in a.get("props", []):
            pts = [(e["t"], e["at"]) for e in pr.get("events", []) if isinstance(e.get("at"), list)]
            for (t0, p0), (t1, p1) in zip(pts, pts[1:]):
                v = math.dist(p0, p1) / max(1e-6, t1 - t0)
                if v > MAX_WALK:
                    out.append(f'{who} prop {pr["id"]} jumps {math.dist(p0, p1):.1f} m in {t1 - t0:.2f} s ({v:.1f} m/s, max {MAX_WALK}) at {t1}')
    return out


def _visible(plan: dict, role: str, t: float) -> bool:
    return any(sg["t0"] - 1e-6 <= t <= sg["t1"] + 1e-6 for sg in plan.get("blocking", {}).get(role, []))


def pops(plan: dict) -> list[str]:
    """Nothing pops: a set piece enters or exits with a `how`; a carried prop appears while its holder is on screen;
    a resting prop that shows up mid-film says why (`cause` or `note`)."""
    out = []
    for p in plan.get("set", {}).get("pieces", []):
        for e in p.get("events", []):
            if not e.get("how"):
                out.append(f'set piece {p["id"]}: {e["do"]} at {e["t0"]} has no "how" (a pop; say how it comes or goes)')
    cuts = [s["t0"] for s in plan["scenes"]]
    for who, a in plan.get("acting", {}).items():
        for pr in a.get("props", []):
            show = pr.get("show")
            if not show or show[0] <= 1e-6:
                continue
            if "hand" in pr:
                if not _visible(plan, who, show[0] + 0.15):
                    out.append(f'{who} prop {pr["id"]} appears at {show[0]} while {who} is not on screen')
            elif not (pr.get("cause") or pr.get("note")) and not any(abs(show[0] - c) < 0.05 for c in cuts):
                out.append(f'{who} prop {pr["id"]} pops in at {show[0]} with no cause (add "cause" or show it at a cut)')
    return out


def check(plan_path: Path) -> tuple[list[str], list[str]]:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    fails: list[str] = []
    warns: list[str] = []
    dur = plan["duration_s"]
    words = _words(plan_path, plan)
    scenes = plan["scenes"]

    # scenes and transitions
    if abs(scenes[0]["t0"]) > 1e-6 or abs(scenes[-1]["t1"] - dur) > 1e-6:
        fails.append("scenes do not cover the film")
    dissolves = 0
    for a, b in zip(scenes, scenes[1:]):
        if abs(a["t1"] - b["t0"]) > 1e-6:
            fails.append(f'{a["id"]} ends at {a["t1"]} but {b["id"]} starts at {b["t0"]}')
    for s in scenes:
        tin = s["transition_in"]["type"]
        if tin not in ALLOWED_IN:
            fails.append(f'{s["id"]}: transition "{tin}" is not on the allowed list')
        dissolves += tin == "dissolve"
        for tc in s.get("time_changes", []):
            if tc["type"] not in ALLOWED_IN:
                fails.append(f'{s["id"]}: time change "{tc["type"]}" is not on the allowed list')
    if dissolves > 2:
        fails.append(f"{dissolves} dissolves (max 2)")

    landings = cuts = 0
    for s in scenes:
        keys = s["camera"]
        cuts += s["transition_in"]["type"] in {"cut_on_action", "match_cut", "dissolve", "wipe", "push_through"}
        if abs(keys[0]["t"] - s["t0"]) > 1e-6:
            fails.append(f'{s["id"]}: the first camera key is at {keys[0]["t"]}, not at the scene start {s["t0"]}')
        side = s.get("line_of_action", {}).get("camera_side")
        for i, k in enumerate(keys):
            tag = f'{s["id"]} key@{k["t"]}'
            hold = 0 if k.get("pass") else k.get("hold", 0)
            end = k["t"] + hold
            if not k.get("pass") and i > 0:
                landings += 1
                lim = MAX_LAPSE_HOLD if k.get("lapse") or i == len(keys) - 1 and s is scenes[-1] else MAX_HOLD
                if not MIN_HOLD <= hold <= lim + 1e-6:
                    fails.append(f"{tag}: hold {hold:.2f} s outside {MIN_HOLD}-{lim} s")
            nxt = keys[i + 1]["t"] if i + 1 < len(keys) else s["t1"]
            if end > nxt + 1e-6:
                fails.append(f"{tag}: the hold runs past the next key or the scene end")
            if i + 1 < len(keys) and not k.get("pass") and keys[i + 1]["t"] - end < MIN_MOVE - 1e-6:
                fails.append(f"{tag}: the move to the next key takes {keys[i + 1]['t'] - end:.2f} s (min {MIN_MOVE})")
            if i + 1 < len(keys):
                n = keys[i + 1]
                p0 = k["pos"] if k.get("pass") else [a + d for a, d in zip(k["pos"], k.get("drift", [0, 0, 0]))]
                l0 = k["look"] if k.get("pass") else k.get("look_end", k["look"])   # where the hold ends
                d0 = [b - a for a, b in zip(p0, l0)]
                d1 = [b - a for a, b in zip(n["pos"], n["look"])]
                rate = _angle(d0, d1) / max(1e-6, n["t"] - end) / _hfov((k["fov"] + n["fov"]) / 2)
                if rate > 1.2:
                    fails.append(f"{tag}: the move to {n['t']} turns {rate:.2f} fields of view a second (max 1.2: a whip; cut on an action instead)")
                elif rate > 0.6:
                    warns.append(f"{tag}: the move to {n['t']} turns {rate:.2f} fields of view a second (a swoop)")
            if "word" in k:
                ws = words.get(k["word"])
                if ws is None:
                    fails.append(f'{tag}: word {k["word"]} not found')
                else:
                    lead = ws - k["t"]
                    if not LAND_MIN - 1e-6 <= lead <= LAND_MAX:
                        fails.append(f'{tag}: lands {lead:+.2f} s before "{k["word"]}" (want {LAND_MIN}-{LAND_MAX})')
                    if end < ws:
                        fails.append(f'{tag}: leaves before "{k["word"]}" is said')
        # time changes that need a held camera
        holds = [(k["t"], k["t"] + k.get("hold", 0)) for k in keys if not k.get("pass")]
        for tc in s.get("time_changes", []):
            if tc["type"] in {"relight", "lapse"} and not any(a - 1e-6 <= tc["t0"] and tc["t1"] <= b + 1e-6 for a, b in holds):
                fails.append(f'{s["id"]}: {tc["type"]} {tc["t0"]}-{tc["t1"]} is not inside a camera hold')

    # time of day changes only inside declared time changes
    windows = [(tc["t0"], tc["t1"]) for s in scenes for tc in s.get("time_changes", [])]
    tod = plan["world"]["tod"]
    for a, b in zip(tod, tod[1:]):
        if a["state"] != b["state"] and not any(w0 - 1e-6 <= a["t"] and b["t"] <= w1 + 1e-6 for w0, w1 in windows):
            fails.append(f'light changes {a["state"]} -> {b["state"]} over {a["t"]}-{b["t"]} outside any declared time change')

    # blocking continuity
    cut_times = [s["t0"] for s in scenes if s["transition_in"]["type"] != "start"]
    def ends(seg):
        if "at" in seg:
            return seg["at"], seg["at"]
        return seg["from"], seg["to"]
    for who, segs in plan["blocking"].items():
        for i, sg in enumerate(segs):
            a, b = ends(sg)
            d = math.dist(a, b) / max(1e-6, sg["t1"] - sg["t0"])
            if d > MAX_WALK:
                fails.append(f'{who} {sg["t0"]}-{sg["t1"]}: walks at {d:.1f} m/s (max {MAX_WALK})')
            prev = segs[i - 1] if i else None
            if prev and sg["t0"] < prev["t1"] - 1e-6:
                fails.append(f'{who}: segments overlap at {sg["t0"]}')
            joined = prev is not None and abs(sg["t0"] - prev["t1"]) < 1e-6
            at_cut = any(abs(sg["t0"] - c) < 1e-6 for c in cut_times)
            if joined and at_cut and "enter" in sg:
                pass                                   # a new set-up across a cut is allowed
            elif joined:
                if math.dist(ends(prev)[1], a) > 0.05:
                    fails.append(f'{who} jumps at {sg["t0"]}: {ends(prev)[1]} -> {a}')
            elif sg["t0"] > 1e-6 and "enter" not in sg:
                fails.append(f'{who} appears at {sg["t0"]} without an "enter"')
            nxt = segs[i + 1] if i + 1 < len(segs) else None
            leaves = nxt is None or nxt["t0"] - sg["t1"] > 1e-6
            if leaves and sg["t1"] < dur - 1e-6 and "exit" not in sg:
                fails.append(f'{who} disappears at {sg["t1"]} without an "exit"')

    fails.extend(building_overlaps(plan))
    fails.extend(line_crossings(plan))
    fails.extend(prop_jumps(plan))
    fails.extend(pops(plan))
    from cogandcode.qa.framing import size_problems
    fails.extend(size_problems(plan))

    rate = (landings + cuts) / dur * 60
    if rate < 18:
        warns.append(f"{landings} landings + {cuts} cuts = {rate:.1f} framing changes/min (target 18-28)")
    for o in plan["world"].get("ost", []):
        need = 1.0 + 0.3 * len(o["text"].split())
        if o["t1"] - o["t0"] < need - 1e-6:
            warns.append(f'text "{o["text"]}" shows {o["t1"] - o["t0"]:.1f} s (reading time {need:.1f} s)')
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
