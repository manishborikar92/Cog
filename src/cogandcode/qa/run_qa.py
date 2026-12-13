r"""cogandcode.qa.run_qa: the automated QA suite for stage 8 (Claude Code only). Writes 08_qa/checks.json.

    cog-qa --episode <id> [--skip-hf]
    cog-qa --file final.mp4 [--scenes DIR] [--words-ref voice_timeline.json] [--motion-gate]
           [--cues 05_audio/cues.json [--storyboard storyboard.json]]
           [--target S | --exempt-duration] [--out checks.json] [--skip-hf]

Besides the spec and correctness checks it measures the engagement metrics on the rendered picture (motion
density, held stretches, average shot length and, with cues, SFX-to-picture sync) against the quality bar
(BAR_* below; docs/creative/creative-bible.md section 7).
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from itertools import pairwise
from pathlib import Path

import numpy as np

from cogandcode.core.db import connect
from cogandcode.core.episodes import delivery_fps, episode_status, is_v5
from cogandcode.core.hyperframes import cli_cmd, find_cli
from cogandcode.core.paths import repo_root
from cogandcode.qa.check_spec import FPS as SPEC_FPS, check as spec_check, probe

SYNC_TOL_S = 0.04
BLACK = "blackdetect=d=0.2:pix_th=0.02:pic_th=0.98"
FREEZE = "freezedetect=n=0.002:d=1.5"
SILENCE = "silencedetect=noise=-55dB:d=0.5"
MEDIA_EXT = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif", ".mp4", ".webm", ".mov",
    ".mp3", ".wav", ".ogg", ".m4a", ".aac", ".flac", ".lottie",
}
TEXT_EXT = {".html", ".htm", ".css", ".js", ".mjs", ".json", ".svg"}
REMOTE = [
    re.compile(r"""(?:src|href|data-src|poster|xlink:href)\s*=\s*["']\s*(?:https?:)?//""", re.I),
    re.compile(r"""url\(\s*["']?\s*(?:https?:)?//""", re.I),
    re.compile(r"""(?:import\s*(?:[^"']*from\s*)?|import\s*\()\s*["']\s*(?:https?:)?//""", re.I),
    re.compile(r"""\bfetch\s*\(""", re.I),
    re.compile(r"""new\s+(?:Image|Audio)\s*\(\s*["']\s*(?:https?:)?//""", re.I),
]
CATEGORY = {
    "loudness": "loudness",
    "true peak": "loudness",
    "duration range": "duration",
    "duration vs target": "duration",
}

# ---- Quality bar: motion and shot metrics (plan F-16 and the motion standard, E-15) ---------------------------
# These targets come from docs/creative/creative-bible.md (section 7, "What the checks measure": avg_shot_len,
# max_hold, motion_density, sfx_visual_sync). They are starting points and are re-calibrated from our own
# retention data at the 48 h retros: change the playbook first, then these numbers, never one without the other.
BAR_AVG_SHOT_S = 2.0          # avg_shot_len: average shot length (duration / shots) <= 2.0 s           [major]
BAR_MAX_HOLD_S = 1.0          # max_hold: no stretch longer than 1.0 s without meaningful change        [major]
BAR_MOTION_DENSITY = 0.95     # motion_density: share of frames with visible motion ("in every frame")  [major]
BAR_SFX_SYNC_TOL_S = 0.08     # sfx_visual_sync: a visual impact within +-80 ms of each SFX hit ...
BAR_SFX_SYNC_SHARE = 0.80     # ... for at least 80 % of the hits (the rest is detector slack)          [major]

# How the metrics see the picture (measurement settings, not targets). Every frame is decoded to a 108x192 grey
# proxy (one proxy pixel = a 10x10 block); the caption band is masked so caption pages don't count as motion.
PROXY_W, PROXY_H = 108, 192
CAPTION_BAND = (1060, 1440)   # rows of the 1920-px frame around --caption-center-y (1250; creative bible 1100-1400)
MOTION_LAG_S = 0.1            # "visible motion" = change against the frame 0.1 s earlier (slow drifts count)
MOTION_DELTA = 4              # ... in >= MOTION_AREA of the pixels by >= MOTION_DELTA grey levels (above codec noise)
MOTION_AREA = 0.002
HOLD_DELTA = 25               # "meaningful change" = >= HOLD_AREA of the frame (about a 200x200 px region) changed
HOLD_AREA = 0.02              # by >= 10 % brightness against the start of the stretch; a slow push or a wiggle is not
CUT_MIN = 0.03                # a hard cut: one frame-to-frame jump of >= 3 % mean difference ...
CUT_RATIO = 3.0               # ... at least 3x the frames either side of it
CUT_SPAN = 4                  # a fast transition (whip, wipe): the same test over 4-frame spans
CUT_MERGE_S = 0.25            # detections closer than this are one cut
IMPACT_MIN = 0.003            # a visual impact: a frame-to-frame jump of >= 0.3 % mean difference ...
IMPACT_RATIO = 3.0            # ... and 3x the median of the 0.2 s before it (squash, shake, flash or cut)
# SFX that are hits (sharp onsets). Beds, sweeps, risers and the motif are not checked for a visual impact.
SFX_HITS = {
    "metal_click", "latch_click", "gear_ratchet", "spring_snap", "latch_slide", "clock_tick", "piston_thunk",
    "ui_pop", "ui_click", "ui_toggle", "notify_chime", "thud", "boom_soft", "glass_tink", "wood_knock", "drip",
    "data_blip", "glitch", "confirm_beep", "error_buzz", "reveal_hit",
}


def ffmpeg_log(args: list[str]) -> str:
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", *args, "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return p.stderr


def dead_frames(path: Path) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    log = ffmpeg_log(["-i", str(path), "-map", "0:v:0", "-vf", f"{BLACK},{FREEZE}"])
    black = [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log)]
    fs = [float(x) for x in re.findall(r"lavfi\.freezedetect\.freeze_start: ([\d.]+)", log)]
    fd = [float(x) for x in re.findall(r"lavfi\.freezedetect\.freeze_duration: ([\d.]+)", log)]
    freezes = list(zip(fs, fd))
    if len(fs) > len(fd):
        freezes.append((fs[-1], float(probe(path)["format"]["duration"]) - fs[-1]))
    return black, freezes


def silences(path: Path) -> list[tuple[float, float]]:
    log = ffmpeg_log(["-i", str(path), "-map", "0:a:0", "-af", SILENCE])
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    dur = float(probe(path)["format"]["duration"])
    return [(s, ends[i] if i < len(ends) else dur) for i, s in enumerate(starts)]


def frame_gray(path: Path, t: float) -> np.ndarray:
    p = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            f"{max(t, 0):.3f}",
            "-i",
            str(path),
            "-frames:v",
            "1",
            "-vf",
            "scale=108:192,format=gray",
            "-f",
            "rawvideo",
            "-",
        ],
        capture_output=True,
    )
    return np.frombuffer(p.stdout, dtype=np.uint8).astype(np.float32)


def grey_frames(path: Path) -> tuple[np.ndarray, float]:
    """Every frame of the first video stream as a PROXY_W x PROXY_H grey array (n, pixels), caption band masked."""
    st = next(s for s in probe(path)["streams"] if s.get("codec_type") == "video")
    num, den = (st.get("avg_frame_rate") or st.get("r_frame_rate") or "60/1").split("/")
    fps = float(num) / float(den or 1) if float(num) else 60.0
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v:0", "-vf",
         f"scale={PROXY_W}:{PROXY_H}:flags=area,format=gray", "-f", "rawvideo", "-"],
        capture_output=True,
        check=False,
    )
    f = np.frombuffer(p.stdout, dtype=np.uint8)
    f = f[: f.size - f.size % (PROXY_W * PROXY_H)].reshape(-1, PROXY_H, PROXY_W)
    keep = np.ones((PROXY_H, PROXY_W), bool)
    keep[round(CAPTION_BAND[0] * PROXY_H / 1920) : round(CAPTION_BAND[1] * PROXY_H / 1920)] = False
    return f[:, keep].astype(np.int16), fps


def _spikes(c: np.ndarray, gap: int) -> list[int]:
    """Indices where c jumps to >= CUT_MIN and >= CUT_RATIO x the values `gap` steps either side."""
    out = []
    for i in range(len(c)):
        side = max(c[i - gap] if i >= gap else 0.0, c[i + gap] if i + gap < len(c) else 0.0)
        if c[i] >= CUT_MIN and c[i] >= CUT_RATIO * side:
            out.append(i)
    return out


def motion_metrics(path: Path, sfx_hits: list[tuple[float, str]] | None = None) -> dict:
    """Motion density, held stretches, scene cuts / shot lengths and SFX-to-picture sync, measured on the render."""
    g, fps = grey_frames(path)
    n = len(g)
    if n < 2:
        return {"frames": n}
    dur = n / fps
    # motion density: visible change against the frame MOTION_LAG_S earlier
    lag = max(1, round(MOTION_LAG_S * fps))
    moving = (np.abs(g[lag:] - g[:-lag]) >= MOTION_DELTA).mean(axis=1) >= MOTION_AREA
    density = float(moving.mean()) if moving.size else 0.0
    # holds: stretches whose every frame stays within the meaningful-change threshold of the stretch's first frame
    holds, a = [], 0
    for i in range(1, n + 1):
        if i == n or (np.abs(g[i] - g[a]) >= HOLD_DELTA).mean() >= HOLD_AREA:
            if (i - a) / fps > BAR_MAX_HOLD_S:
                holds.append((a / fps, (i - a) / fps))
            a = i
    # cuts: one-frame spikes (hard cuts) and CUT_SPAN-frame spikes (fast transitions), merged
    c1 = np.abs(np.diff(g, axis=0)).mean(axis=1) / 255.0  # c1[i] = change from frame i to frame i+1
    hard = {i + 1 for i in _spikes(c1, 1)}
    hits = set(hard)
    if n > 3 * CUT_SPAN:
        cs = np.abs(g[CUT_SPAN:] - g[:-CUT_SPAN]).mean(axis=1) / 255.0  # cs[j] = frame j -> j+CUT_SPAN
        hits |= {j + CUT_SPAN // 2 for j in _spikes(cs, CUT_SPAN)}
    groups: list[list[int]] = []
    for k in sorted(hits):
        if groups and (k - groups[-1][-1]) / fps < CUT_MERGE_S:
            groups[-1].append(k)
        else:
            groups.append([k])
    cuts = [next((k for k in grp if k in hard), grp[len(grp) // 2]) for grp in groups]
    edge = CUT_MERGE_S * fps  # a "shot" shorter than the merge window at either end is not a shot
    cuts = [k for k in cuts if edge <= k <= n - edge]
    bounds = [0.0, *(k / fps for k in cuts), dur]
    shots = [b - a for a, b in pairwise(bounds)]
    li = int(np.argmax(shots))
    res = {
        "frames": n,
        "fps": round(fps, 3),
        "motion_density": round(density, 3),
        "holds": [(round(s, 2), round(d, 2)) for s, d in holds],
        "max_hold_s": round(max((d for _, d in holds), default=0.0), 2),
        "cuts_s": [round(k / fps, 2) for k in cuts],
        "avg_shot_s": round(dur / len(shots), 2),
        "longest_shot": (round(bounds[li], 2), round(bounds[li + 1], 2)),
    }
    if sfx_hits is not None:
        # a visual impact at frame k (k >= 1): the k-1 -> k change jumps above IMPACT_MIN and IMPACT_RATIO x the
        # median change over the 0.2 s before it
        pre = max(2, round(0.2 * fps))
        impact = np.zeros(n, bool)
        for k in range(1, n):
            base = float(np.median(c1[max(0, k - 1 - pre) : max(1, k - 2)]))
            impact[k] = c1[k - 1] >= IMPACT_MIN and c1[k - 1] >= IMPACT_RATIO * base
        tol = BAR_SFX_SYNC_TOL_S * fps
        table = []
        for t, name in sfx_hits:
            lo, hi = max(1, int(np.ceil(t * fps - tol))), min(n - 1, int(np.floor(t * fps + tol)))
            ks = [k for k in range(lo, hi + 1) if impact[k]]
            off = min((k / fps - t for k in ks), key=abs, default=None)
            table.append({"t": round(t, 2), "sfx": name, "impact_ms": None if off is None else round(off * 1000)})
        res["sfx_sync"] = table
    return res


def sfx_hit_times(cues: Path, storyboard: Path | None = None, voice_timeline: Path | None = None) -> list[tuple[float, str]]:
    """Picture times of the SFX hits in 05_audio/cues.json, resolved the way the audio build places them
    (an absolute "t", or the beat start plus "offset"; beat starts from the voice timeline, else the storyboard).
    Hits closer together than BAR_SFX_SYNC_TOL_S (a layered hit) count once."""
    data = json.loads(cues.read_text(encoding="utf-8"))
    starts: dict[str, float] = {}
    if storyboard and storyboard.exists():
        t = 0.0
        for b in json.loads(storyboard.read_text(encoding="utf-8")).get("beats", []):
            t = float(b["start_s"]) if b.get("start_s") is not None else t
            starts[b["id"]] = t
            t += float(b.get("duration_s", 0))
    if voice_timeline and voice_timeline.exists():
        for bid, w in (json.loads(voice_timeline.read_text(encoding="utf-8")).get("beats") or {}).items():
            starts[bid] = float(w["start"])
    out = []
    for c in data.get("sfx", []):
        if c.get("name") not in SFX_HITS:
            continue
        if "t" in c:
            out.append((float(c["t"]), c["name"]))
        elif c.get("beat") in starts:
            out.append((starts[c["beat"]] + float(c.get("offset", 0)), c["name"]))
    merged: list[tuple[float, str]] = []
    for t, name in sorted(out):
        if merged and t - merged[-1][0] < BAR_SFX_SYNC_TOL_S:
            merged[-1] = (merged[-1][0], merged[-1][1] + "+" + name)
            continue
        merged.append((t, name))
    return merged


def read_cc_data(scenes: Path) -> dict | None:
    f = scenes / "data" / "timeline.js"
    if not f.exists():
        return None
    s = f.read_text(encoding="utf-8")
    m = re.search(r"window\.CC_DATA\s*=\s*(\{.*\})\s*;?\s*$", s, re.S)
    return json.loads(m.group(1)) if m else None


def ref_words(path: Path) -> list[dict]:
    v = json.loads(path.read_text(encoding="utf-8"))
    if "segments" in v:
        return [w for s in v["segments"] for w in s["words"]]
    return v.get("words", [])


def scene_files(scenes: Path):
    for p in scenes.rglob("*"):
        rel = p.relative_to(scenes).parts
        if p.is_file() and rel[0] not in ("kit", ".hyperframes", "node_modules", "out"):
            yield p


def registered_hashes(paths: list[Path]) -> set[str]:
    digests = [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT sha256 FROM assets WHERE sha256 = ANY(%s)", (digests,))
        return {r["sha256"] for r in cur.fetchall()}


def hf_report(scenes: Path) -> dict | None:
    cli = find_cli()
    if cli is None or not cli.exists():
        return None
    subprocess.run(cli_cmd(cli, "check", "--json", "."), cwd=scenes, capture_output=True, timeout=900)
    files = sorted(glob.glob(str(scenes / ".hyperframes" / "artifacts" / "checks" / "*.json")), key=os.path.getmtime)
    return json.loads(Path(files[-1]).read_text(encoding="utf-8")) if files else None


def motion_gate_result(file: Path, measure=None) -> tuple[bool, str, str, str]:
    """The v5 motion gate (cog-motion) as one QA check: (ok, value, want, detail). A video it cannot measure fails."""
    from cogandcode.qa import motion_gate

    try:
        m = (measure or motion_gate.measure)(file)
    except Exception as ex:  # ffmpeg missing, unreadable video: the gate did not pass
        return False, "could not measure", "the motion gate PASSes", str(ex)[:160]
    verdict, fails, warns = motion_gate.judge(m)
    value = (f"{verdict}: {m['framing_changes_per_min']} framing changes/min, median {m['speed_median_fws']} fw/s, "
             f"{m['hard_cuts']} hard cuts, still {m['still_share']:.0%}")
    return verdict == "PASS", value, "motion gate PASS (cog-motion)", "; ".join(fails + [f"warn: {w}" for w in warns])[:300]


def run(
    file: Path,
    scenes: Path | None = None,
    words_ref: Path | None = None,
    target_s: float | None = None,
    exempt_duration: bool = False,
    skip_hf: bool = False,
    check_registry: bool = True,
    sfx_hits: list[tuple[float, str]] | None = None,
    fps: int = SPEC_FPS,
    motion_gate: bool = False,
) -> dict:
    checks: list[dict] = []

    def add(cid, category, severity, ok, value, want, detail=""):
        checks.append(
            {
                "id": cid,
                "category": category,
                "severity": severity,
                "ok": bool(ok),
                "value": value,
                "want": want,
                "detail": detail,
            }
        )

    for r in spec_check(file, False, target_s, exempt_duration, fps):
        add(r["check"].replace(" ", "_"), CATEGORY.get(r["check"], "export_spec"), "blocker", r["ok"], r["value"], r["want"])
    dur = float(probe(file)["format"]["duration"])

    black, freezes = dead_frames(file)
    add(
        "black_frames",
        "dead_frames",
        "blocker",
        not black,
        [f"{a:.2f}-{b:.2f}s" for a, b in black] or "none",
        "no pure-black stretch >= 0.2 s",
    )
    add(
        "frozen_picture",
        "dead_frames",
        "major",
        not freezes,
        [f"{a:.2f}s for {d:.2f}s" for a, d in freezes] or "none",
        "no frozen picture >= 1.5 s",
    )

    gaps = [
        (a, b)
        for a, b in silences(file)
        if b > 0.25 and a < dur - 0.25 and (min(b, dur - 0.25) - max(a, 0.25)) >= 0.5
    ]
    add(
        "silence_gaps",
        "audio_gaps",
        "major",
        not gaps,
        [f"{a:.2f}-{b:.2f}s" for a, b in gaps] or "none",
        "no silence >= 0.5 s inside the piece",
    )

    data = read_cc_data(scenes) if scenes else None
    if words_ref and words_ref.exists():
        ref = ref_words(words_ref)
        got = (data or {}).get("words", [])
        if not data:
            add("caption_data", "caption_sync", "major", False, "no data/timeline.js", "scenes data from the voice timeline")
        elif len(got) != len(ref):
            add(
                "caption_words",
                "caption_sync",
                "major",
                False,
                f"{len(got)} words in timeline.js, {len(ref)} in the voice",
                "the same words",
                "run cog-scenes data <id> after the voice changes",
            )
        else:
            drift = max((abs(float(a["start"]) - float(b["start"])) for a, b in zip(got, ref)), default=0.0)
            text_ok = all(a["word"] == b["word"] for a, b in zip(got, ref))
            add(
                "caption_drift",
                "caption_sync",
                "major",
                drift <= SYNC_TOL_S and text_ok,
                f"max {drift * 1000:.0f} ms" + ("" if text_ok else ", word text differs"),
                f"<= {SYNC_TOL_S * 1000:.0f} ms",
            )
        if ref:
            add(
                "picture_covers_words",
                "caption_sync",
                "major",
                dur >= float(ref[-1]["end"]) - 0.02,
                f"picture {dur:.2f}s, last word ends {float(ref[-1]['end']):.2f}s",
                "picture >= last word",
            )
    else:
        add("caption_drift", "caption_sync", "major", True, "skipped", "no voice timeline (wordless or trial)")

    if scenes and not skip_hf:
        rep = hf_report(scenes)
        if rep is None:
            add("hyperframes_check", "safe_zones", "blocker", False, "no report", "hyperframes check report")
        else:
            secs = {k: v for k, v in rep.items() if isinstance(v, dict) and "ok" in v}
            errs = sum(int(v.get("errorCount") or 0) for v in secs.values())
            add(
                "hyperframes_check",
                "safe_zones",
                "blocker",
                errs == 0,
                f"{errs} errors",
                "0 errors",
                ", ".join(f"{k} {v.get('errorCount')}/{v.get('warningCount')}" for k, v in secs.items()),
            )
            warn = [
                f"{f.get('selector')}: {(f.get('message') or '')[:120]}"
                for v in secs.values()
                for f in v.get("findings", [])
                if f.get("code") == "outside_safe_zone" and "cc-cap" not in str(f.get("selector"))
            ]
            add(
                "safe_area_warnings",
                "safe_zones",
                "minor",
                not warn,
                warn or "none",
                "no non-caption element outside the platform safe areas",
            )

    if scenes:
        remote, media = [], []
        for p in scene_files(scenes):
            if p.suffix.lower() in TEXT_EXT:
                txt = p.read_text(encoding="utf-8", errors="replace")
                for rx in REMOTE:
                    for m in rx.finditer(txt):
                        line = txt.count("\n", 0, m.start()) + 1
                        remote.append(f"{p.relative_to(scenes).as_posix()}:{line}: {m.group(0).strip()[:60]}")
            elif p.suffix.lower() in MEDIA_EXT:
                media.append(p)
        add("remote_urls", "provenance", "blocker", not remote, remote or "none", "no remote URLs or fetches")
        if media and check_registry:
            known = registered_hashes(media)
            missing = [
                p.relative_to(scenes).as_posix()
                for p in media
                if hashlib.sha256(p.read_bytes()).hexdigest() not in known
            ]
            add(
                "media_registered",
                "provenance",
                "blocker",
                not missing,
                missing or f"{len(media)} registered",
                "every media file registered (cog asset add)",
            )
        elif media:
            add("media_registered", "provenance", "blocker", True, f"{len(media)} files, registry not checked", "skipped")

    a, b = frame_gray(file, 0), frame_gray(file, dur - 1 / 60 - 0.02)
    if a.size and a.size == b.size:
        seam = float(np.abs(a - b).mean() / 255)
        add("loop_seam", "loop_seam", "minor", seam <= 0.12, round(seam, 3), "<= 0.12 mean difference, last frame vs frame 0")

    if motion_gate:                                           # v5: camera speed, framing rate, hard cuts, dead-still holds
        ok, value, want, detail = motion_gate_result(file)
        add("motion_gate", "motion_gate", "blocker", ok, value, want, detail)

    # engagement: motion and shot metrics against the quality bar (BAR_* above; docs/creative/creative-bible.md section 7)
    mm = motion_metrics(file, sfx_hits)
    if mm.get("frames", 0) >= 2:
        ls = mm["longest_shot"]
        add(
            "avg_shot_len",
            "engagement",
            "major",
            mm["avg_shot_s"] <= BAR_AVG_SHOT_S,
            mm["avg_shot_s"],
            f"<= {BAR_AVG_SHOT_S} s average shot length",
            f"{len(mm['cuts_s'])} cuts in {mm['frames'] / mm['fps']:.1f} s; longest shot {ls[0]:.2f}-{ls[1]:.2f}s",
        )
        add(
            "max_hold",
            "engagement",
            "major",
            not mm["holds"],
            [f"{s:.2f}s for {d:.2f}s" for s, d in mm["holds"]] or "none",
            f"no stretch > {BAR_MAX_HOLD_S} s without meaningful change",
            f"longest {mm['max_hold_s']:.2f} s" if mm["holds"] else "",
        )
        add(
            "motion_density",
            "engagement",
            "major",
            mm["motion_density"] >= BAR_MOTION_DENSITY,
            mm["motion_density"],
            f">= {BAR_MOTION_DENSITY} of frames with visible motion",
        )
        if sfx_hits is not None:
            table = mm["sfx_sync"]
            synced = sum(r["impact_ms"] is not None for r in table)
            miss = [f"{r['t']:.2f}s {r['sfx']}" for r in table if r["impact_ms"] is None]
            share = synced / len(table) if table else 1.0
            add(
                "sfx_visual_sync",
                "engagement",
                "major",
                share >= BAR_SFX_SYNC_SHARE,
                f"{synced}/{len(table)} hits ({share:.0%})" if table else "no SFX hits",
                f">= {BAR_SFX_SYNC_SHARE:.0%} of SFX hits with a visual impact within +-{BAR_SFX_SYNC_TOL_S * 1000:.0f} ms",
                ("no impact at " + ", ".join(miss[:12]) + (f" and {len(miss) - 12} more" if len(miss) > 12 else ""))
                if miss else "",
            )

    failed = [c for c in checks if not c["ok"]]
    verdict = "fail" if any(c["severity"] in ("blocker", "major") for c in failed) else "pass"
    findings = [
        {
            "severity": c["severity"],
            "category": c["category"],
            "description": f"{c['id']}: got {c['value']}, want {c['want']}" + (f" ({c['detail']})" if c["detail"] else ""),
        }
        for c in failed
    ]
    return {
        "file": str(file),
        "scenes": str(scenes) if scenes else None,
        "duration_s": round(dur, 3),
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "verdict": verdict,
        "checks": checks,
        "findings": findings,
        "motion": mm,
    }


def merge_thumbnail(res: dict, eid: str) -> None:
    """Add the mandatory thumbnail checks (cog-thumb check) to an episode's QA run and re-grade it."""
    from cogandcode.cli.thumb import ThumbError, check as thumb_check

    try:
        rep = thumb_check(eid)
        checks = rep["checks"]
    except ThumbError as exc:
        checks = [{"id": "thumbnail_spec", "category": "thumbnail", "severity": "blocker", "ok": False,
                   "value": str(exc)[:120], "want": "07_thumbnail/thumbnail.json + thumbnail.jpg (stage 7)", "detail": ""}]
    res["checks"].extend(checks)
    regrade(res)


def merge_masking(res: dict, d: Path) -> None:
    """Per-word masking (an SFX over a spoken word), the same check the audio build runs at stage 5
    (cogandcode.audio.masking). Skipped for wordless episodes or when the stems are missing."""
    from cogandcode.audio.masking import check_episode

    r = check_episode(d)
    if r is None:
        return
    masked = [f"{w.get('word', '?')}@{float(w.get('start', 0)):.2f}s" for w in r["masked"]]
    crowded = [f"{w.get('word', '?')}@{float(w.get('start', 0)):.2f}s" for w in r["crowded"]]
    res["checks"].append({"id": "word_masking", "category": "audio", "severity": "major", "ok": not masked,
                          "value": ", ".join(masked) or "none", "want": "no spoken word masked by an SFX",
                          "detail": f"{r['words_with_sfx']} words under SFX" + (f"; crowded (minor): {', '.join(crowded)}" if crowded else "")})
    regrade(res)


def regrade(res: dict) -> None:
    failed = [c for c in res["checks"] if not c["ok"]]
    res["verdict"] = "fail" if any(c["severity"] in ("blocker", "major") for c in failed) else "pass"
    res["findings"] = [
        {
            "severity": c["severity"],
            "category": c["category"],
            "description": f"{c['id']}: got {c['value']}, want {c['want']}" + (f" ({c['detail']})" if c["detail"] else ""),
        }
        for c in failed
    ]


def episode_args(eid: str) -> dict:
    root = repo_root()
    ep = episode_status(eid, root=root)["episode"]
    d = root / ep["folder_path"]
    vt = d / "05_audio" / "voice" / "voice_timeline.json"
    cues = d / "05_audio" / "cues.json"
    return {
        "file": d / "render" / "final.mp4",
        "scenes": d / "06_animation" / "scenes",
        "words_ref": None if (ep.get("options") or {}).get("wordless") else vt,
        "target_s": ep.get("duration_target_s"),
        "out": d / "08_qa" / "checks.json",
        "exempt": ep.get("kind") != "short",
        "sfx_hits": sfx_hit_times(cues, d / "04_script" / "storyboard.json", vt) if cues.exists() else None,
        "fps": delivery_fps(ep.get("options")),
        "motion_gate": is_v5(ep.get("options")),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Cog & Code automated QA suite")
    ap.add_argument("--episode")
    ap.add_argument("--file", type=Path)
    ap.add_argument("--scenes", type=Path)
    ap.add_argument("--words-ref", type=Path)
    ap.add_argument("--cues", type=Path, help="05_audio/cues.json: check each SFX hit for a visual impact")
    ap.add_argument("--storyboard", type=Path, help="storyboard.json for beat-relative cues (default: next to cues)")
    ap.add_argument("--target", type=float)
    ap.add_argument("--exempt-duration", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--skip-hf", action="store_true", help="skip hyperframes check (it is slow)")
    ap.add_argument("--no-registry", action="store_true", help="do not look media up in the database")
    ap.add_argument("--fps", type=int, help="the delivery frame rate (default: the episode's; 30 without one)")
    ap.add_argument("--motion-gate", action="store_true", help="add the motion gate (cog-motion) as a blocker; on by default for v5 episodes")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    gate = args.motion_gate
    if args.episode:
        e = episode_args(args.episode)
        file, scenes, words, target, out, exempt = (
            e["file"],
            e["scenes"],
            e["words_ref"],
            e["target_s"],
            e["out"],
            e["exempt"],
        )
        if words is not None and not words.exists():
            words = None
        hits, fps = e["sfx_hits"], args.fps or e["fps"]
        gate = gate or e["motion_gate"]
    elif args.file:
        file, scenes, words, target, out, exempt = (
            args.file,
            args.scenes,
            args.words_ref,
            args.target,
            args.out,
            args.exempt_duration,
        )
        hits, fps = None, args.fps or SPEC_FPS
        if args.cues:
            sb = args.storyboard or args.cues.parent.parent / "04_script" / "storyboard.json"
            hits = sfx_hit_times(args.cues, sb, args.words_ref)
    else:
        ap.error("give --episode <id> or --file <video>")
    if not Path(file).exists():
        print(f"run_qa: {file} not found (run cog-finalize first)", file=sys.stderr)
        return 2
    res = run(Path(file), scenes, words, target, exempt or args.exempt_duration, args.skip_hf, not args.no_registry, hits,
              fps, gate)
    if args.episode:
        merge_thumbnail(res, args.episode)
        merge_masking(res, Path(file).parent.parent)
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
        out.with_name("auto_findings.json").write_text(json.dumps(res["findings"], indent=1), encoding="utf-8", newline="\n")
    if args.json:
        print(json.dumps(res, indent=1))
    else:
        for c in res["checks"]:
            print(
                f"  {'ok  ' if c['ok'] else 'FAIL'} {c['category']:<13} {c['id']:<22} {str(c['value'])[:60]:<60}"
                + ("" if c["ok"] else f" [{c['severity']}]")
            )
        print(f"run_qa: {res['verdict'].upper()} ({len(res['findings'])} findings)" + (f", wrote {out}" if out else ""))
    return 0 if res["verdict"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
