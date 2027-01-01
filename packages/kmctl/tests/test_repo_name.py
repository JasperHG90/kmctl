"""The repository is JasperHG90/kmctl; its old name is left only in the records."""

from __future__ import annotations

import shutil
from pathlib import Path

from kmctl import plugin
from scripts.release import (
    APM_DOC,
    APM_FILES,
    COPIER,
    DOC_FILES,
    HOOKS,
    SHIM,
    set_version,
)

ROOT = Path(__file__).resolve().parents[3]
#: The repository's name until it was renamed. kmctl moved installs made
#: then over until the patch verb went (ADR 0075); now nothing names it.
OLD_REPO = "JasperHG90/Knowledge-management"


def test_new_name_in_entry_hooks_and_generated_files() -> None:
    install = "git+https://github.com/JasperHG90/kmctl"

    assert plugin.new_entry()["git"] == "https://github.com/JasperHG90/kmctl.git"
    script = (ROOT / "packages/kmctl/apm/claude" / plugin.HOOK_SCRIPT).read_text()
    assert script.count(install) == 2
    assert OLD_REPO not in script


def _copy_release_files(dest: Path) -> None:
    """Copy the files ``set_version`` reads and writes into ``dest``."""
    for rel in (*APM_FILES, APM_DOC, *DOC_FILES, SHIM, COPIER, HOOKS):
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, dest / rel)


def test_new_name_release_set_moves_install_and_uses_lines(tmp_path: Path) -> None:
    _copy_release_files(tmp_path)

    set_version(tmp_path, "9.8.7")

    texts = "\n".join((tmp_path / rel).read_text() for rel in (*DOC_FILES, APM_DOC))
    assert (
        "uv tool install git+https://github.com/JasperHG90/kmctl@v9.8.7"
        "#subdirectory=packages/kmctl\n" in texts
    )
    assert "- uses: JasperHG90/kmctl@v9.8.7\n" in texts
