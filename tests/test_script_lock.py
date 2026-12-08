"""Script-lock contract: a locked script that is edited afterwards must fail stages 4 and 5.

Uses a temporary folder and a rolled-back transaction (nothing persists).
    .venv\\Scripts\\python.exe tests\\test_script_lock.py
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import cog  # noqa: E402

# A complete stage-4 script set (story, script, storyboard), frozen from the stage 1-4 dry run.
SRC = ROOT / "tests" / "fixtures" / "lock_episode" / "04_script"


def main() -> int:
    if not (SRC / "script.md").exists():
        print(f"FAIL: fixture missing: {SRC}")
        return 1
    tmp = Path(tempfile.mkdtemp(prefix="cog_lock_"))
    shutil.copytree(SRC, tmp / "04_script")
    eid = "1999-03-01-dry990-lock-fixture"
    conn = cog.connect()
    fails = []
    try:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO episodes (id, slug, kind, folder_path, duration_target_s, options) "
                        "VALUES (%s,'fixture','dry_run',%s,44,%s)", (eid, str(tmp), json.dumps({})))
            for g in cog.GATES:
                cur.execute("INSERT INTO gates (episode_id, gate, mode) VALUES (%s,%s,'pause')", (eid, g))
            ep = cog.get_episode(cur, eid)

            def errs(stage):
                return cog.validate(cur, ep, stage)["errors"]

            ok4 = errs(4)
            if ok4:
                fails.append(f"stage 4 should pass before the lock: {ok4}")
            if not any("script_lock gate has not passed" in e for e in errs(5)):
                fails.append("stage 5 did not require the lock")
            h = cog.sha256_file(tmp / "04_script" / "script.md")
            cur.execute("UPDATE gates SET status='passed', decided_by='user', script_hash=%s "
                        "WHERE episode_id=%s AND gate='script_lock'", (h, eid))
            if errs(4):
                fails.append("stage 4 failed right after a matching lock")
            if any("script_lock" in e or "changed after the lock" in e for e in errs(5)):
                fails.append("stage 5 complained about a valid lock")
            with open(tmp / "04_script" / "script.md", "a", encoding="utf-8") as f:
                f.write("\n<!-- edited after lock -->\n")
            if not any("changed after the lock" in e for e in errs(4)):
                fails.append("stage 4 did not catch an edit after the lock")
            if not any("changed after the lock" in e for e in errs(5)):
                fails.append("stage 5 did not catch an edit after the lock")
    finally:
        conn.rollback()
        conn.close()
        shutil.rmtree(tmp, ignore_errors=True)
    print("PASS" if not fails else "FAIL:\n  - " + "\n  - ".join(fails))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
