"""history.show reads file versions out of git in one call."""

import subprocess
from pathlib import Path

from kmctl.history import show

GIT = ["git", "-c", "user.email=o@e.com", "-c", "user.name=O"]


def test_show_reads_each_version_and_none_for_a_missing_one(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "a.md").write_text("first\n")
    subprocess.run([*GIT, "-C", str(tmp_path), "add", "-A"], check=True)
    subprocess.run([*GIT, "-C", str(tmp_path), "commit", "-qm", "a"], check=True)

    assert show(tmp_path, ["HEAD:./a.md", "HEAD:./gone.md"]) == ["first\n", None]
    assert show(tmp_path, []) == []
