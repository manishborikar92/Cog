"""Library index, automatic SFX placement from plan events, J-cut ambience, and the bar-line music cut."""
from __future__ import annotations

import json

import numpy as np

from cogandcode.audio import library as L


def _idx(*entries):
    return {"files": [{"path": p, "tags": t, "origin": "cc0_library", "licence": "CC0", "library": "k"} for p, t in entries],
            "unlicensed": []}


def test_index_requires_a_sidecar(tmp_path):
    lib = tmp_path / "kenney"; lib.mkdir()
    (lib / "footstep_wood_01.wav").write_bytes(b"x"); (lib / "impact_wood_heavy.wav").write_bytes(b"x")
    L.write_sidecar(lib / "footstep_wood_01.wav", library="kenney", url="https://kenney.nl", licence="CC0")
    idx = L.build_index(tmp_path)
    assert [f["path"] for f in idx["files"]] == ["kenney/footstep_wood_01.wav"]
    assert idx["unlicensed"] == ["kenney/impact_wood_heavy.wav"]
    assert {"footstep", "wood"} <= set(idx["files"][0]["tags"])


def test_events_place_automatically_and_fall_back():
    idx = _idx(("a/step1.wav", ["footstep", "wood"]), ("a/step2.wav", ["footstep", "wood"]), ("a/hit.wav", ["impact"]))
    ev = [{"t": 9.7, "kind": "steps", "until": 11.6, "what": "strides in"}, {"t": 17.1, "kind": "hit", "what": "worthless"},
          {"t": 21.0, "kind": "pop", "what": "lantern"}, {"t": 38.5, "kind": "swell"}]
    c = L.place_events(ev, idx)
    steps = [x for x in c if x["kind"] == "steps"]
    assert len(steps) >= 4 and all(9.7 <= s["t"] < 11.6 for s in steps)
    assert {s["file"] for s in steps} == {"a/step1.wav", "a/step2.wav"}          # repeats vary
    assert [x for x in c if x["kind"] == "hit"][0]["file"] == "a/hit.wav"
    pop = [x for x in c if x["kind"] == "pop"][0]
    assert pop["procedural"] and pop["file"] is None                              # no library match -> procedural kit
    assert not any(x["kind"] == "swell" for x in c)                               # the swell is the bed's, never an SFX
    assert [x["t"] for x in c] == sorted(x["t"] for x in c)


def test_ambience_changes_are_j_cuts():
    amb = [{"t0": 0, "t1": 5.1, "kind": "dawn birds"}, {"t0": 5.1, "t1": 19.5, "kind": "day breeze"},
           {"t0": 19.5, "t1": 52.8, "kind": "night crickets"}]
    c = L.ambience_cues(amb, 52.8, _idx())
    assert c[0]["t_start"] == 0 and c[0]["fade_in"] == 0
    for prev, nxt in zip(c, c[1:]):
        assert nxt["t_start"] == round(nxt["picture_t0"] - 0.5, 3)               # starts 0.5 s before its picture
        assert nxt["t_start"] < nxt["picture_t0"] and nxt["j_cut"]
        assert prev["t_end"] > nxt["picture_t0"]                                  # the old bed carries past the cut
    assert c[-1]["t_end"] == 52.8


def test_bar_cut_puts_the_reveal_on_a_downbeat():
    p = L.bar_cut_plan(92, 52.8, 38.56, 120.0)
    assert p["reveal_on_downbeat"]
    assert abs(p["stretch"] - 1) <= 0.04 or p["t_in"] > 0
    t_in, bar = p["t_in"], p["bar_s"]
    assert abs((38.56 - t_in) / bar - round((38.56 - t_in) / bar)) < 1e-3          # reveal is a bar line
    assert abs((p["t_out"] - t_in) / bar - round((p["t_out"] - t_in) / bar)) < 1e-3  # so is the cut-out
    assert p["t_out"] <= 52.8 and 52.8 - p["t_out"] < bar


def test_bar_cut_delays_when_no_stretch_fits_and_loops_short_tracks():
    p = L.bar_cut_plan(100, 30.0, 11.3, 10.0, max_stretch=0.0001)
    assert p["stretch"] == 1.0 and p["t_in"] == round(11.3 % 2.4, 4) and p["reveal_on_downbeat"]
    assert p["loops"] > 1


def test_estimate_bpm_finds_a_click_track():
    sr, bpm = 22050, 96
    x = np.zeros(sr * 12)
    for k in range(int(12 * bpm / 60)):
        i = int(k * 60 / bpm * sr); x[i:i + 400] += np.hanning(400)
    assert abs(L.estimate_bpm(x, sr) - bpm) < 3
