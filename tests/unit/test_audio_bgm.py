"""BGM score specs: per-episode scores render, examples stay examples, and unfinished cue sheets are refused."""
from __future__ import annotations

import copy
import json

import numpy as np
import pytest

from cogandcode.audio import bgm, build

SECTIONS = [{"start": 0, "energy": 0.4}, {"start": 3, "energy": 0.9}]


def _score(**over) -> dict:
    s = copy.deepcopy(bgm.EXAMPLES["blueprint_pulse"])
    s.update(over)
    return s


def test_every_example_resolves_and_renders_deterministically() -> None:
    for name, spec in bgm.EXAMPLES.items():
        a = bgm.render(spec, 6.0, SECTIONS, seed=1)
        b = bgm.render(spec, 6.0, SECTIONS, seed=1)
        assert np.array_equal(a["mix"], b["mix"]), f"example {name} is not deterministic"
        assert np.isfinite(a["mix"]).all() and np.max(np.abs(a["mix"])) > 0.1, f"example {name} is silent"
        assert set(a) >= {"pad", "bass", "pulse", "perc", "motif", "mix", "meta"}


def test_numerals_and_chord_names_resolve_alike() -> None:
    by_numeral = bgm.resolve(_score(progression=["i", "VI", "III", "VII"]))
    by_name = bgm.resolve(_score(progression=["Dm", "Bb", "F", "C"]))
    assert by_numeral["chords"] == by_name["chords"]
    assert by_numeral["chord_names"] == ["Dm", "Bb", "F", "C"]
    assert bgm.resolve(_score(key="A", mode="dorian", progression=["i", "IV"]))["chord_names"] == ["Am", "D"]
    held = bgm.resolve(_score(progression=[{"chord": "Dm", "bars": 2}, "V7"]))
    assert held["chord_names"] == ["Dm", "Dm", "A7"]


def test_the_spec_shapes_the_music() -> None:
    base = bgm.render(_score(), 6.0, SECTIONS)["mix"]
    for change in ({"tempo": 72}, {"key": "F#"}, {"progression": ["i", "iv", "v", "i"]},
                   {"instruments": {"pad": "saw", "bass": "roots", "pulse": "arp", "drums": "none"}},
                   {"colour": {"brightness": 0.1, "reverb": 3.0}}):
        other = bgm.render(_score(**change), 6.0, SECTIONS)["mix"]
        assert not np.array_equal(base, other), f"{change} did not change the render"
    meta = bgm.render(_score(key="F#", tempo=72), 6.0, SECTIONS)["meta"]
    assert meta["key"] == "F# minor" and meta["tempo"] == 72


def test_render_refuses_preset_names_todos_and_bad_values() -> None:
    with pytest.raises(TypeError, match="EXAMPLES"):
        bgm.render("diorama_night", 4.0)
    with pytest.raises(bgm.SpecError, match=r"bgm\.tempo"):
        bgm.render(_score(tempo="TODO: BPM"), 4.0)
    with pytest.raises(bgm.SpecError) as e:
        bgm.resolve(_score(key="H", mode="lochrian", tempo=300, progression=["Xm"],
                           instruments={"pad": "saw", "bass": "walking", "pulse": "arp", "drums": "soft"},
                           colour={"brightness": 2, "reverb": 1.0}, tempoo=1))
    msg = str(e.value)
    for bit in ("key 'H'", "mode 'lochrian'", "tempo 300", "progression[0] 'Xm'", "instruments.bass", "colour.brightness",
                "unknown field 'tempoo'"):
        assert bit in msg, f"error message misses {bit!r}: {msg}"


def _fake_episode(tmp_path, monkeypatch) -> object:
    d = tmp_path / "ep"
    (d / "04_script").mkdir(parents=True)
    sb = {"beats": [
        {"id": "B01", "arc": "hook", "duration_s": 2.0, "sfx": ["latch_click", "a big creaky door"], "family_hint": "micro-world"},
        {"id": "B02", "arc": "twist", "duration_s": 2.0, "sfx": []},
    ]}
    (d / "04_script" / "storyboard.json").write_text(json.dumps(sb), encoding="utf-8")
    monkeypatch.setattr(build, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(build, "episode_dir", lambda eid, root=None: d)
    return d


def test_scaffold_writes_a_score_skeleton_not_a_preset(tmp_path, monkeypatch) -> None:
    d = _fake_episode(tmp_path, monkeypatch)
    p = build.scaffold("ep")
    cues = json.loads(p.read_text(encoding="utf-8"))
    sc = cues["bgm"]
    assert "preset" not in sc, "scaffold still picks a preset"
    assert set(bgm.REQUIRED) <= set(sc), "skeleton misses required score fields"
    todos = bgm.find_todos(sc)
    for field in ("bgm.key", "bgm.mode", "bgm.tempo", "bgm.progression[0]", "bgm.instruments.pulse", "bgm.colour.reverb"):
        assert field in todos, f"{field} should be a TODO the audio producer fills"
    with pytest.raises(SystemExit, match="--force"):
        build.scaffold("ep")
    build.scaffold("ep", force=True)

    with pytest.raises(SystemExit, match=r"SFX cue\(s\) still TODO.*bgm score: still TODO"):
        build.check_cues(cues)
    cues["sfx"] = [c for c in cues["sfx"] if c["name"] != "TODO"]
    cues["bgm"] = {**_score(), "sections": "auto", "motif_at": None}
    assert build.check_cues(cues)["key"] == "D"
    with pytest.raises(SystemExit, match="worked examples"):
        build.check_cues({"bgm": {"preset": "diorama_night", "sections": "auto"}, "sfx": []})
    assert (d / "05_audio" / "cues.json").exists()
