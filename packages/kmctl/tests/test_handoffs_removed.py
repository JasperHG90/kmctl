"""kmctl v2.1.0 has no handoffs: nothing it serves, briefs, installs or writes names them.

Each test drives kmctl from outside, as a harness or a person does: the MCP
server through its stdio client, ``kmctl briefing``, ``kmctl check`` and
``kmctl init`` through the CLI, and the files kmctl's APM package ships.
"""

import asyncio
import json
import os
import subprocess
import sys
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

import pytest
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from typer.testing import CliRunner, Result

from kmctl import app
from kmctl.scaffold import scaffold

PACKAGE = Path(__file__).resolve().parents[1] / "apm"
KMCTL = str(Path(sys.executable).with_name("kmctl"))
GIT = ["git", "-c", "user.email=o@e.com", "-c", "user.name=O"]

#: A live handoff as kmctl v2.0's new tool wrote it.
LIVE_HANDOFF = """\
---
type: handoff
title: "Parser work"
description: "Halfway through the parser."
tags: [handoff]
generated:
  by: process:kmctl/2.0.0
  at: 2026-12-01T10:00:00Z
stale_after: 2999-01-01T00:00:00Z
handoff_key: "0b5c3a8e-1111-2222-3333-444455556666"
---

# Parser work

## Summary

## Where it stands

## Next steps

## Key references
"""

#: An expired one: its stale_after has passed.
EXPIRED_HANDOFF = LIVE_HANDOFF.replace(
    "stale_after: 2999-01-01T00:00:00Z", "stale_after: 2020-01-01T00:00:00Z"
).replace("Parser work", "Old work")

#: The section index v2.0 wrote for them.
HANDOFFS_INDEX = """\
# Handoffs
- [Parser work](parser-work.md): Halfway through the parser.
- [Old work](old-work.md): Halfway through the parser.
"""


@pytest.fixture(autouse=True)
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A scratch HOME and Claude config folder, so the user's own install never shows."""
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home / ".claude"))
    return home


def _upgraded(root: Path) -> Path:
    """A committed repository set up by init, holding v2.0's .okf/handoffs/ with one live and one expired page."""
    root.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    scaffold(root)
    folder = root / ".okf" / "handoffs"
    folder.mkdir()
    (folder / "parser-work.md").write_text(LIVE_HANDOFF)
    (folder / "old-work.md").write_text(EXPIRED_HANDOFF)
    (folder / "index.md").write_text(HANDOFFS_INDEX)
    index = root / ".okf" / "index.md"
    index.write_text(
        index.read_text() + "- [Handoffs](handoffs/index.md): the handoffs.\n"
    )
    subprocess.run([*GIT, "-C", str(root), "add", "-A"], check=True)
    subprocess.run([*GIT, "-C", str(root), "commit", "-qm", "start"], check=True)
    return root


def _drive(root: Path, steps: Callable[[Client], Awaitable[Any]]) -> Any:
    """Start ``kmctl mcp`` in ``root``, run ``steps`` against it, and return what they return."""

    async def main() -> Any:
        params = StdioServerParameters(
            command=KMCTL,
            args=["mcp"],
            cwd=str(root),
            env={
                "PATH": os.environ["PATH"],
                "HOME": os.environ["HOME"],
                "CLAUDE_CODE_SESSION_ID": "0b5c3a8e-1111-2222-3333-444455556666",
            },
        )
        async with Client(params) as client:
            return await steps(client)

    return asyncio.run(main())


def _cli(*args: str) -> Result:
    return CliRunner().invoke(app, list(args))


# r1: the MCP server ---------------------------------------------------------------


def test_mcp_lists_no_handoffs_tool_and_new_offers_no_handoff(tmp_path: Path) -> None:
    root = _upgraded(tmp_path / "repo")

    async def steps(client: Client) -> Any:
        return (await client.list_tools()).tools, client.instructions

    tools, instructions = _drive(root, steps)
    [new] = [t for t in tools if t.name == "new"]

    assert "handoffs" not in {t.name for t in tools}
    assert "handoff" not in new.input_schema["properties"]["kind"]["enum"]
    assert "key" not in new.input_schema["properties"]
    assert "handoff" not in json.dumps(new.input_schema).lower()
    assert "handoff" not in (new.description or "").lower()
    assert "handoff" not in (instructions or "").lower()


def test_mcp_new_refuses_kind_handoff_naming_the_kinds(tmp_path: Path) -> None:
    root = _upgraded(tmp_path / "repo")
    before = sorted(p.as_posix() for p in (root / ".okf").rglob("*"))

    async def steps(client: Client) -> Any:
        result = await client.call_tool(
            "new", {"kind": "handoff", "title": "A", "description": "One."}
        )
        return bool(result.is_error), "".join(c.text for c in result.content)

    error, text = _drive(root, steps)

    assert error
    for kind in ("decision", "practice", "proposal", "prototype", "doc"):
        assert kind in text, text
    assert sorted(p.as_posix() for p in (root / ".okf").rglob("*")) == before


def test_mcp_handoffs_call_is_unknown(tmp_path: Path) -> None:
    root = _upgraded(tmp_path / "repo")

    async def steps(client: Client) -> Any:
        result = await client.call_tool("handoffs", {"path": str(root)})
        return bool(result.is_error)

    assert _drive(root, steps)


# r2: the briefing -----------------------------------------------------------------


def test_briefing_text_and_json_never_name_handoffs(tmp_path: Path) -> None:
    root = _upgraded(tmp_path / "repo")

    text = _cli("briefing", "--path", str(root))
    data = _cli("briefing", "--path", str(root), "--json")

    assert text.exit_code == 0 and data.exit_code == 0
    assert "handoff" not in text.stdout.lower()
    assert "handoff" not in data.stdout.lower()


def test_briefing_antigravity_never_names_handoffs(tmp_path: Path) -> None:
    root = _upgraded(tmp_path / "repo")
    stdin = json.dumps({"workspacePaths": [str(root)]})

    result = CliRunner().invoke(
        app, ["briefing", "--format", "antigravity"], input=stdin
    )

    assert result.exit_code == 0, result.output
    assert "injectSteps" in result.stdout
    assert "handoff" not in result.stdout.lower()


# r3: a leftover .okf/handoffs/ folder ---------------------------------------------


def test_leftover_handoffs_folder_passes_check(tmp_path: Path) -> None:
    root = _upgraded(tmp_path / "repo")

    result = _cli("check", "--path", str(root), "--json")

    assert result.exit_code == 0, result.output


def test_leftover_expired_page_is_listed_by_review_due(tmp_path: Path) -> None:
    root = _upgraded(tmp_path / "repo")

    async def steps(client: Client) -> Any:
        result = await client.call_tool("review_due", {"path": str(root)})
        assert not result.is_error
        return json.loads("".join(c.text for c in result.content))

    data = _drive(root, steps)

    assert "expired_handoffs" not in data
    due = {d["id"]: d["reasons"] for d in data["due"]}
    assert "handoffs/old-work" in due, data
    assert "handoffs/parser-work" not in due


# r4: what kmctl installs and writes -----------------------------------------------

SHIPPED = (
    "claude/.apm/instructions/okf-bundle.instructions.md",
    "claude/.apm/instructions/docs-layout.instructions.md",
    "antigravity/.apm/instructions/okf-bundle.instructions.md",
    "antigravity/.apm/instructions/docs-layout.instructions.md",
    "claude/.apm/hooks/hooks.json",
    "antigravity/.apm/hooks/hooks.json",
    ".apm/skills/write-docs/SKILL.md",
)


@pytest.mark.parametrize("rel", SHIPPED)
def test_installs_no_handoffs_in_the_package(rel: str) -> None:
    assert "handoff" not in (PACKAGE / rel).read_text(encoding="utf-8").lower()


def test_installs_no_handoffs_from_init(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / "AGENTS.md").write_text("# Agents\n")
    (root / "CLAUDE.md").write_text("# Claude\n")

    result = _cli("init", "--path", str(root))

    assert result.exit_code == 0, result.output
    assert "handoff" not in result.stdout.lower()
    written = [p for p in root.rglob("*") if p.is_file() and ".git" not in p.parts]
    assert any(p.name == "AGENTS.md" for p in written)
    for path in written:
        assert "handoff" not in path.read_text(encoding="utf-8").lower(), path
