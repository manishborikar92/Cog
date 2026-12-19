"""Script-lock contract: a locked script edited afterwards must fail story and audio validation."""
from __future__ import annotations

import shutil

from cogandcode.cli import cog


def test_script_lock_hash_validation(root_dir, tmp_path) -> None:
    src = root_dir / "tests" / "fixtures" / "lock_episode" / "02_script"
    assert (src / "script.md").exists(), f"fixture missing: {src}"

    shutil.copytree(src, tmp_path / "story")
    (tmp_path / "story" / "story.md").write_text("# Story: lock fixture\n", encoding="utf-8")
    ep = {
        "id": "1999-03-01-dry990-lock-fixture",
        "slug": "fixture",
        "kind": "dry_run",
        "status": "active",
        "folder_path": str(tmp_path),
        "options": {},
        "gates": {
            g: {"gate": g, "mode": "pause", "status": "pending", "decided_by": None, "decided_at": None, "note": None, "script_hash": None}
            for g in cog.GATES
        },
    }

    def errs(stage: int) -> list[str]:
        return cog.validate(ep, stage)["errors"]

    assert not errs(2)
    assert any("script_lock gate has not passed" in e for e in errs(3))

    h = cog.sha256_file(tmp_path / "story" / "script.md")
    ep["gates"]["script_lock"].update(status="passed", decided_by="user", script_hash=h)
    assert not errs(2)
    assert not any("script_lock" in e or "changed after the lock" in e for e in errs(3))

    with open(tmp_path / "story" / "script.md", "a", encoding="utf-8") as f:
        f.write("\n<!-- edited after lock -->\n")

    assert any("changed after" in e for e in errs(2))
    assert any("changed after the lock" in e for e in errs(3))
