"""Script performance check: a narration script must direct an eleven_v4 read where the story turns."""
from __future__ import annotations

from cogandcode.cli import cogscript
from cogandcode.core import performance


def _script(lines: dict[str, str]) -> dict:
    arcs = ["hook", "stakes", "obstacle", "twist", "payoff", "loop"]
    body = ["# Script: Test", ""]
    for i, (arc, text) in enumerate(zip(arcs, lines.values()), 1):
        body += [f"## B{i:02d} · {arc} · {2.0 if i == 1 else 6.0} s", f"NARRATOR: {text}", "VISUAL: demo", ""]
    return cogscript.parse("\n".join(body))


UNDIRECTED = {
    "hook": "This pump stops itself.",
    "stakes": "You trust it every time you fill up the car.",
    "obstacle": "It cannot see inside the tank at all.",
    "twist": "A pinhole and a little suction do the seeing.",
    "payoff": "Fuel covers the hole and a spring snaps the valve shut.",
    "loop": "So the pump stops itself.",
}


def test_undirected_script_is_refused() -> None:
    r = performance.check(_script(UNDIRECTED))
    assert any("B04 (twist)" in e and "no delivery tag" in e for e in r["errors"]), r
    assert any("tag(s) for 6 narrated beats" in e for e in r["errors"]), r


def test_directed_script_passes_and_counts_tags() -> None:
    directed = {
        "hook": "[intrigued] This pump stops itself.",
        "stakes": "[warmly] You trust it every time you fill up the car.",
        "obstacle": "[serious] It cannot see inside the tank at all.",
        "twist": "[curious] A pinhole... and a little suction do the seeing.",
        "payoff": "[satisfied] Fuel covers the hole, and a spring snaps the valve SHUT.",
        "loop": "[softly] So the pump stops itself.",
    }
    r = performance.check(_script(directed))
    assert r["errors"] == [], r
    assert r["stats"]["tags"] == 6 and r["stats"]["emphasis_words"] == 1


def test_stage_directions_hyphens_and_density_are_errors() -> None:
    bad = dict(UNDIRECTED)
    bad["twist"] = "[grinning] A pinhole and a little suction do the seeing."
    bad["payoff"] = "[high-pitched] Fuel [excited] covers [sad] the [happy] hole."
    r = performance.check(_script(bad))
    joined = " ".join(r["errors"])
    assert "[grinning] is a stage direction" in joined
    assert "[high-pitched] has a hyphen" in joined


def test_number_groups_count_spoken_numbers_once() -> None:
    assert performance.number_groups("four hundred miles to cover a hundred and twenty-five") == 2
    assert performance.number_groups("from one sender to one address") == 0
