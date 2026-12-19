"""Script-lock contract: a locked script edited afterwards must fail Stages 2 and 3."""
from __future__ import annotations

import json
import shutil

import pytest

from cogandcode.cli import cog


@pytest.mark.db
def test_script_lock_hash_validation(root_dir, db_conn, tmp_path) -> None:
    src = root_dir / "tests" / "fixtures" / "lock_episode" / "02_script"
    assert (src / "script.md").exists(), f"fixture missing: {src}"

    shutil.copytree(src, tmp_path / "story")
    (tmp_path / "story" / "story.md").write_text("# Story: lock fixture\n", encoding="utf-8")
    eid = "1999-03-01-dry990-lock-fixture"
    with db_conn.cursor() as cur:
        cur.execute(
            "INSERT INTO episodes (id, slug, kind, folder_path, options) "
            "VALUES (%s,'fixture','dry_run',%s,%s)",
            (eid, str(tmp_path), json.dumps({})),
        )
        for g in cog.GATES:
            cur.execute("INSERT INTO gates (episode_id, gate, mode) VALUES (%s,%s,'pause')", (eid, g))
        ep = cog.get_episode(cur, eid)

        def errs(stage: int) -> list[str]:
            return cog.validate(cur, ep, stage)["errors"]

        assert not errs(2)
        assert any("script_lock gate has not passed" in e for e in errs(3))

        h = cog.sha256_file(tmp_path / "story" / "script.md")
        cur.execute(
            "UPDATE gates SET status='passed', decided_by='user', script_hash=%s WHERE episode_id=%s AND gate='script_lock'",
            (h, eid),
        )
        assert not errs(2)
        assert not any("script_lock" in e or "changed after the lock" in e for e in errs(3))

        with open(tmp_path / "story" / "script.md", "a", encoding="utf-8") as f:
            f.write("\n<!-- edited after lock -->\n")

        assert any("changed after" in e for e in errs(2))
        assert any("changed after the lock" in e for e in errs(3))
