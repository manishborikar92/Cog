"""render/lib/rig.js expressions (plan E-13): each episode defines its faces as data; the rig schedules explicit
from/to tweens (seek-safe), switches mouth shapes, and talk() rests in the expression's mouth. Run in Node with a
stub DOM and a recording timeline, so no browser is needed."""
from __future__ import annotations

import json
import shutil
import subprocess

import pytest

NODE_SCRIPT = r"""
const fs = require("fs"), path = require("path");
globalThis.window = globalThis;
globalThis.gsap = { set() {} };
const lib = process.argv[process.argv.length - 1];
eval(fs.readFileSync(path.join(lib, "rand.js"), "utf8"));
window.CC.springEase = window.CC.springEase || (() => "none");
eval(fs.readFileSync(path.join(lib, "rig.js"), "utf8"));
const el = (cls) => ({ cls, dataset: {}, classList: [cls] });
const parts = { ".brow-l": [el("brow-l")], ".brow-r": [el("brow-r")], ".lid-l": [el("lid-l")], ".lid-r": [el("lid-r")],
  ".pupil": [el("pupil")], ".b-head": [el("b-head")], ".mouth > *": ["m-rest", "m-open", "m-round", "m-smile"].map(el) };
const root = { id: "hero", querySelectorAll: (s) => parts[s] || [] };
const calls = [];
const tl = {
  fromTo: (t, a, b, at) => calls.push({ kind: "fromTo", who: t.map((x) => x.cls).join(","), from: a, to: b, at }),
  to: (t, b, at) => calls.push({ kind: "to", who: (t.map ? t.map((x) => x.cls) : [t.cls]).join(","), to: b, at }),
  set: (t, b, at) => calls.push({ kind: "set", who: t.map((x) => x.cls).join(","), to: b, at }),
};
const c = window.CC.rig(root);
c.expressions({ awed: { ".brow-l": { y: -12 }, mouth: "round" } });
c.express(tl, "surprised", 1.0, 0.2);
c.express(tl, "happy", 2.0);
c.react(tl, "awed", 3.0, { hold: 0.5 });
c.talk(tl, [{ word: "look", start: 2.4, end: 2.7 }, { word: "here", start: 2.8, end: 3.0 }]);
let unknown = null;
try { c.express(tl, "nope", 5); } catch (e) { unknown = String(e.message); }
console.log(JSON.stringify({ calls, unknown }));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_expressions_schedule_seek_safe_tweens(root_dir) -> None:
    out = subprocess.run(["node", "-e", NODE_SCRIPT, str(root_dir / "render" / "lib")],
                         capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    r = json.loads(out.stdout)
    calls = r["calls"]
    brow = [c for c in calls if c["kind"] == "fromTo" and c["who"] == "brow-l"]
    # neutral -> surprised: explicit from (rest) and to values, never a bare .to() that reads live state
    first = brow[0]
    assert first["at"] == 1.0 and first["from"]["y"] == 0 and first["to"]["y"] == -9 and first["to"]["immediateRender"] is False
    # surprised -> happy starts from surprised's values
    assert brow[1]["from"]["y"] == -9 and brow[1]["to"]["y"] == -3
    # lids rest open (scaleY 0) and pivot from their top edge
    lid = next(c for c in calls if c["kind"] == "fromTo" and c["who"] == "lid-l")
    assert lid["from"]["scaleY"] == 0 and lid["to"]["transformOrigin"] == "50% 0%"
    # mouth switches to the expression's drawn shape; a shape that isn't drawn falls back to rest
    smile_on = [c for c in calls if c["kind"] == "set" and c["who"] == "m-smile" and c["to"]["opacity"] == 1]
    assert smile_on and abs(smile_on[0]["at"] - 2.1) < 1e-9
    # talk() rests in the expression's mouth between words (happy -> smile at 2.7 s)
    rest_after_look = [c for c in calls if c["kind"] == "set" and c["who"] == "m-smile" and abs(c["at"] - 2.67) < 1e-9]
    assert rest_after_look and rest_after_look[0]["to"]["opacity"] == 1
    # react: episode-defined expression with overshoot, then back to neutral after the hold
    awed = [c for c in brow if c["at"] == 3.0]
    assert awed and awed[0]["to"]["y"] == -12 and awed[0]["to"]["ease"].startswith("back.out")
    back = [c for c in brow if abs(c["at"] - 3.66) < 1e-9]
    assert back and back[0]["from"]["y"] == -12 and back[0]["to"]["y"] == 0
    assert "unknown expression" in r["unknown"]
