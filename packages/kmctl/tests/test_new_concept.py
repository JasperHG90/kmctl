import json
import os
import re
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from fixtures.tools import tool
from helpers import HAND_LOG, fill, okf_validate
from mcp.server.mcpserver.exceptions import ToolError
from typer.testing import CliRunner, Result

from kmctl import app
from kmctl.concepts import new_concept, stale_after_time
from kmctl.kinds import PLAIN_RULE
from kmctl.okf import ALLOWED_FIELDS, as_datetime, front_matter

SKELETONS = {
    "decision": [
        "## Context",
        "## Decision",
        "## Consequences",
        "## Revisit when",
    ],
    "practice": ["## What happened", "## The lesson", "## Evidence"],
    "proposal": ["## Problem", "## Proposal", "## Open questions"],
    "prototype": ["## Question", "## Method", "## Results", "## Conclusion"],
}


def _invoke(*args: str) -> Result:
    return CliRunner().invoke(app, list(args))


def _repo(root: Path) -> Path:
    """A repository set up with kmctl init."""
    assert _invoke("init", "--path", str(root)).exit_code == 0
    return root


@dataclass
class _Made:
    """What one call of kmctl's new tool gave: its JSON, or the refusal."""

    data: dict[str, Any] | None
    error: str = ""

    @property
    def ok(self) -> bool:
        return self.data is not None


def _new(root: Path, kind: str, title: str, **arguments: Any) -> _Made:
    """Call kmctl's new tool for ``kind`` with the description ``About TITLE.``."""
    try:
        data = tool(
            "new",
            kind=kind,
            title=title,
            description=arguments.pop("description", f"About {title}."),
            path=str(root),
            **arguments,
        )
    except ToolError as error:
        return _Made(None, str(error))
    return _Made(data)


def _path(root: Path, kind: str, title: str, **arguments: Any) -> Path:
    made = _new(root, kind, title, **arguments)
    assert made.ok, made.error
    assert made.data is not None
    return root / made.data["path"]


def test_new_creates_each_kind(tmp_path: Path) -> None:
    _repo(tmp_path)

    expected = {
        "decision": (
            ".okf/decisions/0002-first-decision.md",
            "ADR 0002: First decision",
        ),
        "practice": (".okf/practices/first-practice.md", "First practice"),
        "proposal": (".okf/proposals/first-proposal.md", "First proposal"),
        "prototype": (".okf/prototypes/first-prototype/README.md", "First prototype"),
    }
    for kind, headings in SKELETONS.items():
        path = _path(tmp_path, kind, f"First {kind}")
        meta = front_matter(path)
        body = path.read_text()

        assert path.relative_to(tmp_path).as_posix() == expected[kind][0]
        assert meta["title"] == expected[kind][1]
        assert meta["type"] == kind
        assert meta["description"] == f"About First {kind}."
        assert {"title", "tags", "generated"} <= meta.keys()
        assert all(h in body for h in headings), kind
    assert (tmp_path / ".okf/prototypes/first-prototype/README.md").is_file()
    assert (tmp_path / ".okf/decisions/0002-first-decision.md").is_file()


def test_new_numbers_and_dates(tmp_path: Path) -> None:
    _repo(tmp_path)
    (tmp_path / ".okf/decisions").mkdir(exist_ok=True)
    (tmp_path / ".okf/decisions/0007-earlier.md").write_text(
        "---\ntype: decision\n---\n"
    )

    decision = _path(tmp_path, "decision", "Use a queue")
    practice = _path(tmp_path, "practice", "Measure the queue")

    assert decision.name == "0008-use-a-queue.md"
    assert front_matter(practice).get("stale_after") is None


def test_new_numbers_past_9999(tmp_path: Path) -> None:
    _repo(tmp_path)
    (tmp_path / ".okf/decisions").mkdir(exist_ok=True)
    (tmp_path / ".okf/decisions/10000-earlier.md").write_text(
        "---\ntype: decision\n---\n"
    )

    assert _path(tmp_path, "decision", "Use a queue").name == "10001-use-a-queue.md"


def test_new_creates_section(tmp_path: Path) -> None:
    _repo(tmp_path)

    _new(tmp_path, "practice", "Measure first")

    assert (tmp_path / ".okf/practices/index.md").is_file()
    assert "(practices/index.md)" in (tmp_path / ".okf/index.md").read_text()


def test_new_indexes_and_validates(tmp_path: Path) -> None:
    _repo(tmp_path)

    for kind in SKELETONS:
        assert _new(tmp_path, kind, f"One {kind}").ok

    assert (
        "(0002-one-decision.md)" in (tmp_path / ".okf/decisions/index.md").read_text()
    )
    assert (
        "(one-prototype/README.md)"
        in (tmp_path / ".okf/prototypes/index.md").read_text()
    )
    fill(tmp_path / ".okf/decisions/0002-one-decision.md")
    assert _invoke("check", "--path", str(tmp_path)).exit_code == 0
    check = okf_validate(tmp_path / ".okf")
    assert check.returncode == 0, check.stdout + check.stderr


@pytest.mark.parametrize("kind", SKELETONS)
def test_new_concept_no_log_write(tmp_path: Path, kind: str) -> None:
    """Creating a concept leaves a kept log as it was."""
    _repo(tmp_path)
    log = tmp_path / ".okf/log.md"
    log.write_bytes(HAND_LOG)

    new_concept(tmp_path, kind, f"One {kind}", "One sentence.")

    assert log.read_bytes() == HAND_LOG


def test_new_refuses_existing(tmp_path: Path) -> None:
    """A second practice with the same title is refused."""
    _repo(tmp_path)
    _new(tmp_path, "practice", "Same title")
    before = {p: p.read_text() for p in (tmp_path / ".okf").rglob("*.md")}

    result = _new(tmp_path, "practice", "Same title")

    assert not result.ok
    assert {p: p.read_text() for p in (tmp_path / ".okf").rglob("*.md")} == before


def test_new_title_with_brackets_stays_listed(tmp_path: Path) -> None:
    _repo(tmp_path)

    result = _new(tmp_path, "practice", "Use [WIP] flags")

    assert result.ok, result.error
    index = (tmp_path / ".okf/practices/index.md").read_text()
    assert "- [Use (WIP) flags](use-wip-flags.md)" in index
    assert _invoke("check", "--path", str(tmp_path)).exit_code == 0


def test_new_title_with_accents_keeps_its_letters(tmp_path: Path) -> None:
    _repo(tmp_path)

    path = _path(tmp_path, "practice", "Café état")

    assert path.name == "cafe-etat.md"


def test_new_description_newline_stays_on_one_line(tmp_path: Path) -> None:
    _repo(tmp_path)

    _new(tmp_path, "practice", "Two lines", description="First.\nSecond.")

    index = (tmp_path / ".okf/practices/index.md").read_text()
    assert "- [Two lines](two-lines.md): First. Second.\n" in index


# Draft decisions: a draft by default, stable only with draft=false


@pytest.mark.parametrize(
    ("given", "status"), [({}, "draft"), ({"draft": False}, "stable")]
)
def test_new_decision_draft_default_is_a_draft(
    tmp_path: Path, given: dict[str, bool], status: str
) -> None:
    """The new tool writes a decision as a draft unless told draft=false, since only a person accepts one."""
    _repo(tmp_path)

    path = _path(tmp_path, "decision", "Use a queue", **given)

    assert front_matter(path)["status"] == status


def test_new_decision_draft_default_leaves_other_kinds_their_status(
    tmp_path: Path,
) -> None:
    """A practice gets its own status with no draft argument: the draft default is for decisions only."""
    _repo(tmp_path)

    path = _path(tmp_path, "practice", "Pin tools")

    assert front_matter(path).get("status") != "draft"


def test_new_decision_draft_writes_status_draft(tmp_path: Path) -> None:
    _repo(tmp_path)

    draft = _path(tmp_path, "decision", "Use a queue", draft=True)
    accepted = _path(tmp_path, "decision", "Use a cache", draft=False)

    assert front_matter(draft)["status"] == "draft"
    assert draft.read_text().count("status:") == 1
    assert front_matter(accepted)["status"] == "stable"
    fill(draft)
    fill(accepted)
    assert _invoke("check", "--path", str(tmp_path)).exit_code == 0
    check = okf_validate(tmp_path / ".okf")
    assert check.returncode == 0, check.stdout + check.stderr


@pytest.mark.parametrize("kind", ["practice", "proposal", "prototype"])
def test_new_draft_refused_for_other_kinds(tmp_path: Path, kind: str) -> None:
    _repo(tmp_path)
    before = {p: p.read_text() for p in (tmp_path / ".okf").rglob("*.md")}

    result = _new(tmp_path, kind, "Refused", draft=True)

    assert result.error == (
        "Error executing tool new: refused: draft is for decisions only; leave it out"
    )
    assert {p: p.read_text() for p in (tmp_path / ".okf").rglob("*.md")} == before


# Freshness: stale_after and sources


NOW = datetime(2026, 1, 31, 12, 30, tzinfo=UTC)


def _stale_after(path: Path) -> datetime | None:
    return as_datetime(front_matter(path).get("stale_after"))


def test_new_stale_after_for_every_kind(tmp_path: Path) -> None:
    _repo(tmp_path)

    for kind in SKELETONS:
        path = _path(tmp_path, kind, f"Timed {kind}", stale_after="30d")
        written = as_datetime(front_matter(path)["generated"]["at"])

        assert written is not None
        assert _stale_after(path) == written + timedelta(days=30), kind


def test_new_stale_after_forms(tmp_path: Path) -> None:
    _repo(tmp_path)
    expected = {
        "30d": datetime(2026, 3, 2, 12, 30, tzinfo=UTC),
        "12w": datetime(2026, 4, 25, 12, 30, tzinfo=UTC),
        "1m": datetime(2026, 2, 28, 12, 30, tzinfo=UTC),  # clamped to the month's end
        "6m": datetime(2026, 7, 31, 12, 30, tzinfo=UTC),
        "13m": datetime(2027, 2, 28, 12, 30, tzinfo=UTC),
        "1y": datetime(2027, 1, 31, 12, 30, tzinfo=UTC),
        "2027-01-15": datetime(2027, 1, 15, tzinfo=UTC),
        "2027-01-15T08:00:00Z": datetime(2027, 1, 15, 8, tzinfo=UTC),
        "2027-01-15T10:00:00+02:00": datetime(2027, 1, 15, 8, tzinfo=UTC),
    }
    for i, (value, when) in enumerate(expected.items()):
        result = new_concept(
            tmp_path, "practice", f"Form {i}", "One.", now=NOW, stale_after=value
        )

        assert _stale_after(tmp_path / result.path) == when, value
        assert (
            f"stale_after: {when:%Y-%m-%dT%H:%M:%SZ}\n"
            in (tmp_path / result.path).read_text()
        )


def test_new_stale_after_leap_day_year() -> None:
    leap = datetime(2028, 2, 29, tzinfo=UTC)

    assert stale_after_time("1y", leap) == datetime(2029, 2, 28, tzinfo=UTC)


def test_new_stale_after_refused(tmp_path: Path) -> None:
    _repo(tmp_path)
    before = {p: p.read_text() for p in (tmp_path / ".okf").rglob("*.md")}
    today = datetime.now(UTC).date().isoformat()

    for value in ("2020-01-01", today, "0d", "soon", "30x", "-3d", "2027-13-01", ""):
        for kind in ("decision", "practice"):
            result = _new(tmp_path, kind, "Refused", stale_after=value)

            assert not result.ok, value
            assert f"stale_after {value!r}" in result.error, value
    assert {p: p.read_text() for p in (tmp_path / ".okf").rglob("*.md")} == before


def test_new_source_written_in_order(tmp_path: Path) -> None:
    _repo(tmp_path)
    for rel in ("src/b.py", "src/a.py", ".okf/practices/notes.txt"):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("x\n")

    path = _path(
        tmp_path,
        "practice",
        "Sourced",
        sources=["src/b.py", "notes.txt", "/manifesto", "src/a.py"],
    )

    assert front_matter(path)["sources"] == [
        {"resource": "src/b.py"},
        {"resource": "notes.txt"},
        {"resource": "/manifesto"},
        {"resource": "src/a.py"},
    ]
    for kind in ("decision", "proposal", "prototype"):
        other = _path(tmp_path, kind, f"Sourced {kind}", sources=["src/a.py"])
        assert front_matter(other)["sources"] == [{"resource": "src/a.py"}], kind


def test_new_source_accepts_untracked_file_without_git(tmp_path: Path) -> None:
    _repo(tmp_path)
    (tmp_path / "new.py").write_text("x\n")

    result = _new(tmp_path, "decision", "Untracked", sources=["new.py"])

    assert result.ok, result.error


def test_new_source_refused(tmp_path: Path) -> None:
    _repo(tmp_path)
    (tmp_path / "src").mkdir()
    (tmp_path / "src/a.py").write_text("x\n")
    (tmp_path.parent / "outside.py").write_text("x\n")
    before = {p: p.read_text() for p in (tmp_path / ".okf").rglob("*.md")}

    for value in ("src/missing.py", "../outside.py", " "):
        result = _new(tmp_path, "decision", "Refused", sources=["src/a.py", value])

        assert not result.ok, value
        assert f"source {value!r}" in result.error, value
    assert {p: p.read_text() for p in (tmp_path / ".okf").rglob("*.md")} == before


def _git(root: Path, *args: str, date: str = "2026-01-01T00:00:00+00:00") -> None:
    env = os.environ | {
        "GIT_AUTHOR_DATE": date,
        "GIT_COMMITTER_DATE": date,
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.com",
    }
    subprocess.run(["git", *args], cwd=root, env=env, check=True, capture_output=True)


def test_new_source_changed_makes_concept_due(tmp_path: Path) -> None:
    _git(tmp_path, "init", "-q", "-b", "main")
    _repo(tmp_path)
    (tmp_path / "src").mkdir()
    (tmp_path / "src/app.py").write_text("x = 1\n")
    path = _path(tmp_path, "decision", "Use app", sources=["src/app.py"])
    text = path.read_text()
    path.write_text(
        text.replace(
            "tags: [decision]\n",
            "tags: [decision]\nverified:\n  - {by: 'human:j', at: '2026-06-01T00:00:00Z'}\n",
        )
    )
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "c")

    def reasons() -> list[str]:
        data = tool("review_due", path=str(tmp_path))
        rel = path.relative_to(tmp_path).as_posix()
        return [r for d in data["due"] if d["path"] == rel for r in d["reasons"]]

    assert reasons() == []
    (tmp_path / "src/app.py").write_text("x = 2\n")
    _git(tmp_path, "commit", "-q", "-am", "c", date="2026-09-01T00:00:00+00:00")

    assert reasons() == ["source changed: src/app.py"]


def test_new_freshness_valid(tmp_path: Path) -> None:
    _repo(tmp_path)
    (tmp_path / "src").mkdir()
    (tmp_path / "src/app.py").write_text("x\n")

    for kind in SKELETONS:
        result = _new(
            tmp_path, kind, f"Fresh {kind}", stale_after="6m", sources=["src/app.py"]
        )
        assert result.ok, result.error

    written: set[str] = set()
    for page in (tmp_path / ".okf").rglob("*.md"):
        meta = front_matter(page)
        written |= set(meta)
        written |= {f"sources[].{k}" for s in meta.get("sources", []) for k in s}
    assert {"stale_after", "sources", "sources[].resource"} <= written
    assert written <= set(ALLOWED_FIELDS), written - set(ALLOWED_FIELDS)
    check = okf_validate(tmp_path / ".okf")
    assert check.returncode == 0, check.stdout + check.stderr
    assert "warn" not in (check.stdout + check.stderr).lower()


def test_new_freshness_documented() -> None:
    """The new tool's stale_after and sources, and their forms, are in its schema and the MCP tools reference."""
    import asyncio

    from kmctl.mcp_server import server

    [new] = [t for t in asyncio.run(server.list_tools()) if t.name == "new"]
    props = new.input_schema["properties"]
    reference = (Path(__file__).parents[3] / "docs/reference/mcp-tools.md").read_text()

    for option in ("stale_after", "sources"):
        assert props[option]["description"], option
        assert f"`{option}`" in reference, option
    for form in ("30d", "12w", "6m", "1y", "2027-01-15"):
        assert form in props["stale_after"]["description"], form
        assert form in reference, form


def test_stale_after_refused_odd_counts(tmp_path: Path) -> None:
    from kmctl.concepts import ConceptError

    for value in ("9" * 5000 + "d", "\u0663d", "1234567d"):
        with pytest.raises(ConceptError) as err:
            stale_after_time(value, NOW)
        assert "stale_after" in str(err.value), value


# The short shape a new decision is written in -------------------------------


def _comments(text: str) -> list[str]:
    """Each HTML comment in ``text``, whitespace collapsed."""
    return [" ".join(c.split()) for c in re.findall(r"<!--(.*?)-->", text, re.DOTALL)]


def test_new_decision_template_has_a_comment_per_section(tmp_path: Path) -> None:
    """A new decision holds related: [] in its front matter, the plain-language comment, then each section and Consequences subsection with its comment, then the Supersedes note; no callout or Related work section."""
    _repo(tmp_path)

    text = _path(tmp_path, "decision", "Use a queue").read_text()
    body = text.split("# ADR 0002: Use a queue", 1)[1]
    (
        intro,
        context,
        who,
        decision,
        consequences,
        easier,
        harder,
        risks,
        revisit,
        supersedes,
    ) = _comments(body)

    assert re.findall(r"^(##+ .+)$", body, re.MULTILINE) == [
        "## Context",
        "### Who this affects",
        "## Decision",
        "## Consequences",
        "### What becomes easier",
        "### What becomes harder",
        "### Risks we accept",
        "## Revisit when",
    ]
    assert ">" not in re.sub(r"<!--.*?-->", "", body, flags=re.DOTALL)
    flat = " ".join(body.split())  # comments are compared with whitespace collapsed
    assert flat.index(intro) < flat.index("## Context")
    assert PLAIN_RULE in intro
    assert "The title is the decision as a sentence." in intro
    assert "500" in intro and "700" in intro and "25" in intro and "40" in intro
    order = [
        ("## Context", context),
        ("### Who this affects", who),
        ("## Decision", decision),
        ("## Consequences", consequences),
        ("### What becomes easier", easier),
        ("### What becomes harder", harder),
        ("### Risks we accept", risks),
        ("## Revisit when", revisit),
    ]
    for (heading, comment), (after, _) in zip(order, [*order[1:], ("", "")]):
        assert flat.index(heading) < flat.index(comment), heading
        if after:
            assert flat.index(comment) < flat.index(after), heading
    assert "About 100 words" in context
    assert "people and teams" in who
    assert "\nrelated: []\n" in text.split("\n---", 1)[0] + "\n"
    assert "front matter's related" in intro
    parts = [
        "- What we decided, in one or two sentences.",
        "- Why we decided it, in one or two sentences.",
        "- Why we prefer it over the alternatives, in one or two sentences",
        "Then each requirement as its own bullet.",
    ]
    for part in parts:
        assert part in decision, part
    assert [decision.index(p) for p in parts] == sorted(
        decision.index(p) for p in parts
    ), "the Decision comment lists its parts out of order"
    assert "One to three bullets" in revisit
    assert "the supersede tool adds a last ## Supersedes section" in supersedes
    assert "do not write it by hand" in supersedes


def test_new_decision_rfc_2119_key_words_in_the_decision_comment(
    tmp_path: Path,
) -> None:
    """The comment under ## Decision asks for requirements in the bold-capital RFC 2119 key words, as RFC 8174 reads them."""
    _repo(tmp_path)

    text = _path(tmp_path, "decision", "Use a queue").read_text()
    decision = " ".join(
        text.split("## Decision", 1)[1].split("## Consequences", 1)[0].split()
    )

    assert "RFC 2119" in decision and "RFC 8174" in decision
    for word in ("MUST", "MUST NOT", "SHOULD", "SHOULD NOT", "MAY"):
        assert f"**{word}**" in decision, word
    assert "only in capitals" in decision


def test_new_decision_short_shape_template_counts_no_words(tmp_path: Path) -> None:
    """An unfilled template's comments never count toward the caps; it fails only as unfilled."""
    _repo(tmp_path)
    _path(tmp_path, "decision", "Use a queue")

    result = _invoke("check", "--path", str(tmp_path), "--json")

    errors = {f["check"] for f in json.loads(result.stdout) if f["level"] == "error"}
    assert errors == {"decision-unfilled"}, result.output
    assert [
        f for f in json.loads(result.stdout) if f["check"] == "decision-length"
    ] == []
