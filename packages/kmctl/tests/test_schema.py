"""kmctl's schema tool returns the shape of each document kind, built from the table the writers use."""

import ast
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pytest
from fixtures.tools import tool
from jsonschema import Draft202012Validator
from mcp.server.mcpserver.exceptions import ToolError

from kmctl.briefing import build_briefing, render
from kmctl.concepts import new_concept
from kmctl.docs import new_doc
from kmctl.okf import ALLOWED_FIELDS, front_matter
from kmctl.scaffold import scaffold
from kmctl.supersede import supersede

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "packages" / "kmctl" / "src" / "kmctl"

KINDS = (
    "decision",
    "practice",
    "proposal",
    "prototype",
    "manifesto",
    "summary",
    "index",
    "section-index",
    "log",
    "architecture",
    "tutorial",
    "how-to",
    "reference",
    "explanation",
    "docs-index",
    "docs-folder-index",
)
NO_FRONT_MATTER = (
    "section-index",
    "log",
    "docs-index",
    "docs-folder-index",
)
DOC_PAGES = ("tutorial", "how-to", "reference", "explanation")


def _schema(kind: str) -> dict[str, Any]:
    """The schema kmctl's schema tool returns for ``kind``."""
    return tool("schema", kind=kind)


def _json_ready(value: Any) -> Any:
    """``value`` as JSON would carry it: PyYAML's date and datetime objects as ISO strings."""
    if isinstance(value, datetime | date):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _json_ready(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_json_ready(v) for v in value]
    return value


def _sections(path: Path) -> list[str]:
    """The ``##`` headings of ``path``'s body, in order, outside code fences."""
    found, fenced = [], False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and line.startswith("## "):
            found.append(line[3:].strip())
    return found


def _check(path: Path, kind: str) -> None:
    """Assert ``path`` matches ``kind``'s schema: its front matter and its ## sections."""
    schema = _schema(kind)
    errors = [
        e.message
        for e in Draft202012Validator(schema).iter_errors(
            _json_ready(front_matter(path))
        )
    ]
    assert not errors, (path, errors)
    sections, body = _sections(path), schema["x-kmctl-sections"]
    if isinstance(body, list):
        then = schema.get("x-kmctl-then", {}).get("pattern")
        assert sections[: len(body)] == body, (path, sections, body)
        rest = sections[len(body) :]
        assert not rest or (then and all(re.fullmatch(then, s) for s in rest)), (
            path,
            rest,
        )
    elif body is None:
        pass
    elif "pattern" in body:
        assert sections, path
        assert all(re.fullmatch(body["pattern"], s) for s in sections), (
            path,
            sections,
        )
    else:
        assert sections and sections[-1] == body["last"], (path, sections)


def _property_paths(schema: dict[str, Any], prefix: str = "") -> list[tuple[str, Any]]:
    """Each property in ``schema`` as (path in ALLOWED_FIELDS form, its schema)."""
    found = []
    for alt in [schema, *schema.get("anyOf", [])]:
        for name, sub in alt.get("properties", {}).items():
            path = f"{prefix}{name}"
            found.append((path, sub))
            found += _property_paths(sub, f"{path}.")
        if "items" in alt:
            found += _property_paths(alt["items"], f"{prefix.rstrip('.')}[].")
    return found


def test_schema_lists_every_kind() -> None:
    listed = tool("schema")

    assert set(listed) == set(KINDS) and all(listed.values())


def test_schema_lists_kinds_when_refusing_an_unknown_one() -> None:
    with pytest.raises(ToolError) as refused:
        tool("schema", kind="nonsense")

    assert "nonsense" in str(refused.value)
    assert all(kind in str(refused.value) for kind in KINDS)


@pytest.mark.parametrize("kind", KINDS)
def test_schema_is_valid(kind: str) -> None:
    schema = _schema(kind)

    Draft202012Validator.check_schema(schema)
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema.get("description")
    for path, sub in _property_paths(schema):
        single = re.sub(r"^(\w+)\.", r"\1[].", path)  # verified may be one mapping
        assert path in ALLOWED_FIELDS or single in ALLOWED_FIELDS, path
        assert sub.get("description"), path
    body = schema["x-kmctl-sections"]
    assert (
        body is None
        or (isinstance(body, list) and all(isinstance(s, str) for s in body))
        or set(body) in ({"pattern"}, {"last"})
    ), body
    then = schema.get("x-kmctl-then")
    assert then is None or (isinstance(body, list) and set(then) == {"pattern"}), then


@pytest.mark.parametrize("kind", DOC_PAGES)
def test_doc_page_front_matter_is_optional(kind: str) -> None:
    schema = _schema(kind)

    assert set(schema["properties"]) == {
        "description",
        "stale_after",
        "verified",
        "sources",
    }
    assert schema["required"] == []


@pytest.mark.parametrize("kind", NO_FRONT_MATTER)
def test_schema_is_valid_with_no_front_matter(kind: str) -> None:
    validator = Draft202012Validator(_schema(kind))

    assert validator.is_valid({})
    assert not validator.is_valid({"title": "x"})


def test_schema_is_valid_root_index_only_okf_version() -> None:
    validator = Draft202012Validator(_schema("index"))

    assert validator.is_valid({"okf_version": "0.2"})
    assert not validator.is_valid({})
    assert not validator.is_valid({"okf_version": "0.2", "title": "x"})


def test_schema_matches_what_kmctl_writes(tmp_path: Path) -> None:
    scaffold(tmp_path)
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text("")
    written: dict[str, str] = {
        "docs/README.md": "docs-index",
        ".okf/index.md": "index",
        ".okf/manifesto.md": "manifesto",
        ".okf/summary.md": "summary",
        ".okf/decisions/index.md": "section-index",
    }
    (first,) = (tmp_path / ".okf" / "decisions").glob("0001-*.md")
    written[first.relative_to(tmp_path).as_posix()] = "decision"
    for kind, folder in (
        ("decision", "decisions"),
        ("practice", "practices"),
        ("proposal", "proposals"),
        ("prototype", "prototypes"),
    ):
        result = new_concept(
            tmp_path,
            kind,
            f"A {kind}",
            "One sentence.",
            stale_after="30d",
            sources=["src/app.py"],
        )
        written[result.path] = kind
        written[f".okf/{folder}/index.md"] = "section-index"
    for doc_type in ("tutorial", "how-to", "reference", "explanation"):
        page = new_doc(tmp_path, doc_type, "A page").path
        written[page] = doc_type
        written[str(Path(page).parent / "README.md")] = "docs-folder-index"

    for rel, kind in written.items():
        _check(tmp_path / rel, kind)


def test_schema_matches_what_kmctl_writes_on_supersede(tmp_path: Path) -> None:
    scaffold(tmp_path)
    new_concept(tmp_path, "decision", "Later", "One.", draft=False)
    decisions = tmp_path / ".okf" / "decisions"
    (first,) = decisions.glob("0001-*.md")
    (second,) = decisions.glob("0002-*.md")
    supersede(tmp_path, "1", "2", "the new record replaces it")
    assert "\n\n> Superseded by [ADR 0002](" in first.read_text(encoding="utf-8")
    assert "\n## Supersedes\n\n- [ADR 0001]" in second.read_text(encoding="utf-8")

    _check(first, "decision")
    _check(second, "decision")


def test_schema_matches_what_kmctl_writes_on_a_stray_section(tmp_path: Path) -> None:
    path = tmp_path / "0001-x.md"
    path.write_text(
        "---\ntype: decision\ntitle: X\ndescription: X.\ntags: []\nstatus: stable\n"
        "generated:\n  by: human:x\n  at: 2026-10-16\n---\n\n## Context\n\n"
        "## Decision\n\n## Consequences\n\n## Revisit when\n\n## Notes\n"
    )

    with pytest.raises(AssertionError):
        _check(path, "decision")


def test_schema_matches_what_kmctl_writes_on_this_architecture_page() -> None:
    _check(ROOT / ".okf" / "architecture" / "overview.md", "architecture")


def test_schema_is_documented() -> None:
    from kmctl.mcp_server import schema

    assert "JSON Schema" in (schema.__doc__ or "")
    assert "schema gives a kind's shape" in " ".join(
        render(build_briefing(ROOT)).split()
    )


def _constants(path: Path) -> list[ast.AST]:
    return list(ast.walk(ast.parse(path.read_text(encoding="utf-8"))))


def test_schema_tables_have_one_definition() -> None:
    from kmctl import kinds

    skeletons = [
        k.sections for k in kinds.KINDS.values() if isinstance(k.sections, list)
    ]
    statuses = set(kinds.STATUS_VALUES)
    words = {"Depicts", "architecture", *statuses}
    assert statuses == {"draft", "stable", "deprecated"}
    for path in SRC.glob("*.py"):
        if path.name == "kinds.py":
            continue
        nodes = _constants(path)
        prose = {id(n.value) for n in nodes if isinstance(n, ast.Expr)}  # docstrings
        for node in nodes:
            if id(node) in prose:
                continue
            if isinstance(node, ast.Assign | ast.AnnAssign):
                targets = (
                    node.targets if isinstance(node, ast.Assign) else [node.target]
                )
                names = [t.id for t in targets if isinstance(t, ast.Name)]
                assert "SKELETONS" not in names, path
            if isinstance(node, ast.List | ast.Tuple | ast.Set):
                values = [
                    e.value
                    for e in node.elts
                    if isinstance(e, ast.Constant) and isinstance(e.value, str)
                ]
                assert values not in skeletons, (path, values)
                assert not statuses <= set(values), (path, values)
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                assert node.value not in words, (path, node.value)
                assert not re.search(
                    r"status: (draft|stable|deprecated)|## (Depicts|What this is for|Invariants|Values)\b",
                    node.value,
                ), (path, node.value)
    for name in ("concepts.py", "docs.py", "scaffold.py", "supersede.py"):
        imports = [
            n.module for n in _constants(SRC / name) if isinstance(n, ast.ImportFrom)
        ]
        assert "kmctl.kinds" in imports, name


def test_schema_decision_correction_is_one_line_per_stale_fact() -> None:
    """The decision schema says a Correction holds one line per stale fact and a changed decision gets a superseding record."""
    description = " ".join(_schema("decision")["description"].split())

    assert "one line per stale fact" in description
    assert "superseding record" in description
    assert "never rewritten" in description


def test_schema_decision_template_and_caps() -> None:
    """The decision schema names the template, the RFC 2119 key words and the 700/1000 body and 25/40 description caps, both warnings."""
    description = " ".join(_schema("decision")["description"].split())

    assert "The title is the decision as a sentence." in description
    assert (
        "The front matter's related lists the ADRs, proposals and prototypes"
        in description
    )
    assert "RFC 2119" in description and "RFC 8174" in description
    for word in ("MUST", "MUST NOT", "SHOULD", "SHOULD NOT", "MAY"):
        assert f"**{word}**" in description, word
    assert (
        "three ### subsections: What becomes easier, What becomes harder, "
        "Risks we accept" in description
    )
    assert "Revisit when holds one to three bullets" in description
    assert "body over 500 words, a target rather than a limit" in description
    assert "with a ### Who this affects subsection" in description
    assert "description over 25" in description
    assert "warns again over 700 or 40" in description


def test_schema_decision_corrections_section_order() -> None:
    """The decision schema lists Context, Decision, Consequences, Revisit when, then optional Supersedes and Corrections."""
    schema = _schema("decision")
    description = " ".join(schema["description"].split())
    then = schema["x-kmctl-then"]["pattern"]

    assert schema["x-kmctl-sections"] == [
        "Context",
        "Decision",
        "Consequences",
        "Revisit when",
    ]
    assert (
        "Context, Decision, Consequences, Revisit when, "
        "then, optionally, ## Supersedes and ## Corrections, in that order"
        in description
    )
    assert "- YYYY-MM-DD: <fact>." in description
    assert "a dated line under ## Corrections" in description
    for heading in ("Supersedes", "Corrections", "Correction, 2026-10-16"):
        assert re.fullmatch(then, heading), heading
    assert not re.fullmatch(then, "Notes")


def test_schema_decision_corrections_section_matches_an_old_and_a_new_record(
    tmp_path: Path,
) -> None:
    """A record with old dated Correction headings and one with Supersedes then Corrections both match the schema."""
    head = (
        "---\ntype: decision\ntitle: X\ndescription: X.\ntags: []\nstatus: stable\n"
        "generated:\n  by: human:x\n  at: 2026-10-16\n---\n\n# X\n\n## Context\n\n"
        "## Decision\n\n## Consequences\n\n## Revisit when\n\n"
    )
    old, new = tmp_path / "0001-old.md", tmp_path / "0002-new.md"
    old.write_text(head + "## Correction, 2026-10-16\n\nA fact.\n")
    new.write_text(
        head + "## Supersedes\n\n- [ADR 0001](0001-old.md): why.\n\n"
        "## Corrections\n\n- 2026-11-30: a fact.\n"
    )

    _check(old, "decision")
    _check(new, "decision")


def test_schema_decision_related_field() -> None:
    """The decision schema allows related, a list of paths from .okf/ with a leading /; no other kind carries it."""
    schema = _schema("decision")
    related = schema["properties"]["related"]

    assert related["type"] == "array"
    assert related["items"] == {"type": "string", "pattern": "^/"}
    assert "kmctl extension, ADR 0083" in related["description"]
    assert "related" not in schema["required"]
    for kind in ("practice", "proposal", "prototype", "manifesto"):
        assert "related" not in _schema(kind)["properties"], kind
