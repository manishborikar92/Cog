r"""Conductor routing and control phrases.

"use Antigravity for audio and animation" is declined for those stages with a one-line note, and the three
layers that enforce routing all refuse: the run plan (scripts/conductor.py), the stage start
(cog stage start --runner antigravity) and the delegation script (agy_run.py run). Control phrases map to the
right options and gate modes.
    .venv\Scripts\python.exe tests\test_conductor_routing.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from conductor import plan  # noqa: E402

PY = sys.executable


def main() -> int:
    fails = []

    def expect(cond, msg):
        if not cond:
            fails.append(msg)

    r = plan("Make a Short about how elevators pick a floor. Use Antigravity for audio and animation.")
    expect(all(r["runners"][s] == "claude" for s in (5, 6)), f"audio/animation not kept on Claude: {r['runners']}")
    expect(len(r["notes"]) == 1 and "\n" not in r["notes"][0] and "Antigravity can't run audio or animation/VFX" in r["notes"][0],
           f"decline note wrong: {r['notes']}")
    print(f"  note: {r['notes'][0]}")

    r = plan("Make a Short about QR codes, use Antigravity for research, script and QA, no review needed.")
    expect(r["runners"][3] == "antigravity" and r["runners"][4] == "antigravity", f"research/script not routed: {r['runners']}")
    expect(r["runners"][7] == "claude" and any("QA" in n for n in r["notes"]), "QA not declined")
    expect(r["gates"] == {"topic_pick": "auto", "script_lock": "auto", "final_approval": "auto"}, f"no-review gates {r['gates']}")

    r = plan("Use Antigravity for everything.")
    expect([s for s, v in r["runners"].items() if v == "antigravity"] == [1, 2, 3, 4, 8], f"everything: {r['runners']}")
    expect("audio, animation/VFX or QA" in r["notes"][0], f"everything note: {r['notes']}")

    r = plan("Make a Short about a hidden everyday mechanism. Stop before audio.")
    expect(r["options"].get("stop_after") == 4 and r["stages"] == [1, 2, 3, 4], f"stop before audio: {r['options']}")
    expect(r["gates"]["script_lock"] == "pause" and not r["paid_or_public"], f"defaults: {r['gates']} {r['paid_or_public']}")
    expect(r["topic_hint"] == "a hidden everyday mechanism", f"topic hint: {r['topic_hint']}")

    r = plan("Let me pick the topic. A 90 second wordless Short in pillar C, blueprint style, don't upload.")
    expect(r["options"].get("pick_topic") and r["gates"]["topic_pick"] == "pause", "pick topic")
    expect(r["options"].get("wordless") and r["options"].get("publish") == "none", f"wordless/no upload: {r['options']}")
    expect(r["duration"] == 90 and r["pillar"] == "C" and r["options"].get("family") == "blueprint-cutaway",
           f"duration/pillar/family: {r['duration']} {r['pillar']} {r['options']}")

    r = plan("Make a Short about tides and schedule it for 2026-12-20 18:30")
    expect(r["options"].get("publish_at") == "2026-12-20 18:30" and r["paid_or_public"], f"schedule: {r['options']}")
    r = plan("Make a Short about door closers, no review needed, publish tomorrow 6 pm.")
    expect(r["options"].get("publish_at") == "tomorrow 6 pm" and r["gates"]["final_approval"] == "auto",
           f"relative schedule: {r['options']}")
    r = plan("Make a Short about door closers. Stop before publishing.")
    expect("publish_at" not in r["options"] and r["options"].get("stop_after") == 7, f"stop before publishing: {r['options']}")

    # the stage start refuses Antigravity for 5-7 before it touches the database
    for s in (5, 6, 7):
        p = subprocess.run([PY, str(ROOT / "scripts" / "cog.py"), "stage", "start", "no-such-episode", str(s), "--runner",
                            "antigravity"], capture_output=True, text=True, cwd=ROOT)
        expect(p.returncode != 0 and "Claude Code only" in (p.stderr + p.stdout), f"cog stage start {s} accepted antigravity")
    # the delegation script refuses them too
    for s in (5, 6, 7):
        p = subprocess.run([PY, str(ROOT / "scripts" / "agy_run.py"), "run", "no-such-episode", str(s), "--dry-run"],
                           capture_output=True, text=True, cwd=ROOT)
        expect(p.returncode != 0 and "Claude" in (p.stderr + p.stdout), f"agy_run accepted stage {s}: {p.stderr[-200:]}")

    for f in fails:
        print("FAIL:", f)
    if not fails:
        print("PASS: routing declined in one line for audio/animation/QA at all three layers; control phrases map correctly")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
