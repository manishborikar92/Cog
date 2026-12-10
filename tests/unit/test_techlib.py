"""The render/lib technique library: every module is loaded by cog-scenes, and the pure geometry is
deterministic and correct (run in Node without a browser)."""
from __future__ import annotations

import json
import re
import shutil
import subprocess

import pytest

from cogandcode.cli import scenes

NODE_SCRIPT = r"""
const fs = require("fs"), path = require("path");
globalThis.window = globalThis;
const lib = process.argv[process.argv.length - 1];
for (const n of ["rand", "geom", "fracture", "generators"]) eval(fs.readFileSync(path.join(lib, n + ".js"), "utf8"));
const CC = window.CC;
const poly = [[100, 100], [900, 140], [980, 700], [500, 980], [120, 760]];
const out = {};
for (const mode of ["voronoi", "cuts"]) {
  const a = CC.shards(poly, { seed: 9, count: 20, mode, impact: [500, 500] });
  const b = CC.shards(poly, { seed: 9, count: 20, mode, impact: [500, 500] });
  out[mode] = { n: a.length, area: a.reduce((s, x) => s + x.area, 0), same: JSON.stringify(a) === JSON.stringify(b) };
}
out.polyArea = Math.abs(CC.polyArea(poly));
const sh = CC.shards(poly, { seed: 3, count: 12 });
const sim = CC.fracture(sh, { dur: 3, floor: 1400, seed: 5 });
const sim2 = CC.fracture(sh, { dur: 3, floor: 1400, seed: 5 });
out.rest = sh.every((_, i) => { const p = sim.pose(i, 0); return p.x === 0 && p.y === 0 && p.r === 0; });
out.moved = sh.some((_, i) => Math.hypot(sim.pose(i, 1).x, sim.pose(i, 1).y) > 50);
out.simSame = sh.every((_, i) => JSON.stringify(sim.pose(i, 1.37)) === JSON.stringify(sim2.pose(i, 1.37)));
out.aboveFloor = sh.every((s, i) => s.c[1] + sim.pose(i, 2.9).y <= 1400 + 1e-3);
const rev = CC.fracture(sh, { dur: 3, seed: 5, reverse: true });
out.reverseEnds = sh.every((_, i) => { const p = rev.pose(i, 3); return Math.abs(p.x) < 1e-6 && Math.abs(p.y) < 1e-6; });
const ck = CC.crack({ from: [540, 200], angle: 90, length: 800, seed: 4, fork: 0.2 });
out.crack = { branches: ck.branches.length, total: ck.total, tip: CC.crackTip(ck, 0), same: JSON.stringify(ck) === JSON.stringify(CC.crack({ from: [540, 200], angle: 90, length: 800, seed: 4, fork: 0.2 })) };
const r = CC.ridge(0, 1080, { base: 1200, height: 300, seed: 1 });
out.ridge = { n: r.length, minY: Math.min(...r.map((p) => p[1])), maxY: Math.max(...r.map((p) => p[1])) };
const sk = CC.skyline(0, 1080, { seed: 2 });
out.skyline = { buildings: sk.buildings.length, windows: sk.windows.length, d: sk.d.startsWith("M") && sk.d.endsWith("Z") };
const cr = CC.crowd({ seed: 3, count: 40 });
out.crowd = { n: cr.length, sorted: cr.every((f, i) => i === 0 || cr[i - 1].y <= f.y), svg: CC.crowdSvg(cr).split("data-fig").length - 1 };
out.scatter = CC.scatter([0, 0, 1000, 1000], 50, { seed: 1, minDist: 40 }).length;
out.wave = CC.wavePath(0, 1080, { y: 900, fillTo: 1920 }).endsWith("Z");
console.log(JSON.stringify(out));
"""


def test_every_lib_script_is_loaded_in_order() -> None:
    libs = sorted(p.stem for p in (scenes.RENDER / "lib").glob("*.js"))
    assert sorted(scenes.LIB_ORDER) == libs, "render/lib/*.js and LIB_ORDER disagree"
    order = scenes.LIB_ORDER
    assert order[0] == "rand" and order.index("geom") < order.index("fracture")
    tags = scenes.head_tags()
    for n in order:
        assert f'kit/lib/{n}.js' in tags


def test_lib_is_deterministic_by_construction() -> None:
    banned = ["Math.random", "Date.now", "performance.now", "setTimeout", "setInterval", "requestAnimationFrame",
              "repeat: -1", "fetch(", "http://", "https://"]
    for p in list((scenes.RENDER / "lib").glob("*.js")) + list((scenes.RENDER / "lib").glob("*.mjs")):
        text = p.read_text(encoding="utf-8").replace("http://www.w3.org/2000/svg", "")
        code = re.sub(r"(?m)^\s*//.*$|(?<=[;{}),])\s*//.*$", "", re.sub(r"/\*.*?\*/", "", text, flags=re.S))
        for b in banned:
            assert b not in code, f"{p.name} uses {b}"


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js not installed")
def test_geometry_techniques_in_node() -> None:
    p = subprocess.run(["node", "-e", NODE_SCRIPT, str(scenes.RENDER / "lib")], capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr
    out = json.loads(p.stdout)
    for mode in ("voronoi", "cuts"):
        assert out[mode]["same"], f"{mode} shards are not deterministic"
        assert out[mode]["n"] >= 12
        assert abs(out[mode]["area"] - out["polyArea"]) / out["polyArea"] < 0.01, f"{mode} shards do not tile the polygon"
    assert out["rest"] and out["moved"] and out["simSame"] and out["aboveFloor"] and out["reverseEnds"]
    assert out["crack"]["same"] and out["crack"]["branches"] >= 2 and out["crack"]["tip"] == [540, 200]
    assert 900 <= out["ridge"]["minY"] < out["ridge"]["maxY"] <= 1200
    assert out["skyline"]["buildings"] >= 6 and out["skyline"]["windows"] > 0 and out["skyline"]["d"]
    assert out["crowd"] == {"n": 40, "sorted": True, "svg": 40}
    assert out["scatter"] >= 30
    assert out["wave"]
