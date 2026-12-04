"""kmctl's mv tool, and the mv library function it calls."""

import subprocess
from pathlib import Path
from typing import Any

import pytest
from fixtures.tools import tool
from helpers import HAND_LOG, fill, okf_validate
from mcp.server.mcpserver.exceptions import ToolError
from typer.testing import CliRunner, Result

from kmctl import app
from kmctl.concepts import new_concept
from kmctl.docs import new_doc
from kmctl.mv import mv
from kmctl.okf import front_matter
from kmctl.scaffold import scaffold

OLD_ID = "decisions/0003-use-a-stream"
NEW_ID = "decisions/0004-use-a-stream"
OLD = f".okf/{OLD_ID}.md"
NEW = f".okf/{NEW_ID}.md"
DOC = "docs/how-to/pick-a-queue.md"


def _invoke(*args: str) -> Result:
    return CliRunner().invoke(app, list(args))


def _repo(root: Path) -> Path:
    """A bundle with decisions 0001-0003, links to 0003 from .okf/ and docs/, and a mention outside them."""
    scaffold(root)
    for title in ("Use a queue", "Use a stream"):
        new_concept(root, "decision", title, f"{title}.", draft=False)
    for record in (root / ".okf/decisions").glob("000[23]-*.md"):
        fill(record)
    new_doc(root, "how-to", "Pick a queue")
    queue = root / ".okf/decisions/0002-use-a-queue.md"
    queue.write_text(
        queue.read_text() + "\nSee [ADR 0003](0003-use-a-stream.md#context), and "
        "[the stream](/decisions/0003-use-a-stream.md).\n"
    )
    doc = root / DOC
    doc.write_text(
        doc.read_text()
        + "\nRead [the stream record](../../.okf/decisions/0003-use-a-stream.md).\n"
    )
    summary = root / ".okf/summary.md"
    summary.write_text(
        summary.read_text().replace(
            "tags: [summary]\n",
            "tags: [summary]\nchecked:\n  at: 2026-10-19T10:00:00Z\n  against:\n"
            f"    - decisions/0002-use-a-queue\n    - {OLD_ID}\n",
        )
    )
    (root / "AGENTS.md").write_text(
        "# Agents\n\nThe stream rule is .okf/decisions/0003-use-a-stream.md.\n"
    )
    return root


def _mv(root: Path, old: str = OLD_ID, new: str = NEW_ID) -> dict[str, Any]:
    """The JSON kmctl's mv tool returns for moving ``old`` to ``new``."""
    return tool("mv", old=old, new=new, path=str(root))


def test_mv_renumbers_a_decision(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    _mv(root)

    assert not (root / OLD).exists()
    assert front_matter(root / NEW)["title"] == "ADR 0004: Use a stream"
    assert "\n# ADR 0004: Use a stream\n" in (root / NEW).read_text()
    index = (root / ".okf/decisions/index.md").read_text().splitlines()
    assert "- [ADR 0004: Use a stream](0004-use-a-stream.md): Use a stream." in index
    assert "0003-use-a-stream" not in "\n".join(index)


def test_mv_rewrites_links_in_okf_and_docs(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    _mv(root)

    queue = (root / ".okf/decisions/0002-use-a-queue.md").read_text()
    assert (
        "See [ADR 0004](0004-use-a-stream.md#context), and "
        "[the stream](/decisions/0004-use-a-stream.md)." in queue
    )
    assert (
        "Read [the stream record](../../.okf/decisions/0004-use-a-stream.md)."
        in (root / DOC).read_text()
    )


def test_mv_leaves_links_in_code_alone_and_lists_them(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    queue = root / ".okf/decisions/0002-use-a-queue.md"
    code = (
        "In code: `[ADR 0003](0003-use-a-stream.md)`.\n\n"
        "```\n[the record](0003-use-a-stream.md)\n```\n"
    )
    queue.write_text(queue.read_text() + "\n" + code)
    first = queue.read_text().splitlines().index(code.splitlines()[0]) + 1

    result = _mv(root, OLD_ID, NEW_ID)

    assert queue.read_text().endswith(code)
    mentions = result["mentions"]
    assert {
        "file": ".okf/decisions/0002-use-a-queue.md",
        "line": first,
        "text": "In code: `[ADR 0003](0003-use-a-stream.md)`.",
    } in mentions
    assert {
        "file": ".okf/decisions/0002-use-a-queue.md",
        "line": first + 3,
        "text": "[the record](0003-use-a-stream.md)",
    } in mentions


def test_mv_updates_the_summary_checked_against(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    _mv(root)

    checked = front_matter(root / ".okf/summary.md")["checked"]
    assert checked["against"] == ["decisions/0002-use-a-queue", NEW_ID]


def test_mv_no_log_write(tmp_path: Path) -> None:
    """A rename leaves a kept log as it was, even one that links the moved record."""
    root = _repo(tmp_path)
    log = root / ".okf/log.md"
    kept = HAND_LOG + f"\n- See [the stream]({OLD_ID}.md) and `{OLD_ID}`.".encode()
    log.write_bytes(kept)

    moved = mv(root, OLD_ID, NEW_ID)

    assert log.read_bytes() == kept
    assert ".okf/log.md" not in moved.updated
    assert not [m for m in moved.mentions if m.file == ".okf/log.md"]


def test_mv_passes_the_checks(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    _mv(root)

    check = okf_validate(root / ".okf")
    assert check.returncode == 0, check.stdout + check.stderr
    result = _invoke("check", "--path", str(root))
    assert result.exit_code == 0, result.output


def test_mv_reports_what_it_did_as_json(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    result = _mv(root, OLD_ID, NEW_ID)

    assert result == {
        "old": OLD_ID,
        "new": NEW_ID,
        "path": NEW,
        "updated": [
            ".okf/decisions/0002-use-a-queue.md",
            NEW,
            ".okf/decisions/index.md",
            ".okf/summary.md",
            DOC,
        ],
        "mentions": [
            {
                "file": "AGENTS.md",
                "line": 3,
                "text": "The stream rule is .okf/decisions/0003-use-a-stream.md.",
            },
        ],
    }


def test_mv_renames_a_prototype_folder(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    new_concept(root, "prototype", "Parser speed", "Speed.")
    (root / ".okf/prototypes/parser-speed/results.csv").write_text("n,ms\n")

    _mv(root, "prototypes/parser-speed", "prototypes/parser-timing")

    assert (root / ".okf/prototypes/parser-timing/results.csv").is_file()
    assert not (root / ".okf/prototypes/parser-speed").exists()
    assert (
        "- [Parser speed](parser-timing/README.md): Speed."
        in (root / ".okf/prototypes/index.md").read_text().splitlines()
    )
    assert _invoke("check", "--path", str(root)).exit_code == 0


def test_mv_keeps_the_number_when_only_the_name_changes(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    _mv(root, OLD_ID, "decisions/0003-use-an-event-stream")

    path = root / ".okf/decisions/0003-use-an-event-stream.md"
    assert front_matter(path)["title"] == "ADR 0003: Use a stream"


@pytest.mark.parametrize(
    ("old", "new", "says"),
    [
        (OLD_ID, "decisions/0002-use-a-queue", "already exists"),
        (OLD_ID, "decisions/0002-use-a-stream", "decision 0002 is taken"),
        (OLD_ID, "practices/use-a-stream", "stay in its folder"),
        ("decisions/0009-nothing", NEW_ID, "no concept"),
        (OLD_ID, OLD_ID, "same"),
        ("decisions/index", "decisions/contents", "reserved"),
        (OLD_ID, "decisions/0004-Use_A_Stream", "not kebab-case"),
        (OLD_ID, "decisions/use-a-stream", "four-digit number"),
        ("summary", "overview", "summary and manifesto keep their names"),
        (f"{OLD_ID}/../0002-use-a-queue", NEW_ID, "no concept"),
    ],
)
def test_mv_refuses_and_writes_nothing(
    tmp_path: Path, old: str, new: str, says: str
) -> None:
    root = _repo(tmp_path)
    snapshot = {p: p.read_text() for p in root.rglob("*") if p.is_file()}

    with pytest.raises(ToolError) as refused:
        _mv(root, old, new)

    assert str(refused.value).startswith("Error executing tool mv: refused: ")
    assert says in str(refused.value)
    assert {p: p.read_text() for p in root.rglob("*") if p.is_file()} == snapshot


def test_mv_cuts_a_long_mention_around_the_match(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    (root / "events.jsonl").write_text(
        '{"a": "' + "x" * 300 + f" see {OLD_ID} here " + "y" * 300 + '"}\n'
    )

    [mention] = [
        m for m in _mv(root, OLD_ID, NEW_ID)["mentions"] if m["file"] == "events.jsonl"
    ]
    assert mention["text"] == (
        "..." + "x" * 35 + f" see {OLD_ID} here " + "y" * 87 + "..."
    )


def test_mv_stages_a_tracked_rename_and_skips_loop_history(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    (root / ".loop").mkdir()
    (root / ".loop/events.jsonl").write_text(f'{{"concept": "{OLD_ID}"}}\n')
    git = ["git", "-C", str(root)]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run(
        [*git, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "c"],
        check=True,
    )

    result = _mv(root, OLD_ID, NEW_ID)

    staged = subprocess.run(
        [*git, "diff", "--cached", "--name-status", "-M"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    renames = [
        line.split("\t")[1:] for line in staged.splitlines() if line.startswith("R")
    ]
    assert [OLD, NEW] in renames
    files = {m["file"] for m in result["mentions"]}
    assert "AGENTS.md" in files
    assert not any(f.startswith(".loop/") for f in files)


def test_mv_rewrites_related_paths_in_front_matter(tmp_path: Path) -> None:
    """A decision's related entry, block or flow style, follows the concept mv moves; other entries stay."""
    root = _repo(tmp_path)
    new_concept(root, "prototype", "Parser speed", "Speed.")
    queue = root / ".okf/decisions/0002-use-a-queue.md"
    queue.write_text(
        queue.read_text().replace(
            "related: []\n",
            "related:\n  - /decisions/0003-use-a-stream.md\n"
            '  - "/prototypes/parser-speed/README.md"\n'
            "  - /decisions/0001-keep-project-knowledge-in-an-okf-bundle.md\n",
        )
    )
    stream = root / OLD
    stream.write_text(
        stream.read_text().replace(
            "related: []\n", "related: [/prototypes/parser-speed]\n"
        )
    )

    _mv(root)
    _mv(root, "prototypes/parser-speed", "prototypes/parser-timing")

    related = front_matter(queue)["related"]
    assert related == [
        f"/{NEW_ID}.md",
        "/prototypes/parser-timing/README.md",
        "/decisions/0001-keep-project-knowledge-in-an-okf-bundle.md",
    ]
    assert front_matter(root / NEW)["related"] == ["/prototypes/parser-timing"]
    assert _invoke("check", "--path", str(root)).exit_code == 0
