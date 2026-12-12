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
            if side == "south":
                pts = [k["pos"]] + ([[a + d for a, d in zip(k["pos"], k["drift"])]] if "drift" in k else [])
                if any(p[2] >= 0 for p in pts):
                    fails.append(f"{tag}: camera crosses the line of action (z >= 0)")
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
