"""Every verb's help says what it produces, gives an example for each input and fits 80 columns."""

import asyncio
import re
import subprocess
import sys
from pathlib import Path

import pytest
from helpers import HAND_LOG, fill, plain
from typer.core import TyperGroup, TyperOption
from typer.main import get_command
from typer.testing import CliRunner

from kmctl import app
from kmctl.concepts import new_concept

ROOT = Path(__file__).resolve().parents[3]


def _verbs(
    group: TyperGroup, prefix: tuple[str, ...] = ()
) -> dict[tuple[str, ...], object]:
    """Every leaf command under ``group``, keyed by the words that invoke it."""
    found = {}
    for name, command in group.commands.items():
        if isinstance(command, TyperGroup):
            found |= _verbs(command, (*prefix, name))
        else:
            found[(*prefix, name)] = command
    return found


VERBS = _verbs(get_command(app))
#: Wording that says a verb writes a line to .okf/log.md, which no verb does
#: (ADR 0066). The union merge for a log people keep by hand, and mv leaving
#: the log out of the lines it lists, are not log lines kmctl writes.
LOG_WRITE = re.compile(
    r"log line|\blogs\b|log\.md line|line (to|in) \.okf/log\.md|"
    r"index\.md, log\.md|to the log\b",
    re.IGNORECASE,
)
IDS = [" ".join(words) for words in VERBS]


@pytest.mark.parametrize("words", VERBS, ids=IDS)
def test_help_renders_at_80_columns(words: tuple[str, ...]) -> None:
    result = CliRunner().invoke(
        app, [*words, "--help"], env={"COLUMNS": "80"}, terminal_width=80
    )

    assert result.exit_code == 0, result.output
    assert all(len(plain(line)) <= 80 for line in result.stdout.splitlines())


@pytest.mark.parametrize("words", VERBS, ids=IDS)
def test_help_names_what_the_verb_produces(words: tuple[str, ...]) -> None:
    command = VERBS[words]

    assert command.help and command.help.strip().splitlines()[0].endswith(".")


@pytest.mark.parametrize("words", VERBS, ids=IDS)
def test_every_input_has_an_example(words: tuple[str, ...]) -> None:
    command = VERBS[words]
    inputs = [p for p in command.params if isinstance(p, TyperOption) and not p.is_flag]

    assert all(p.metavar for p in inputs), [p.name for p in inputs if not p.metavar]
    assert "Examples" in (command.epilog or "")


@pytest.mark.parametrize("words", VERBS, ids=IDS)
def test_help_names_no_log_line(words: tuple[str, ...]) -> None:
    """No verb's help, options included, says it writes a line to .okf/log.md."""
    result = CliRunner().invoke(app, [*words, "--help"], terminal_width=200)
    text = " ".join(plain(result.stdout).replace("│", " ").split())

    assert not LOG_WRITE.search(text), LOG_WRITE.search(text)


def test_json_names_no_log_line(tmp_path: Path) -> None:
    """The writing verbs' --json output names no .okf/log.md, even with a kept log."""
    root = str(tmp_path)
    subprocess.run(["git", "init", "-q", root], check=True)
    runs = [["init"], ["accept", "2", "--by", "human:ada"]]
    for i, words in enumerate(runs):
        result = CliRunner().invoke(app, [*words, "--path", root, "--json"])
        if i == 0:
            (tmp_path / ".okf/log.md").write_bytes(HAND_LOG)
            new_concept(tmp_path, "decision", "Use a queue", "Use a queue.", draft=True)
            fill(tmp_path / ".okf/decisions/0002-use-a-queue.md")

        assert result.exit_code == 0, (words, result.output)
        assert "log" not in result.stdout, (words, result.stdout)


#: The commands kmctl's CLI keeps for people and scripts (ADR 0075, ADR 0079).
KEPT = ["init", "check", "briefing", "accept", "doctor", "mcp"]
#: The verbs that left the CLI; agents use kmctl's MCP tools instead.
REMOVED = [
    "new",
    "mv",
    "decision",
    "review",
    "handoffs",
    "schema",
    "summary",
    "verify",
    "plugin",
    "update",
]


def test_help_lists_exactly_the_kept_verbs() -> None:
    result = CliRunner().invoke(app, ["--help"], terminal_width=200)
    listed = re.findall(r"^│ (\w+)\s{2,}", plain(result.stdout), re.MULTILINE)

    assert result.exit_code == 0, result.output
    assert sorted(listed) == sorted(KEPT)
    assert sorted(words[0] for words in VERBS) == sorted(KEPT)


@pytest.mark.parametrize("verb", REMOVED)
def test_removed_verb_exits_2_with_no_such_command(verb: str) -> None:
    result = CliRunner().invoke(app, [verb, "--help"])

    assert result.exit_code == 2
    assert "No such command" in plain(result.output)


#: A removed verb named as a command: kmctl and the verb.
REMOVED_VERB = re.compile(r"\bkmctl (" + "|".join(REMOVED) + r")\b")
#: The shipped surfaces: what users, agents and CI read.
SURFACES = (
    "packages/kmctl/src/kmctl",
    "packages/kmctl/apm",
    "action",
    "action.yml",
    "starter",
    "docs",
    "packages/kmctl/README.md",
    ".claude/rules",
)


def _shipped() -> list[Path]:
    """Every text file on the shipped surfaces but a skill's dated evals/results.md, kmaudit's pages and the upgrade guides.

    An upgrade guide (``docs/how-to/upgrade-from-*.md``) has to name the
    verbs a release removed, to say what replaces them.
    """
    files = []
    for surface in SURFACES:
        top = ROOT / surface
        for path in [top] if top.is_file() else sorted(top.rglob("*")):
            rel = path.relative_to(ROOT).as_posix()
            if (
                not path.is_file()
                or "__pycache__" in path.parts
                or rel.endswith("evals/results.md")
                or path.name.startswith("kmaudit-")
                or re.match(r"docs/how-to/upgrade-from-.*\.md$", rel)
            ):
                continue
            files.append(path)
    return files


def test_no_removed_verb_on_a_shipped_surface() -> None:
    """No shipped file names a removed verb as a command, kmctl plugin patch included."""
    found = [
        f"{path.relative_to(ROOT)}:{n}: {line.strip()}"
        for path in _shipped()
        for n, line in enumerate(
            path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1
        )
        if REMOVED_VERB.search(line)
    ]

    assert found == []


def test_help_lists_no_verify_verb() -> None:
    """kmctl verify is gone (ADR 0067): neither --help nor any verb lists it."""
    result = CliRunner().invoke(app, ["--help"], terminal_width=200)

    assert result.exit_code == 0, result.output
    assert not any(words[0] == "verify" for words in VERBS)
    assert not re.search(r"\bverify\b", plain(result.stdout))
    assert CliRunner().invoke(app, ["verify", "manifesto"]).exit_code != 0


def test_help_names_no_summary_ack_or_summary_current() -> None:
    """kmctl summary ack and kmctl check --summary-current are gone (ADR 0069)."""
    for words in ([], ["check"]):
        result = CliRunner().invoke(app, [*words, "--help"], terminal_width=200)
        text = " ".join(plain(result.stdout).replace("│", " ").split())

        assert result.exit_code == 0, result.output
        assert "summary ack" not in text, words
        assert "--summary-current" not in text, words
    assert not any(words[0] == "summary" for words in VERBS)
    assert CliRunner().invoke(app, ["summary", "ack"]).exit_code != 0
    assert CliRunner().invoke(app, ["check", "--summary-current"]).exit_code == 2


#: Run in a fresh interpreter: kmctl's help, then whether the mcp SDK or the server was imported.
HELP_IMPORTS = """
import sys
from typer.testing import CliRunner
from kmctl import app
for words in ([], ["mcp"], ["check"]):
    assert CliRunner().invoke(app, [*words, "--help"]).exit_code == 0, words
print(sorted(m for m in sys.modules if m == "mcp" or m.startswith(("mcp.", "kmctl.mcp"))))
"""


def test_help_does_not_import_mcp() -> None:
    """kmctl --help, kmctl mcp --help and the other verbs' help load neither the mcp SDK nor the server."""
    done = subprocess.run(
        [sys.executable, "-c", HELP_IMPORTS],
        capture_output=True,
        text=True,
        check=False,
    )

    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == "[]"


def test_help_mcp_names_every_tool() -> None:
    from kmctl.mcp_server import server

    async def names() -> list[str]:
        return [t.name for t in await server.list_tools()]

    epilog = " ".join((VERBS[("mcp",)].epilog or "").split())
    for name in asyncio.run(names()):
        assert name in epilog, name
