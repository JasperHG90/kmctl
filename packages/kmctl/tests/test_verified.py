"""kmctl verify is gone, and kmctl.verified holds what its callers still need (ADR 0067)."""

import ast
from pathlib import Path

import pytest

from kmctl import verified

SRC = Path(__file__).resolve().parents[1] / "src" / "kmctl"
#: The modules that use the moved names. review_due.py no longer needs any:
#: it compares each page with its own last commit and reads no verified entry.
CALLERS = ("summary.py", "accept.py")


def _imports(path: Path) -> set[str]:
    """The module names ``path`` imports, by ``import X`` or ``from X import``."""
    tree = ast.parse(path.read_text())
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
        elif isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
    return found


def test_verified_module_holds_the_moved_names() -> None:
    assert callable(verified.outside_verify)
    assert callable(verified._block)
    assert verified._PERSON.fullmatch("human:ada@example.com")


def test_verify_module_is_gone() -> None:
    assert not (SRC / "verify.py").exists()
    with pytest.raises(ModuleNotFoundError):
        __import__("kmctl.verify")


@pytest.mark.parametrize("path", sorted(SRC.rglob("*.py")), ids=lambda p: p.name)
def test_no_module_imports_kmctl_verify(path: Path) -> None:
    assert "kmctl.verify" not in _imports(path)


def test_verified_callers_import_kmctl_verified() -> None:
    """Every caller of the moved names reads them from kmctl.verified."""
    for name in CALLERS:
        assert "kmctl.verified" in _imports(SRC / name), name


@pytest.mark.parametrize(
    "by",
    ["human:ada", "human:ada@example.com", "human:a.b-c_d+e"],
)
def test_verified_person_accepts_a_person(by: str) -> None:
    assert verified._PERSON.fullmatch(by)


@pytest.mark.parametrize(
    "by",
    ["ada", "claude-opus/5.5", "human:", "human:ada smith", "agent:ada"],
)
def test_verified_person_refuses_anything_else(by: str) -> None:
    assert not verified._PERSON.fullmatch(by)


def test_verified_outside_verify_ignores_verified_and_stale_after() -> None:
    plain = "---\ntitle: x\n---\n\nBody.\n"
    checked = (
        "---\ntitle: x\nverified:\n  - by: human:ada\n    at: 2026-01-01T00:00:00Z\n"
        "stale_after: 2027-01-01\n---\n\nBody.\n"
    )
    edited = "---\ntitle: y\n---\n\nBody.\n"

    assert verified.outside_verify(plain) == verified.outside_verify(checked)
    assert verified.outside_verify(plain) != verified.outside_verify(edited)
    assert verified.outside_verify(None) is None
    assert verified.outside_verify("---\n: [\n---\n") == (None, "---\n: [\n---\n")


def test_verified_block_spans_a_top_level_value() -> None:
    head = ["title: x", "verified:", "  - by: human:ada", "    at: t", "tags: [a]"]

    assert verified._block(head, 1) == 4
    assert verified._block(head, 0) == 1
    assert verified._block(head, 4) == 5


@pytest.mark.parametrize(
    ("head", "expected"),
    [
        (["title: x"], ["title: x", "verified:", "  - by: human:b", "    at: t2"]),
        (
            ["verified:  # kept", "  - by: human:a", "    at: t1", "tags: [a]"],
            [
                "verified:  # kept",
                "  - by: human:a",
                "    at: t1",
                "  - by: human:b",
                "    at: t2",
                "tags: [a]",
            ],
        ),
        (
            ["verified: [{by: human:a, at: t1}]"],
            ['verified: [{by: human:a, at: t1}, {by: "human:b", at: "t2"}]'],
        ),
        (
            ["verified:", "  by: human:a", "  at: t1"],
            [
                "verified:",
                "  - by: human:a",
                "    at: t1",
                "  - by: human:b",
                "    at: t2",
            ],
        ),
    ],
    ids=["none", "block-list", "flow-list", "one-mapping"],
)
def test_verified_with_entry_appends_to_each_form(
    head: list[str], expected: list[str]
) -> None:
    assert verified.with_entry(head, "human:b", "t2") == expected
