"""kmctl's new tool with a handoff key: a handoff with the same key is updated in place (ADR 0009)."""

from pathlib import Path
from typing import Any

import pytest
from conftest import HAND_LOG, okf_validate
from fixtures.tools import tool
from mcp.server.mcpserver.exceptions import ToolError
from typer.testing import CliRunner, Result

from kmctl import app
from kmctl.okf import front_matter
from kmctl.scaffold import scaffold

KEY = "0b5c3a8e-1111-2222-3333-444455556666"


def _invoke(*args: str) -> Result:
    return CliRunner().invoke(app, list(args))


def _repo(root: Path) -> Path:
    scaffold(root)
    return root


def _handoff(root: Path, title: str, description: str, key: str = KEY) -> Any:
    """The JSON kmctl's new tool returns for a handoff with ``key``."""
    return tool(
        "new",
        kind="handoff",
        title=title,
        description=description,
        key=key,
        path=str(root),
    )


def test_existing_key_updates_in_place(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    first = _handoff(root, "Parser work", "Halfway.")
    page = root / first["path"]
    page.write_text(page.read_text() + "\nold notes\n")
    before = front_matter(page)

    second = _handoff(root, "Parser work, day two", "Nearly done.")
    after = front_matter(page)
    index = (root / ".okf/handoffs/index.md").read_text()

    assert second["path"] == first["path"] and second["updated"]
    assert sorted(p.name for p in (root / ".okf/handoffs").glob("*.md")) == [
        "index.md",
        page.name,
    ]
    assert after["description"] == "Nearly done."
    assert after["handoff_key"] == KEY
    assert "old notes" not in page.read_text()
    assert str(after["generated"]["at"]) >= str(before["generated"]["at"])
    assert after["stale_after"] >= before["stale_after"]
    assert index.count(f"({page.name})") == 1
    assert "Nearly done." in index


def test_unknown_key_creates_handoff(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    _handoff(root, "Parser work", "Halfway.")

    other = _handoff(root, "Lexer work", "Started.", key="another-session")

    assert front_matter(root / other["path"])["handoff_key"] == "another-session"
    assert len(list((root / ".okf/handoffs").glob("*.md"))) == 3


def test_handoff_bundle_validates(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    _handoff(root, "Parser work", "Halfway.")
    _handoff(root, "Parser work again", "Done.")

    check = okf_validate(root / ".okf")

    assert check.returncode == 0, check.stdout + check.stderr
    assert _invoke("check", "--path", str(root)).exit_code == 0


def test_key_only_on_handoffs(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    with pytest.raises(ToolError, match="refused:"):
        tool(
            "new", kind="decision", title="X", description="Y.", key=KEY, path=str(root)
        )


def test_empty_key_is_refused(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    for key in ("", "   "):
        with pytest.raises(ToolError, match="empty"):
            _handoff(root, "A work", "A.", key=key)

    assert not (root / ".okf/handoffs").exists()


def test_updates_on_later_days_write_no_log_line(tmp_path: Path) -> None:
    from datetime import UTC, datetime

    from kmctl.concepts import new_concept

    root = _repo(tmp_path)
    (root / ".okf/log.md").write_bytes(HAND_LOG)
    day1 = datetime(2026, 10, 15, 9, tzinfo=UTC)
    day2 = datetime(2026, 10, 16, 9, tzinfo=UTC)
    new_concept(root, "handoff", "Work", "Start.", now=day1, key=KEY)
    new_concept(root, "handoff", "Work", "More.", now=day1, key=KEY)
    new_concept(root, "handoff", "Work", "Even more.", now=day2, key=KEY)

    assert (root / ".okf/log.md").read_bytes() == HAND_LOG


def test_update_checks_the_title(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    _handoff(root, "Parser work", "Halfway.")

    with pytest.raises(ToolError, match="refused:"):
        _handoff(root, "!!!", "Bad title.")
