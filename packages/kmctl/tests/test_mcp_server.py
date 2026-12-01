"""kmctl mcp, driven through the MCP SDK's stdio client as a harness drives it (ADR 0074).

Each test starts ``kmctl mcp`` in a scratch repository, the way Claude Code
and Antigravity start it, and compares what a tool writes or returns with
what the CLI verb writes or prints with ``--json``. A fake ``gh`` on PATH
gives the login the accept dialog fills in. The elicitation callback stands
in for the person: it answers accept, decline or cancel, or the client
declares no elicitation capability at all.
"""

import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Awaitable, Callable
from dataclasses import asdict
from pathlib import Path
from typing import Any

import pytest
from helpers import fill
from mcp import Client, types
from mcp.client.stdio import StdioServerParameters
from typer.main import get_command
from typer.testing import CliRunner

from kmctl import app
from kmctl.accept import accepted_text
from kmctl.concepts import new_concept
from kmctl.decisions import decision_sentence
from kmctl.docs import new_doc
from kmctl.handoffs import live_handoffs
from kmctl.kinds import KINDS
from kmctl.kinds import schema as kind_schema
from kmctl.mcp_server import INSTRUCTIONS
from kmctl.mv import mv as move_concept
from kmctl.review_due import review_due
from kmctl.scaffold import scaffold
from kmctl.supersede import supersede

REASON = "the new record replaces it"

KMCTL = str(Path(sys.executable).with_name("kmctl"))
TOOLS = {
    "new",
    "accept",
    "supersede",
    "mv",
    "check",
    "review_due",
    "handoffs",
    "schema",
    "decisions",
    "candidates",
}
GIT = ["git", "-c", "user.email=o@e.com", "-c", "user.name=O"]
DRAFT = ".okf/decisions/0002-use-a-queue.md"
STABLE = ".okf/decisions/0003-use-a-stream.md"
#: The Decision sentence the fixture's draft carries, which the dialog quotes.
SENTENCE = "We chose a queue over direct calls because jobs must survive a restart."
#: A time to the second, as kmctl writes generated.at, stale_after and verified at.
STAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
SESSION = "0b5c3a8e-1111-2222-3333-444455556666"


def _lib(value: Any) -> Any:
    """A library result as the JSON a tool returns: dataclasses as dicts, through JSON."""
    if isinstance(value, list):
        return json.loads(json.dumps([asdict(v) for v in value]))
    return json.loads(json.dumps(asdict(value)))


def _make_repo(root: Path) -> Path:
    """A committed git repository: init's bundle, a draft 0002 with a Decision sentence, a stable 0003 and a handoff."""
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    scaffold(root)
    new_concept(root, "decision", "Use a queue", "Use a queue.", draft=True)
    draft = root / DRAFT
    draft.write_text(
        draft.read_text().replace(
            "## Decision\n\n",
            f"## Decision\n\n{SENTENCE}\n\nAlso rejected: polling.\n\n",
        )
    )
    fill(draft)
    new_concept(root, "decision", "Use a stream", "Use a stream.")
    new_concept(root, "handoff", "Parser work", "Halfway.")
    subprocess.run([*GIT, "-C", str(root), "add", "-A"], check=True)
    subprocess.run([*GIT, "-C", str(root), "commit", "-qm", "start"], check=True)
    return root


@pytest.fixture(scope="module")
def template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The fixture repository, built once and copied for each test that writes."""
    return _make_repo(tmp_path_factory.mktemp("template") / "repo")


@pytest.fixture
def repo(template: Path, tmp_path: Path) -> Path:
    """A fresh copy of the fixture repository."""
    return Path(shutil.copytree(template, tmp_path / "repo", symlinks=True))


@pytest.fixture
def twin(template: Path, tmp_path: Path) -> Path:
    """A second copy, for the library to write in while the tool writes in ``repo``."""
    return Path(shutil.copytree(template, tmp_path / "twin", symlinks=True))


@pytest.fixture
def gh_bin(tmp_path: Path) -> Path:
    """A folder holding a fake gh whose ``gh api user`` prints ada."""
    folder = tmp_path / "bin"
    folder.mkdir()
    gh = folder / "gh"
    gh.write_text("#!/bin/sh\necho ada\n")
    gh.chmod(0o755)
    return folder


def _params(
    root: Path, gh_bin: Path | None, env: dict[str, str] | None
) -> StdioServerParameters:
    path = (
        os.environ["PATH"]
        if gh_bin is None
        else f"{gh_bin}{os.pathsep}{os.environ['PATH']}"
    )
    return StdioServerParameters(
        command=KMCTL, args=["mcp"], cwd=str(root), env={"PATH": path, **(env or {})}
    )


def drive(
    root: Path,
    steps: Callable[[Client], Awaitable[Any]],
    *,
    answer: Callable[[types.ElicitRequestParams], types.ElicitResult] | None = None,
    env: dict[str, str] | None = None,
    gh_bin: Path | None = None,
) -> Any:
    """Start ``kmctl mcp`` in ``root``, run ``steps`` against it and return what they return.

    With ``answer``, the client declares elicitation and ``answer`` stands in
    for the person; without it, the client declares no elicitation capability.
    """

    async def callback(
        _context: Any, params: types.ElicitRequestParams
    ) -> types.ElicitResult:
        assert answer is not None
        return answer(params)

    async def main() -> Any:
        client = Client(
            _params(root, gh_bin, env),
            elicitation_callback=callback if answer is not None else None,
        )
        async with client:
            return await steps(client)

    return asyncio.run(main())


async def call(client: Client, tool: str, **arguments: Any) -> tuple[bool, str]:
    """Call ``tool`` and return whether it is an error and its text."""
    result = await client.call_tool(tool, arguments)
    return bool(result.is_error), "".join(c.text for c in result.content)


async def ok(client: Client, tool: str, **arguments: Any) -> Any:
    """Call ``tool``, insist it succeeded, and return its JSON."""
    error, text = await call(client, tool, **arguments)
    assert not error, text
    return json.loads(text)


def _one(root: Path, tool: str, **arguments: Any) -> Any:
    """The JSON one successful call of ``tool`` returns."""
    return drive(root, lambda c: ok(c, tool, **arguments))


def _same(text: str) -> str:
    """``text`` with each time to the second masked, so two runs a second apart compare equal."""
    return STAMP.sub("<time>", text)


def _tree(root: Path) -> dict[str, str]:
    """Every file under .okf/ and docs/, masked by ``_same``."""
    return {
        p.relative_to(root).as_posix(): _same(p.read_text())
        for folder in (".okf", "docs")
        for p in sorted((root / folder).rglob("*"))
        if p.is_file()
    }


# r1: the tools, each matching its library function --------------------------------


def test_tools_listed_are_exactly_the_ten(repo: Path) -> None:
    async def steps(client: Client) -> Any:
        return {t.name: t.input_schema for t in (await client.list_tools()).tools}

    schemas = drive(repo, steps)

    assert set(schemas) == TOOLS
    for name, schema in schemas.items():
        assert ("path" in schema["properties"]) == (name != "schema"), name


@pytest.mark.parametrize(
    ("kind", "lib", "tool"),
    [
        (
            kind,
            lambda root, kind=kind: new_concept(
                root, kind, "Parser speed", "One sentence."
            ),
            {"kind": kind, "title": "Parser speed", "description": "One sentence."},
        )
        for kind in ("decision", "practice", "proposal", "prototype", "handoff")
    ]
    + [
        (
            "decision draft",
            lambda root: new_concept(
                root,
                "decision",
                "Use a cache",
                "Why.",
                draft=True,
                sources=["README.md"],
                stale_after="6m",
            ),
            {
                "kind": "decision",
                "title": "Use a cache",
                "description": "Why.",
                "draft": True,
                "sources": ["README.md"],
                "stale_after": "6m",
            },
        ),
        (
            "doc",
            lambda root: new_doc(root, "how-to", "Install it", "One line."),
            {
                "kind": "doc",
                "doc_type": "how-to",
                "title": "Install it",
                "description": "One line.",
            },
        ),
    ],
    ids=lambda v: v if isinstance(v, str) else None,
)
def test_new_matches_library(
    repo: Path,
    twin: Path,
    kind: str,
    lib: Callable[[Path], Any],
    tool: dict[str, Any],
) -> None:
    """new writes the bytes new_concept and new_doc write, index line included, for every kind, and returns their result."""
    (twin / "README.md").write_text("x\n")
    (repo / "README.md").write_text("x\n")
    expected = _lib(lib(twin))

    got = _one(repo, "new", path=str(repo), **tool)

    assert got == expected
    assert _tree(repo) == _tree(twin)


def test_supersede_matches_library(repo: Path, twin: Path) -> None:
    """The supersede tool writes the bytes the library's supersede writes, and returns its result."""
    expected = _lib(supersede(twin, "3", "2", REASON))

    got = _one(repo, "supersede", old="3", new="2", reason=REASON, path=str(repo))

    assert got == expected
    assert _tree(repo) == _tree(twin)


def test_mv_matches_library(repo: Path, twin: Path) -> None:
    args = ("decisions/0003-use-a-stream", "decisions/0004-use-a-stream")
    expected = _lib(move_concept(twin, *args))

    got = _one(repo, "mv", old=args[0], new=args[1], path=str(repo))

    assert got == expected
    assert _tree(repo) == _tree(twin)


def test_check_matches_cli(repo: Path, twin: Path) -> None:
    """check's findings are kmctl check --json's list; fix writes what --fix writes and names it."""
    for root in (repo, twin):
        (root / ".okf/decisions/index.md").write_text("# Decisions\n")
    result = CliRunner().invoke(
        app, ["check", "--fix", "--no-drafts", "--json", "--path", str(twin)]
    )
    expected = json.loads(result.stdout)

    got = _one(repo, "check", path=str(repo), fix=True, no_drafts=True)

    assert got["findings"] == expected
    assert any(f["check"] == "draft" for f in got["findings"])
    assert got["fixed"] == [".okf/decisions/index.md"]
    assert _tree(repo) == _tree(twin)


def test_read_tools_matches_library(repo: Path) -> None:
    """review_due, handoffs and schema return what the library gives for the same repository."""

    async def steps(client: Client) -> Any:
        return [
            await ok(client, "review_due", path=str(repo)),
            await ok(client, "handoffs", path=str(repo)),
            await ok(client, "schema"),
            await ok(client, "schema", kind="decision"),
        ]

    due, live, kinds, decision = drive(repo, steps)

    assert due == _lib(review_due(repo))
    assert live == _lib(live_handoffs(repo)) and live
    assert kinds == {name: f"{k.where}, {k.purpose}" for name, k in KINDS.items()}
    assert decision == kind_schema("decision")


def test_tools_relative_path_walks_up_to_the_repository(repo: Path) -> None:
    """A relative path resolves from the folder the server started in, up to the folder with .git."""
    start = repo / ".okf" / "decisions"

    got = _one(start, "decisions", path=".")

    assert [d["number"] for d in got] == ["0001", "0002", "0003"]


# Handoff keys ----------------------------------------------------------------------


def _handoffs(root: Path) -> list[str]:
    return sorted(
        p.name for p in (root / ".okf/handoffs").glob("*.md") if p.name != "index.md"
    )


def test_handoff_key_same_key_updates_in_place(repo: Path) -> None:
    async def steps(client: Client) -> Any:
        first = await ok(
            client, "new", kind="handoff", title="A", description="One.", key=SESSION
        )
        second = await ok(
            client, "new", kind="handoff", title="B", description="Two.", key=SESSION
        )
        return first, second

    first, second = drive(repo, steps)

    assert second["path"] == first["path"] and second["updated"]
    assert len(_handoffs(repo)) == 2


def test_handoff_key_from_the_session_variable_updates_in_place(repo: Path) -> None:
    """In Claude Code the server reads CLAUDE_CODE_SESSION_ID, so a second handoff with no key updates the first."""

    async def steps(client: Client) -> Any:
        first = await ok(client, "new", kind="handoff", title="A", description="One.")
        second = await ok(client, "new", kind="handoff", title="B", description="Two.")
        return first, second

    first, second = drive(repo, steps, env={"CLAUDE_CODE_SESSION_ID": SESSION})

    assert second["path"] == first["path"] and second["updated"]
    page = (repo / first["path"]).read_text()
    assert f'handoff_key: "{SESSION}"' in page


def test_handoff_key_unset_makes_a_new_file_each_time(repo: Path) -> None:
    """With no key and no session variable, as in Antigravity, each handoff is a new file."""

    async def steps(client: Client) -> Any:
        first = await ok(client, "new", kind="handoff", title="A", description="One.")
        second = await ok(client, "new", kind="handoff", title="B", description="Two.")
        return first, second

    first, second = drive(repo, steps)

    assert first["path"] != second["path"]
    assert len(_handoffs(repo)) == 3


def test_handoff_key_empty_is_refused(repo: Path) -> None:
    before = _tree(repo)

    error, text = drive(
        repo,
        lambda c: call(
            c, "new", kind="handoff", title="A", description="One.", key=" "
        ),
    )

    assert error and "refused:" in text and "key" in text
    assert _tree(repo) == before


def test_handoff_key_description_names_both_harnesses(repo: Path) -> None:
    async def steps(client: Client) -> Any:
        [tool] = [t for t in (await client.list_tools()).tools if t.name == "new"]
        return tool.input_schema["properties"]["key"]["description"]

    text = drive(repo, steps)

    assert "Claude Code" in text and "CLAUDE_CODE_SESSION_ID" in text
    assert "Antigravity" in text and "leave it out" in text


# Refusals --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("tool", "arguments", "fix"),
    [
        (
            "new",
            {"kind": "decision", "title": "X", "description": ""},
            "give one sentence",
        ),
        (
            "new",
            {"kind": "doc", "title": "X"},
            "tutorial, how-to, reference or explanation",
        ),
        (
            "new",
            {"kind": "doc", "doc_type": "how-to", "title": "X", "draft": True},
            "is not for a doc",
        ),
        ("decisions", {"status": "open"}, "give one of draft, stable, deprecated"),
        ("schema", {"kind": "nope"}, "give one of"),
        ("supersede", {"old": "2", "new": "2", "reason": "r"}, "give the new record"),
        ("decisions", {"path": "/no/such/folder"}, "absolute path"),
    ],
)
def test_refusal_is_a_tool_error_naming_the_fix(
    repo: Path, tool: str, arguments: dict[str, Any], fix: str
) -> None:
    error, text = drive(repo, lambda c: call(c, tool, **arguments))

    assert error
    assert f"Error executing tool {tool}: refused: " in text
    assert fix in text


# r2: accept behind elicitation -----------------------------------------------------


def _answer(
    action: str,
    by: str | None = None,
    seen: list[types.ElicitRequestParams] | None = None,
) -> Callable[[types.ElicitRequestParams], types.ElicitResult]:
    """A person who answers ``action``; on accept, with the form's default or ``by``."""

    def respond(params: types.ElicitRequestParams) -> types.ElicitResult:
        if seen is not None:
            seen.append(params)
        if action != "accept":
            return types.ElicitResult(action=action)
        default = params.requested_schema["properties"]["by"].get("default")
        return types.ElicitResult(action="accept", content={"by": by or default})

    return respond


def test_accept_elicit_quotes_the_decision_sentence(repo: Path, gh_bin: Path) -> None:
    seen: list[types.ElicitRequestParams] = []

    drive(
        repo,
        lambda c: call(c, "accept", number="2"),
        answer=_answer("decline", seen=seen),
        gh_bin=gh_bin,
    )

    [asked] = seen
    assert decision_sentence((repo / DRAFT).read_text()) == SENTENCE
    assert f'"{SENTENCE}"' in asked.message
    assert "ADR 0002: Use a queue" in asked.message


def test_accept_elicit_quotes_the_description_without_a_decision_sentence(
    repo: Path, gh_bin: Path
) -> None:
    old = repo / ".okf/decisions/0004-old-shape.md"
    old.write_text(
        '---\ntype: decision\ntitle: "ADR 0004: Old shape"\ndescription: '
        '"An old record\'s one line."\ntags: [decision]\ngenerated:\n  by: human:ada\n'
        "  at: 2026-01-01T00:00:00Z\nstatus: draft\n---\n\n# ADR 0004: Old shape\n\n"
        "## Context\n\nOld.\n"
    )
    seen: list[types.ElicitRequestParams] = []

    drive(
        repo,
        lambda c: call(c, "accept", number="4"),
        answer=_answer("decline", seen=seen),
        gh_bin=gh_bin,
    )

    [asked] = seen
    assert '"An old record\'s one line."' in asked.message


def test_accept_elicit_form_holds_the_identity_alone(repo: Path, gh_bin: Path) -> None:
    seen: list[types.ElicitRequestParams] = []

    drive(
        repo,
        lambda c: call(c, "accept", number="2"),
        answer=_answer("cancel", seen=seen),
        gh_bin=gh_bin,
    )

    [asked] = seen
    form = asked.requested_schema
    assert list(form["properties"]) == ["by"]
    assert form["properties"]["by"]["type"] == "string"
    assert form["properties"]["by"]["default"] == "human:ada"
    assert "boolean" not in json.dumps(form)


def test_accept_elicit_tool_takes_no_identity(repo: Path) -> None:
    async def steps(client: Client) -> Any:
        [tool] = [t for t in (await client.list_tools()).tools if t.name == "accept"]
        return tool.input_schema

    schema = drive(repo, steps)

    assert set(schema["properties"]) == {"number", "path"}
    assert schema["required"] == ["number"]


def test_accept_elicit_accept_writes_status_and_verified(
    repo: Path, gh_bin: Path
) -> None:
    """Only on accept: the bytes accepted_text gives, and a result naming the file, status and entry."""
    before = (repo / DRAFT).read_text()

    got = drive(
        repo,
        lambda c: ok(c, "accept", number="2", path=str(repo)),
        answer=_answer("accept"),
        gh_bin=gh_bin,
    )

    entry = got["verified"]
    assert got["accepted"] is True and got["action"] == "accept"
    assert got["path"] == DRAFT and got["status"] == "stable"
    assert entry["by"] == "human:ada" and STAMP.fullmatch(entry["at"])
    after = (repo / DRAFT).read_text()
    assert "status: stable\n" in after
    assert after == accepted_text(before, "human:ada", _parse(entry["at"]))
    for word in (DRAFT, "stable", "human:ada", entry["at"]):
        assert word in got["message"]


def test_accept_elicit_accept_writes_the_name_the_person_gave(
    repo: Path, gh_bin: Path
) -> None:
    got = drive(
        repo,
        lambda c: ok(c, "accept", number="0002"),
        answer=_answer("accept", by="human:grace"),
        gh_bin=gh_bin,
    )

    assert got["verified"]["by"] == "human:grace"
    assert "by: human:grace" in (repo / DRAFT).read_text()


@pytest.mark.parametrize("action", ["decline", "cancel"])
def test_accept_elicit_decline_or_cancel_writes_nothing(
    repo: Path, gh_bin: Path, action: str
) -> None:
    before = _tree(repo)

    got = drive(
        repo,
        lambda c: ok(c, "accept", number="2"),
        answer=_answer(action),
        gh_bin=gh_bin,
    )

    assert _tree(repo) == before
    assert got["accepted"] is False and got["action"] == action
    assert got["message"].startswith("Nothing was written")


def test_accept_elicit_refuses_a_stable_record_without_asking(
    repo: Path, gh_bin: Path
) -> None:
    seen: list[types.ElicitRequestParams] = []

    error, text = drive(
        repo,
        lambda c: call(c, "accept", number="3"),
        answer=_answer("accept", seen=seen),
        gh_bin=gh_bin,
    )

    assert error and "refused:" in text and "only a draft is accepted" in text
    assert seen == []


@pytest.mark.parametrize(
    ("number", "edit", "named"),
    [
        ("4", None, ["## Context is empty", "## Decision is empty"]),
        ("2", ("restart.", "restart. TODO: check"), ["holds TODO: We chose a queue"]),
    ],
)
def test_accept_elicit_refuses_an_unfilled_record_without_asking(
    repo: Path,
    gh_bin: Path,
    number: str,
    edit: tuple[str, str] | None,
    named: list[str],
) -> None:
    """An empty section or a TODO is refused in the dialog step, so no dialog shows and nothing is written."""
    if edit is None:
        new_concept(repo, "decision", "Use a bus", "Use a bus.", draft=True)
    else:
        (repo / DRAFT).write_text((repo / DRAFT).read_text().replace(*edit, 1))
    before = _tree(repo)
    seen: list[types.ElicitRequestParams] = []

    error, text = drive(
        repo,
        lambda c: call(c, "accept", number=number),
        answer=_answer("accept", seen=seen),
        gh_bin=gh_bin,
    )

    assert error and "refused:" in text and "not filled in" in text
    for part in named:
        assert part in text
    assert seen == []
    assert _tree(repo) == before


def _parse(at: str) -> Any:
    from datetime import UTC, datetime

    return datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)


# r3: no elicitation, cancel, and the routes ---------------------------------------


def _help_verbs() -> set[tuple[str, ...]]:
    def walk(group: Any, prefix: tuple[str, ...]) -> set[tuple[str, ...]]:
        found = set()
        for name, command in group.commands.items():
            words = (*prefix, name)
            found.add(words)
            if hasattr(command, "commands"):
                found |= walk(command, words)
        return found

    return walk(get_command(app), ())


def test_accept_no_elicitation_is_refused_with_both_routes(repo: Path) -> None:
    """A client that declared no elicitation capability is refused, and the file stays as it was."""
    before = (repo / DRAFT).read_bytes()

    error, text = drive(repo, lambda c: call(c, "accept", number="2"))

    assert error and text.startswith("Error executing tool accept: refused: ")
    assert "kmctl accept 2" in text
    assert "suggestion" in text and "pull request" in text
    assert (repo / DRAFT).read_bytes() == before
    assert ("accept",) in _help_verbs()


def test_no_elicitation_client_gets_every_other_tool(repo: Path) -> None:
    async def steps(client: Client) -> Any:
        return [
            await call(client, "decisions"),
            await call(client, "handoffs"),
            await call(client, "review_due"),
            await call(client, "schema"),
            await call(client, "check"),
            await call(
                client, "new", kind="practice", title="Measure", description="One."
            ),
            await call(
                client, "mv", old="practices/measure", new="practices/measure-first"
            ),
            await call(client, "supersede", old="3", new="2", reason="it is newer"),
        ]

    results = drive(repo, steps)

    assert [error for error, _ in results] == [False] * len(results), results


def test_accept_cancel_at_once_says_nothing_was_written_and_names_both_routes(
    repo: Path, gh_bin: Path
) -> None:
    """agy 1.5.20 declares elicitation and answers cancel at once, with no dialog."""
    before = (repo / DRAFT).read_bytes()

    got = drive(
        repo,
        lambda c: ok(c, "accept", number="2"),
        answer=_answer("cancel"),
        gh_bin=gh_bin,
    )

    assert (repo / DRAFT).read_bytes() == before
    message = got["message"]
    assert message.startswith("Nothing was written")
    assert "If no dialog showed" in message
    assert "kmctl accept 2" in message
    assert "suggestion" in message and "pull request" in message


def test_accept_decline_cancel_plain_nothing_written(repo: Path, gh_bin: Path) -> None:
    got = drive(
        repo,
        lambda c: ok(c, "accept", number="2"),
        answer=_answer("decline"),
        gh_bin=gh_bin,
    )

    assert got["message"] == "Nothing was written: the person declined decision 2."


def test_routes_in_the_accept_description_and_the_instructions(repo: Path) -> None:
    async def steps(client: Client) -> Any:
        [tool] = [t for t in (await client.list_tools()).tools if t.name == "accept"]
        return tool.description, client.instructions

    description, instructions = drive(repo, steps)

    assert instructions == INSTRUCTIONS
    for text in (description, instructions):
        flat = " ".join(text.split())
        assert "kmctl accept N" in flat
        assert "suggestion" in flat and "pull request" in flat
    assert ("accept",) in _help_verbs()


# r4: decisions ---------------------------------------------------------------------


def test_decisions_lists_every_record(repo: Path) -> None:
    got = _one(repo, "decisions")

    assert [(d["number"], d["status"]) for d in got] == [
        ("0001", "stable"),
        ("0002", "draft"),
        ("0003", "stable"),
    ]
    [draft] = [d for d in got if d["number"] == "0002"]
    assert draft["title"] == "ADR 0002: Use a queue"
    assert draft["description"] == "Use a queue."
    assert draft["id"] == "decisions/0002-use-a-queue" and draft["path"] == DRAFT
    assert all(d["accept"] == [] for d in got if d["status"] != "draft")


def test_decisions_draft_filter_lists_only_drafts(repo: Path) -> None:
    got = _one(repo, "decisions", status="draft")

    assert [d["number"] for d in got] == ["0002"]


def test_decisions_draft_names_every_accept_route(repo: Path) -> None:
    [draft] = _one(repo, "decisions", status="draft")

    routes = " | ".join(draft["accept"])
    assert "accept tool" in routes
    assert "kmctl accept 2" in routes
    assert "Commit suggestion" in routes and "pull request" in routes


# r9: supersede takes a reason ------------------------------------------------------


def test_supersede_reason_is_required_by_the_tool(repo: Path) -> None:
    async def steps(client: Client) -> Any:
        [tool] = [t for t in (await client.list_tools()).tools if t.name == "supersede"]
        missing = await call(client, "supersede", old="3", new="2")
        empty = await call(client, "supersede", old="3", new="2", reason=" ")
        return tool.input_schema, missing, empty

    schema, missing, empty = drive(repo, steps)

    assert "reason" in schema["required"]
    assert missing[0] and empty[0]
    assert "refused:" in empty[1] and "reason" in empty[1]
    assert "status: stable" in (repo / STABLE).read_text()


def test_supersede_reason_and_part_land_in_the_bullet(repo: Path) -> None:
    _one(
        repo,
        "supersede",
        old="3",
        new="2",
        reason="queues survive a restart",
        part="transport",
    )

    old = (repo / STABLE).read_text()
    assert "status: stable\n" in old
    assert "the transport is superseded by [ADR 0002](0002-use-a-queue.md)." in old
    new = (repo / DRAFT).read_text()
    assert new.rstrip().endswith(
        "## Supersedes\n\n- The transport of [ADR 0003](0003-use-a-stream.md): "
        "queues survive a restart."
    )


def test_accept_elicit_form_asks_for_human_id_and_refuses_another(
    repo: Path, gh_bin: Path
) -> None:
    """The form's by field carries the human: pattern; a typed name without it is refused in dialog terms, writing nothing."""
    seen: list[types.ElicitRequestParams] = []
    before = _tree(repo)

    error, text = drive(
        repo,
        lambda c: call(c, "accept", number="2"),
        answer=_answer("accept", by="ada", seen=seen),
        gh_bin=gh_bin,
    )

    [asked] = seen
    assert asked.requested_schema["properties"]["by"]["pattern"].startswith("^human:")
    assert error
    assert "the identity must look like human:<your id>" in text
    assert "nothing was written" in text
    assert "--by" not in text
    assert _tree(repo) == before
