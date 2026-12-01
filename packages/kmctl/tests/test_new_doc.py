"""kmctl's new tool with kind doc: a docs/ page in its Diataxis folder, indexed."""

from pathlib import Path
from typing import Any

import pytest
from fixtures.tools import tool
from mcp.server.mcpserver.exceptions import ToolError
from typer.testing import CliRunner, Result

from kmctl import app
from kmctl.scaffold import scaffold

TYPES = {
    "tutorial": (
        "tutorials",
        ["What you will build", "Before you start", "Steps", "What you learned"],
    ),
    "how-to": ("how-to", ["Before you start", "Steps", "Check it worked"]),
    "reference": ("reference", ["Summary", "Details"]),
    "explanation": (
        "explanation",
        ["The question", "How it works", "Why it is this way"],
    ),
}


def _invoke(*args: str) -> Result:
    return CliRunner().invoke(app, list(args))


def _repo(root: Path) -> Path:
    scaffold(root)
    return root


def _new_doc(root: Path, kind: str, title: str) -> Any:
    """The JSON kmctl's new tool returns for a doc page."""
    return tool("new", kind="doc", doc_type=kind, title=title, path=str(root))


def test_new_doc_creates_page_per_type(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    for kind, (folder, headings) in TYPES.items():
        result = _new_doc(root, kind, f"First {kind}")
        page = root / "docs" / folder / f"first-{kind}.md"

        assert result["path"] == page.relative_to(root).as_posix()
        assert page.read_text().startswith("---\n"), kind
        assert f"\n# First {kind}\n" in page.read_text(), kind
        assert all(f"## {h}" in page.read_text() for h in headings), kind


def test_new_doc_indexes_page(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    _new_doc(root, "how-to", "Install it")

    assert "](install-it.md)" in (root / "docs/how-to/README.md").read_text()
    assert "](how-to/README.md)" in (root / "docs/README.md").read_text()
    assert _invoke("check", "--path", str(root)).exit_code == 0


def test_new_doc_refuses_without_index(tmp_path: Path) -> None:
    with pytest.raises(ToolError, match="kmctl init"):
        _new_doc(tmp_path, "how-to", "Install it")

    assert not (tmp_path / "docs").exists()


def test_new_doc_refuses_existing_page(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    _new_doc(root, "how-to", "Install it")
    page = root / "docs/how-to/install-it.md"
    page.write_text("# Mine\n")

    with pytest.raises(ToolError, match="refused:"):
        _new_doc(root, "how-to", "Install it")

    assert page.read_text() == "# Mine\n"


def test_new_doc_title_with_a_line_break_stays_listed(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    _new_doc(root, "how-to", "Install\nit")

    assert (
        "- [Install it](install-it.md)" in (root / "docs/how-to/README.md").read_text()
    )
    assert _invoke("check", "--path", str(root)).exit_code == 0


def test_new_concept_title_with_a_line_break_stays_listed(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    tool("new", kind="practice", title="Two\nlines", description="One.", path=str(root))

    assert _invoke("check", "--path", str(root)).exit_code == 0
