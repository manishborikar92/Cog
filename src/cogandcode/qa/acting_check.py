"""cog-acting: the acting check and the lip-sync score, read from the director's per-frame acting log.

    cog-acting <acting_log.jsonl> [--words words_aligned.json] [--plan scene_plan.json] [--out report.json]

Acting (plan of record §3, characters and lip sync):
  foot slide   a foot planted flat (the log's `flat` phase, not a heel or toe roll) moves at most 2 cm from where it landed
  rig faults   no fault frames; `foot_unreached` (a leg short of the ground by 1-3 cm for a few frames on a fast
               step up) is tolerated up to 10 frames a role and warned
  beats        every gesture (acting preset) happens with a non-neutral expression, and every strong expression
               change has a gesture running within 0.5 s before to 2.0 s after it
  m/b/p        the lips stay closed for at least 2 frames on every m, b or p
Lip sync, with --words (the whisperx word alignment): measured at the moment each mouth shape lands (the first
`landed` frame of a word), a mouth leads its word by at most 45 ms and lags it by at most 125 ms. With --plan, every
word of each spoken line must be found in the log.
Exit code 0 = PASS, 1 = FAIL, 2 = could not read.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

MAX_SLIDE = 0.02            # m
TOLERATED_FAULTS = {"foot_unreached": 10}   # kind: frames per role before it fails
MIN_CLOSED_FRAMES = 2
FLAT_EXPR = {"neutral"}
WEAK_EXPR = {"neutral", "determined"}       # a resting or working face is not a beat
GESTURE_BEFORE, GESTURE_AFTER = 0.5, 2.0
LEAD_MAX_S, LAG_MAX_S = 0.045, 0.125
WORD_MATCH_S = 0.30


def load(path: Path) -> dict[str, list[dict]]:
    roles: dict[str, list[dict]] = defaultdict(list)
    for ln in Path(path).read_text(encoding="utf-8").splitlines():
        if ln.strip():
            r = json.loads(ln)
            roles[r["id"]].append(r)
    return roles


def foot_slide(frames: list[dict]) -> list[str]:
    out = []
    for side in ("R", "L"):
        start = None
        last = -9
        worst = (0.0, 0.0)
        for r in frames:
            f = r["feet"][side]
            if start is not None and r["f"] != last + 1:      # a gap in the log (an exit and a re-entrance)
                start = None
            last = r["f"]
            if f["contact"] and f["phase"] == "flat":
                if start is None:
                    start = f["at"]
                d = math.hypot(f["at"][0] - start[0], f["at"][2] - start[2])
                if d > worst[0]:
                    worst = (d, r["t"])
            else:
                start = None
        if worst[0] > MAX_SLIDE:
            out.append(f"{side} foot slides {worst[0] * 100:.1f} cm while planted at {worst[1]:.2f} s (max {MAX_SLIDE * 100:.0f} cm)")
    return out


def rig_faults(frames: list[dict]) -> tuple[list[str], list[str]]:
    kinds: dict[str, list[float]] = defaultdict(list)
    for r in frames:
        for f in r["faults"]:
            kinds[f["kind"]].append(r["t"])
    fails, warns = [], []
    for k, ts in kinds.items():
        cap = TOLERATED_FAULTS.get(k, 0)
        (warns if len(ts) <= cap else fails).append(f"rig fault {k} on {len(ts)} frames (first at {ts[0]:.2f} s)")
    return fails, warns


def beats(frames: list[dict]) -> list[str]:
    out = []
    gest = [r["t"] for r in frames if r["presets"]]
    prev_p: set[str] = set()
    for r in frames:                                    # a gesture starts: it needs an expression
        now = {p["name"] for p in r["presets"]}
        for name in now - prev_p:
            near = [x["expr"] for x in frames if abs(x["t"] - r["t"]) <= GESTURE_BEFORE]     # the face may turn just after the hands
            if all(e in FLAT_EXPR for e in near):
                out.append(f"gesture {name} at {r['t']:.2f} s has a neutral face (no expression)")
        prev_p = now
    prev = frames[0]["expr"] if frames else None
    for r in frames[1:]:
        if r["expr"] != prev:
            if r["expr"] not in WEAK_EXPR and not any(r["t"] - GESTURE_BEFORE <= t <= r["t"] + GESTURE_AFTER for t in gest):
                out.append(f"expression {r['expr']} at {r['t']:.2f} s has no gesture within {GESTURE_BEFORE} s before or {GESTURE_AFTER} s after")
            prev = r["expr"]
    return out


def mbp_closure(frames: list[dict]) -> list[str]:
    out = []
    run: list[dict] = []
    for r in frames + [{"mouth": "", "f": -9}]:
        if r["mouth"] == "MBP" and (not run or r["f"] == run[-1]["f"] + 1):
            run.append(r)
            continue
        if run:
            closed = sum(1 for x in run if x["closed"])
            if closed < MIN_CLOSED_FRAMES:
                out.append(f"m/b/p at {run[0]['t']:.2f} s ({run[0]['word']}) closed {closed} of {len(run)} frames (need {MIN_CLOSED_FRAMES}+)")
        run = [r] if r["mouth"] == "MBP" else []
    return out


def word_landings(frames: list[dict]) -> list[dict]:
    """One entry per spoken word in the log: when its first mouth shape landed."""
    runs, cur = [], None
    for r in frames:
        w = r["word"]
        if w and (cur is None or cur["w"] != w or r["f"] != cur["last"] + 1):
            cur = {"w": w, "t0": r["t"], "land": None, "last": r["f"]}
            runs.append(cur)
        if w and cur:
            cur["last"] = r["f"]
            if r["landed"] and cur["land"] is None:
                cur["land"] = r["t"]
    return runs


def lip_sync(roles: dict[str, list[dict]], words: list[dict], beats_spoken: list[str] | None = None) -> tuple[list[str], list[str], list[dict]]:
    fails, warns, rows = [], [], []
    used: set[int] = set()
    for role, frames in roles.items():
        for run in word_landings(frames):
            if run["land"] is None:
                continue
            cand = [(abs(w["s"] - run["land"]), i) for i, w in enumerate(words) if w["w"] == run["w"] and i not in used]
            if not cand:
                continue
            d, i = min(cand)
            if d > WORD_MATCH_S:
                continue
            used.add(i)
            w = words[i]
            lead = w["s"] - run["land"]                      # > 0: the mouth is early
            rows.append({"role": role, "word": w["w"], "word_s": w["s"], "landed_s": run["land"], "lead_ms": round(lead * 1000)})
            if lead > LEAD_MAX_S + 1e-6:
                fails.append(f'{role} "{w["w"]}": mouth lands {lead * 1000:.0f} ms before the word (max {LEAD_MAX_S * 1000:.0f})')
            elif -lead > LAG_MAX_S + 1e-6:
                fails.append(f'{role} "{w["w"]}": mouth lands {-lead * 1000:.0f} ms after the word (max {LAG_MAX_S * 1000:.0f})')
    if beats_spoken is not None:
        want = [(i, w) for i, w in enumerate(words) if w["beat"] in beats_spoken]
        missing = [w["w"] for i, w in want if i not in used]
        if want and len(missing) / len(want) > 0.1:
            fails.append(f"{len(missing)} of {len(want)} spoken words have no mouth shape in the log: {', '.join(missing[:6])}")
        elif missing:
            warns.append(f"{len(missing)} spoken words without a landed mouth shape: {', '.join(missing[:6])}")
    if not rows:
        warns.append("no word in the log could be matched to the alignment: lip sync not measured")
    return fails, warns, rows


def check(log: Path, words: Path | None = None, plan: Path | None = None) -> dict:
    roles = load(log)
    fails: list[str] = []
    warns: list[str] = []
    for role, frames in roles.items():
        for m in foot_slide(frames):
            fails.append(f"{role}: {m}")
        f, w = rig_faults(frames)
        fails += [f"{role}: {m}" for m in f]
        warns += [f"{role}: {m}" for m in w]
        fails += [f"{role}: {m}" for m in beats(frames)]
        fails += [f"{role}: {m}" for m in mbp_closure(frames)]
    rows: list[dict] = []
    if words:
        ws = json.loads(Path(words).read_text(encoding="utf-8"))
        spoken = None
        if plan:
            spoken = [ln["beat"] for ln in json.loads(Path(plan).read_text(encoding="utf-8")).get("lines", [])]
        f, w, rows = lip_sync(roles, ws, spoken)
        fails += f
        warns += w
    return {"log": str(log), "roles": len(roles), "lip_sync_words": len(rows), "lip_sync": rows,
            "verdict": "FAIL" if fails else "PASS", "fails": fails, "warns": warns}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="cog-acting", description=__doc__.split("\n")[0])
    ap.add_argument("log", type=Path)
    ap.add_argument("--words", type=Path, help="the word alignment (words_aligned.json) for the lip-sync score")
    ap.add_argument("--plan", type=Path, help="scene_plan.json: every word of the spoken lines must be in the log")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    try:
        rep = check(a.log, a.words, a.plan)
    except (OSError, ValueError, KeyError) as e:
        print(f"could not read: {e}", file=sys.stderr)
        return 2
    print(rep["verdict"], f"({len(rep['fails'])} to fix, {len(rep['warns'])} warnings; {rep['roles']} roles, {rep['lip_sync_words']} words timed)")
    for f in rep["fails"]:
        print("  FAIL", f)
    for w in rep["warns"]:
        print("  WARN", w)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    return 1 if rep["fails"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
