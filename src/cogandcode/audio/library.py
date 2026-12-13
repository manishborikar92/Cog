"""Licensed, human-made sound libraries (plan of record step 5, phase 1c).

Files live in ``assets/audio/<library>/``; every file has a sidecar ``<file>.json`` (source URL, licence, download date,
optional tags and bpm). ``build_index`` writes ``assets/audio/index.json``. The pure functions below place SFX from
scene_plan sound events, plan ambience with J-cuts, and cut music on bar lines. Nothing here downloads anything.

    .venv\\Scripts\\python.exe -m cogandcode.audio.library index [--root assets/audio]
    .venv\\Scripts\\python.exe -m cogandcode.audio.library sidecar <file> --library L --url U --licence X [--origin O] [--tags a,b]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
from pathlib import Path

AUDIO_EXT = {".wav", ".ogg", ".flac", ".mp3"}
ORIGINS = ("cc0_library", "royalty_free_library")
SKIP_DIRS = {"cc0"}  # the older stem folder keeps its own sidecars; index only the new libraries

# plan sound-event kind -> tag sets tried in order (a file matches when it carries all tags of one set).
EVENT_TAGS: dict[str, list[list[str]]] = {
    "steps": [["footstep", "wood"], ["footstep"]],
    "thud": [["impact", "wood"], ["impact", "soft"], ["impact"]],
    "hit": [["impact", "heavy"], ["impact"]],
    "pop": [["cloth"], ["pop"], ["interface"]],
    "hammer": [["wood", "hit"], ["impact", "wood"], ["hammer"]],
    "rewind": [["whoosh"], ["rewind"]],
    "door": [["door"]],
}
AMBIENCE_TAGS: dict[str, list[list[str]]] = {
    "dawn birds": [["ambience", "birds"], ["birds"]],
    "day breeze": [["ambience", "wind"], ["wind"]],
    "night crickets": [["ambience", "crickets"], ["crickets"]],
    "evening breeze": [["ambience", "wind"], ["wind"]],
}
TAG_WORDS = {  # filename or folder words -> tags
    "footstep": "footstep", "footsteps": "footstep", "step": "footstep", "walk": "footstep", "wood": "wood", "wooden": "wood", "plank": "wood", "metal": "metal", "glass": "glass", "bell": "metal",
    "impact": "impact", "thud": "impact", "punch": "impact", "hit": "hit", "heavy": "heavy", "soft": "soft", "metal": "metal",
    "cloth": "cloth", "rustle": "cloth", "leather": "cloth", "door": "door", "whoosh": "whoosh", "swish": "whoosh",
    "wind": "wind", "breeze": "wind", "birds": "birds", "bird": "birds", "crickets": "crickets", "cricket": "crickets",
    "ambience": "ambience", "ambient": "ambience", "atmos": "ambience", "hammer": "hammer", "pop": "pop", "click": "interface",
    "interface": "interface", "gravel": "gravel", "grass": "grass", "stone": "stone", "bgm": "music", "music": "music",
}


# ---------------------------------------------------------------- sidecars and the index
def write_sidecar(path: Path, *, library: str, url: str, licence: str, origin: str = "cc0_library",
                  tags: list[str] | None = None, bpm: float | None = None, downloaded: str | None = None) -> Path:
    if origin not in ORIGINS:
        raise ValueError(f"origin must be one of {ORIGINS}")
    sc = {"file": path.name, "library": library, "source_url": url, "licence": licence, "origin": origin,
          "downloaded": downloaded or dt.date.today().isoformat(), "tags": sorted(set(tags or []))}
    if bpm:
        sc["bpm"] = bpm
    out = path.with_suffix(path.suffix + ".json")
    out.write_text(json.dumps(sc, indent=1), encoding="utf-8", newline="\n")
    return out


def auto_tags(rel: Path) -> list[str]:
    words = re.split(r"[^a-z]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", "/".join(rel.parts)).lower())  # impactWood -> impact wood
    return sorted({TAG_WORDS[w] for w in words if w in TAG_WORDS})


def build_index(root: Path) -> dict:
    """Scan ``root`` for audio files. A file without a valid sidecar is listed under ``unlicensed`` and never placed."""
    files, bad = [], []
    for f in sorted(root.rglob("*")):
        if f.suffix.lower() not in AUDIO_EXT or f.relative_to(root).parts[0] in SKIP_DIRS:
            continue
        rel = f.relative_to(root)
        sc_path = f.with_suffix(f.suffix + ".json")
        try:
            sc = json.loads(sc_path.read_text(encoding="utf-8"))
            assert sc["source_url"] and sc["licence"] and sc["origin"] in ORIGINS
        except Exception:
            bad.append(rel.as_posix())
            continue
        entry = {"path": rel.as_posix(), "library": sc.get("library", rel.parts[0]), "origin": sc["origin"],
                 "licence": sc["licence"], "tags": sorted(set(sc.get("tags", [])) | set(auto_tags(rel)))}
        if sc.get("bpm"):
            entry["bpm"] = float(sc["bpm"])
        files.append(entry)
    idx = {"version": 1, "root": root.as_posix(), "files": files, "unlicensed": bad}
    (root / "index.json").write_text(json.dumps(idx, indent=1), encoding="utf-8", newline="\n")
    return idx


def load_index(root: Path) -> dict:
    p = root / "index.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"files": [], "unlicensed": []}


def find(index: dict, tagsets: list[list[str]], music: bool = False) -> list[dict]:
    """Files carrying every tag of the first tag set that matches anything (so the specific choice wins)."""
    pool = [f for f in index["files"] if (("music" in f["tags"]) == music)]
    for ts in tagsets:
        hit = [f for f in pool if set(ts) <= set(f["tags"])]
        if hit:
            return hit
    return []


# ---------------------------------------------------------------- placement (pure)
def _pick(cands: list[dict], k: int) -> dict:
    return cands[k % len(cands)]  # deterministic round-robin: repeats vary, reruns match


def place_events(events: list[dict], index: dict, *, step_gap: tuple[float, float] = (0.38, 0.46)) -> list[dict]:
    """One cue per sound event, from the plan. ``steps`` and ``hammer`` events with ``until`` repeat across their span.
    Each cue is ``{t, kind, what, file|None, procedural, gain_db, pan}``; ``file`` is None when the library has no match
    (the caller then falls back to the procedural kit). ``swell`` is the bed's own energy and makes no SFX cue."""
    gain = {"steps": -21, "thud": -12, "hit": -10, "pop": -18, "hammer": -17, "rewind": -17, "door": -16}
    cues: list[dict] = []
    for k, e in enumerate(events):
        kind = e["kind"]
        if kind == "swell" or kind not in EVENT_TAGS:
            continue
        cands = find(index, EVENT_TAGS[kind])
        until = e.get("until")
        t = e["t"]
        n = 0
        while True:
            cues.append({"t": round(t, 3), "kind": kind, "what": e.get("what", kind),
                         "file": _pick(cands, k + n)["path"] if cands else None, "procedural": not cands,
                         "gain_db": gain[kind], "pan": 0.0 if kind != "hammer" else round(((n * 7) % 11 - 5) / 8, 2)})
            n += 1
            if until is None or kind not in ("steps", "hammer"):
                break
            t += step_gap[0] + ((n * 5) % 3) * (step_gap[1] - step_gap[0]) / 2 if kind == "steps" else 0.09 + ((n * 3) % 5) * 0.025
            if t >= until:
                break
    return sorted(cues, key=lambda c: c["t"])


def ambience_cues(ambience: list[dict], dur: float, index: dict, *, lead: float = 0.5, tail: float = 0.8) -> list[dict]:
    """Every ambience change is a J-cut: the next bed starts ``lead`` s before its picture and fades in over it; the
    previous one fades out over ``tail`` s past its end. The first bed starts at 0 and the last runs to the end."""
    out = []
    for am in ambience:
        t_start = 0.0 if am["t0"] <= 0 else max(0.0, am["t0"] - lead)
        cands = find(index, AMBIENCE_TAGS.get(am["kind"], [["ambience"]]))
        out.append({"kind": am["kind"], "t_start": round(t_start, 3), "picture_t0": am["t0"],
                    "t_end": round(min(dur, am["t1"] + tail) if am["t1"] < dur else dur, 3),
                    "fade_in": 0.0 if am["t0"] <= 0 else lead + 0.3, "fade_out": 0.0 if am["t1"] >= dur else tail,
                    "j_cut": am["t0"] <= 0 or (am["t0"] - t_start) >= min(lead, am["t0"]) - 1e-6,
                    "file": cands[len(out) % len(cands)]["path"] if cands else None, "procedural": not cands})
    return out


# ---------------------------------------------------------------- music on bar lines (pure)
def bar_cut_plan(bpm: float, film_dur: float, reveal_t: float, track_dur: float, *, beats_per_bar: int = 4,
                 max_stretch: float = 0.04, first_downbeat: float = 0.0) -> dict:
    """Place a music track so the reveal lands on a downbeat and the cut-in and the cut-out sit on bar lines.

    Speeds the track by a factor in [1-max_stretch, 1+max_stretch] so that ``reveal_t`` is a whole number of bars
    from film time 0 (the music starts on a downbeat at 0 and the reveal is a later downbeat). If no factor in range
    does it, the music starts later, on the film time ``reveal_t mod bar`` (its first downbeat), with no stretch.
    The cut-out is the last bar line at or before ``film_dur``; the track loops by whole bars if it is too short."""
    bar = beats_per_bar * 60.0 / bpm
    best = None
    for j in range(1, max(2, int(reveal_t / bar * 1.2) + 2)):
        factor = bar / (reveal_t / j)            # speed factor = native bar / wanted bar (reveal_t / j)
        if abs(factor - 1) <= max_stretch and (best is None or abs(factor - 1) < abs(best[1] - 1)):
            best = (j, factor)
    if best:
        j, factor = best
        t_in, bar_f = 0.0, reveal_t / j
    else:
        factor, bar_f = 1.0, bar
        t_in = reveal_t % bar
        j = round((reveal_t - t_in) / bar)
    n_bars_total = math.floor((film_dur - t_in) / bar_f)
    t_out = t_in + n_bars_total * bar_f
    track_bars = math.floor((track_dur - first_downbeat) / bar)
    return {"bpm": bpm, "stretch": round(factor, 5), "bar_s": round(bar_f, 4), "t_in": round(t_in, 4),
            "track_in_s": round(first_downbeat, 4), "reveal_t": reveal_t, "reveal_bar_index": j,
            "reveal_on_downbeat": abs(((reveal_t - t_in) / bar_f) - round((reveal_t - t_in) / bar_f)) < 1e-6,
            "t_out": round(t_out, 4), "bars": n_bars_total, "loops": max(1, math.ceil(n_bars_total / max(1, track_bars)))}


def estimate_bpm(x, sr: int, lo: float = 70.0, hi: float = 150.0) -> float:
    """Onset-envelope autocorrelation tempo (numpy only). Prefer a sidecar ``bpm`` when the library gives one."""
    import numpy as np
    m = x.mean(1) if x.ndim == 2 else x
    hop = 512
    env = np.array([np.sqrt(np.mean(m[i:i + 1024] ** 2)) for i in range(0, len(m) - 1024, hop)])
    d = np.maximum(np.diff(env), 0)
    ac = np.correlate(d - d.mean(), d - d.mean(), "full")[len(d) - 1:]
    fps = sr / hop
    lags = np.arange(int(fps * 60 / hi), int(fps * 60 / lo))
    return float(60 * fps / lags[np.argmax(ac[lags])])


def sidecar_pack(folder: Path, *, library: str, url: str, licence: str, origin: str = "cc0_library",
                 tags: list[str] | None = None) -> int:
    """A sidecar for every audio file under ``folder`` that lacks one (a whole pack from one source and licence)."""
    n = 0
    for f in sorted(folder.rglob("*")):
        if f.suffix.lower() in AUDIO_EXT and not f.with_suffix(f.suffix + ".json").exists():
            write_sidecar(f, library=library, url=url, licence=licence, origin=origin, tags=tags); n += 1
    return n


def main() -> None:
    ap = argparse.ArgumentParser(prog="cogandcode.audio.library")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("index"); p.add_argument("--root", default="assets/audio")
    p = sub.add_parser("sidecar"); p.add_argument("file"); p.add_argument("--library", required=True)
    p.add_argument("--url", required=True); p.add_argument("--licence", required=True)
    p.add_argument("--origin", default="cc0_library", choices=ORIGINS); p.add_argument("--tags", default="")
    p.add_argument("--bpm", type=float)
    p = sub.add_parser("pack"); p.add_argument("folder"); p.add_argument("--library", required=True)
    p.add_argument("--url", required=True); p.add_argument("--licence", required=True)
    p.add_argument("--origin", default="cc0_library", choices=ORIGINS); p.add_argument("--tags", default="")
    a = ap.parse_args()
    if a.cmd == "pack":
        print(sidecar_pack(Path(a.folder), library=a.library, url=a.url, licence=a.licence, origin=a.origin,
                           tags=[t for t in a.tags.split(",") if t]), "sidecars written")
    elif a.cmd == "sidecar":
        print(write_sidecar(Path(a.file), library=a.library, url=a.url, licence=a.licence, origin=a.origin,
                            tags=[t for t in a.tags.split(",") if t], bpm=a.bpm))
    else:
        idx = build_index(Path(a.root))
        print(f"{len(idx['files'])} licensed files indexed, {len(idx['unlicensed'])} without a sidecar (never placed)")


if __name__ == "__main__":
    main()
