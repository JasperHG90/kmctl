import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from fixtures.tools import tool
from helpers import fill, plain
from mcp.server.mcpserver.exceptions import ToolError
from typer.testing import CliRunner, Result

from kmctl import app
from kmctl.accept import without_comments
from kmctl.concepts import new_concept
from kmctl.docs import new_doc
from kmctl.docs_index import folder_index
from kmctl.mv import mv as move_concept
from kmctl.scaffold import scaffold
from kmctl.supersede import supersede

CONCEPT = (
    '---\ntype: note\ntitle: "{title}"\ndescription: "A note."\n---\n\n# {title}\n'
)


def _write(root: Path, rel: str, text: str) -> None:
    """Write ``text`` to ``root / rel``, making its folders."""
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _good_repo(root: Path) -> None:
    """A repository whose docs/ and .okf/ indexes all agree with their folders."""
    _write(
        root,
        "docs/README.md",
        "# Docs\n\n- [How-to guides](how-to/README.md): one task each.\n",
    )
    _write(root, "docs/how-to/install.md", "# Install\n")
    _write(root, "docs/how-to/README.md", folder_index(root / "docs/how-to"))
    _write(
        root,
        ".okf/index.md",
        '---\nokf_version: "0.2"\n---\n\n# Bundle\n\n'
        "- [Manifesto](manifesto.md): the design.\n"
        "- [Decisions](decisions/index.md): why.\n",
    )
    _write(root, ".okf/log.md", "# Log\n")
    _write(root, ".okf/manifesto.md", CONCEPT.format(title="Manifesto"))
    _write(
        root,
        ".okf/decisions/index.md",
        "# Decisions\n\n- [ADR 0001](0001-first.md): the first.\n",
    )
    _write(root, ".okf/decisions/0001-first.md", CONCEPT.format(title="ADR 0001"))


def _check(root: Path, *args: str) -> Result:
    """Run ``kmctl check`` on ``root``."""
    return CliRunner().invoke(app, ["check", "--path", str(root), *args])


def _findings(root: Path) -> list[dict]:
    """The error findings ``kmctl check --json`` reports for ``root``."""
    return [
        f for f in json.loads(_check(root, "--json").stdout) if f["level"] == "error"
    ]


def test_index_check_passes(tmp_path: Path) -> None:
    _good_repo(tmp_path)

    result = _check(tmp_path)

    assert result.exit_code == 0, result.output
    assert _findings(tmp_path) == []


def test_index_check_missing_entry(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    _write(tmp_path, "docs/upgrade.md", "# Upgrade\n")
    _write(tmp_path, ".okf/decisions/0002-second.md", CONCEPT.format(title="ADR 0002"))

    result = _check(tmp_path)
    files = {f["file"] for f in _findings(tmp_path) if f["check"] == "index"}

    assert result.exit_code != 0
    assert files == {"docs/upgrade.md", ".okf/decisions/0002-second.md"}


def test_index_check_entry_without_file(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    readme = tmp_path / "docs/README.md"
    readme.write_text(readme.read_text() + "- [Gone](gone.md): removed.\n")

    result = _check(tmp_path)
    [finding] = _findings(tmp_path)

    assert result.exit_code != 0
    assert finding["file"] == "docs/README.md"
    assert finding["line"] == 4
    assert finding["check"] == "index"


def test_index_check_unlinked_section(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    _write(
        tmp_path,
        ".okf/practices/index.md",
        "# Practices\n\n- [One](one.md): a lesson.\n",
    )
    _write(tmp_path, ".okf/practices/one.md", CONCEPT.format(title="One"))

    result = _check(tmp_path)
    files = [f["file"] for f in _findings(tmp_path)]

    assert result.exit_code != 0
    assert files == [".okf/practices"]


def test_index_check_skips_missing_docs(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    for path in sorted((tmp_path / "docs").rglob("*"), reverse=True):
        path.rmdir() if path.is_dir() else path.unlink()
    (tmp_path / "docs").rmdir()

    result = _check(tmp_path)

    assert result.exit_code == 0, result.output
    assert "skipped docs/" in result.stdout


def test_check_json_findings(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    _write(tmp_path, "docs/how-to/upgrade.md", "# Upgrade\n")

    data = json.loads(_check(tmp_path, "--json").stdout)

    assert isinstance(data, list)
    assert data
    for finding in data:
        assert {"check", "file", "line", "message"} <= finding.keys()


def test_check_prototype_readme_is_the_concept(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    _write(
        tmp_path,
        ".okf/index.md",
        (tmp_path / ".okf/index.md").read_text()
        + "- [Prototypes](prototypes/index.md): spikes.\n",
    )
    _write(
        tmp_path,
        ".okf/prototypes/index.md",
        "# Prototypes\n\n- [Speed](speed/README.md): a spike.\n",
    )
    _write(tmp_path, ".okf/prototypes/speed/README.md", CONCEPT.format(title="Speed"))
    _write(tmp_path, ".okf/prototypes/speed/notes.md", "raw notes\n")

    assert _findings(tmp_path) == []


def test_check_ignores_entries_in_code_fences(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    readme = (tmp_path / "docs/README.md").read_text()
    fence = "\n```markdown\n- [Example](example.md): shown.\n```\n"
    _write(tmp_path, "docs/README.md", readme + fence)

    assert _findings(tmp_path) == []


def test_index_check_ignores_entries_that_leave_the_folder(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    decisions = (tmp_path / ".okf/decisions/index.md").read_text()
    outside = "- [Outside](../outside.md): elsewhere.\n"
    _write(tmp_path, ".okf/decisions/index.md", decisions + outside)

    assert [f for f in _findings(tmp_path) if f["check"] == "index"] == []


def test_check_skips_hidden_pages(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    _write(tmp_path, "docs/.drafts/wip.md", "# Draft\n")
    _write(tmp_path, ".okf/decisions/.scratch/note.md", "# Note\n")

    assert _findings(tmp_path) == []


def test_check_reports_non_utf8_index(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    (tmp_path / "docs/README.md").write_bytes(b"# Docs \xe9\n")

    result = _check(tmp_path)

    assert result.exit_code == 1
    assert result.exception is None or isinstance(result.exception, SystemExit)
    assert "not UTF-8" in result.stdout


def test_check_ignores_entries_in_nested_fences(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    readme = (tmp_path / "docs/README.md").read_text()
    nested = "\n````markdown\n```\n- [Example](example.md): shown.\n```\n````\n"
    _write(tmp_path, "docs/README.md", readme + nested)

    assert _findings(tmp_path) == []


def test_check_non_utf8_root_index_is_one_finding(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    (tmp_path / ".okf/index.md").write_bytes(b'---\nokf_version: "0.2"\n---\n\xe9\n')

    findings = _findings(tmp_path)

    assert [f["file"] for f in findings] == [".okf/index.md"]


def _with_prototypes(root: Path) -> None:
    """Add a linked prototypes section to the good repository."""
    index = (root / ".okf/index.md").read_text()
    _write(
        root, ".okf/index.md", index + "- [Prototypes](prototypes/index.md): spikes.\n"
    )
    _write(
        root,
        ".okf/prototypes/index.md",
        "# Prototypes\n\n- [Speed](speed/README.md): a spike.\n",
    )
    _write(root, ".okf/prototypes/speed/README.md", CONCEPT.format(title="Speed"))


def _prototype_findings(root: Path) -> list[dict]:
    return [f for f in _findings(root) if f["check"] == "prototype"]


def test_prototype_check_passes(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    _with_prototypes(tmp_path)

    result = _check(tmp_path)

    assert result.exit_code == 0, result.output
    assert _prototype_findings(tmp_path) == []


def test_prototype_check_ignores_nested_folders(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    _with_prototypes(tmp_path)
    _write(tmp_path, ".okf/prototypes/speed/results/run.json", "{}\n")
    _write(tmp_path, ".okf/prototypes/speed/src/count.py", "print(1)\n")

    assert _prototype_findings(tmp_path) == []


def test_prototype_check_fails_without_readme(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    _with_prototypes(tmp_path)
    _write(tmp_path, ".okf/prototypes/bare/count.py", "print(1)\n")

    result = _check(tmp_path)

    assert result.exit_code == 1
    assert [f["file"] for f in _prototype_findings(tmp_path)] == [
        ".okf/prototypes/bare"
    ]


def _link_findings(root: Path) -> list[tuple[str, int]]:
    return [(f["file"], f["line"]) for f in _findings(root) if f["check"] == "link"]


def test_link_check_docs_relative(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    page = "# Install\n\nSee [self](install.md) and [readme](../README.md).\n"
    _write(tmp_path, "docs/how-to/install.md", page + "Also [gone](missing.md).\n")

    assert _link_findings(tmp_path) == [("docs/how-to/install.md", 4)]


def test_link_check_docs_root_relative(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    _write(tmp_path, "src/app.py", "x = 1\n")
    page = "# Install\n\nCode: [app](/src/app.py).\nGone: [old](/src/old.py).\n"
    _write(tmp_path, "docs/how-to/install.md", page)

    assert _link_findings(tmp_path) == [("docs/how-to/install.md", 4)]


def test_link_check_okf_links_leaving_bundle(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    _write(tmp_path, "src/app.py", "x = 1\n")
    body = "\n[app](../../src/app.py)\n[gone](../../src/gone.py)\n"
    path = tmp_path / ".okf/decisions/0001-first.md"
    path.write_text(path.read_text() + body)

    findings = _link_findings(tmp_path)
    lines = path.read_text().splitlines()
    gone_line = lines.index("[gone](../../src/gone.py)") + 1

    assert findings == [(".okf/decisions/0001-first.md", gone_line)]


def test_link_check_okf_links_inside_bundle(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    path = tmp_path / ".okf/manifesto.md"
    path.write_text(
        path.read_text()
        + "\n[first](decisions/0001-first.md) and [root](/decisions/0001-first.md)\n"
        + "[gone](decisions/0099-nope.md) and [root gone](/nope.md)\n"
    )
    gone_line = len(path.read_text().splitlines())

    assert [
        (f["file"], f["line"], f["message"])
        for f in _findings(tmp_path)
        if f["check"] == "link"
    ] == [
        (
            ".okf/manifesto.md",
            gone_line,
            "link to decisions/0099-nope.md does not exist",
        ),
        (".okf/manifesto.md", gone_line, "link to /nope.md does not exist"),
    ]


def test_link_check_leaves_okf_index_entries_to_the_index_check(
    tmp_path: Path,
) -> None:
    _good_repo(tmp_path)
    _write(
        tmp_path,
        ".okf/decisions/index.md",
        "# Decisions\n\n- [ADR 0001](0001-first.md): the first.\n"
        "- [ADR 0099](0099-gone.md): see [gone](0098-gone.md).\n",
    )

    assert [(f["check"], f["file"], f["line"]) for f in _findings(tmp_path)] == [
        ("index", ".okf/decisions/index.md", 4),
        ("link", ".okf/decisions/index.md", 4),
    ]


def test_link_check_skips_urls_and_anchors(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    page = "# Install\n\n[web](https://example.com/x) [mail](mailto:a@b.c) [top](#install)\n"
    _write(
        tmp_path, "docs/how-to/install.md", page + "```\n[fenced](nowhere.md)\n```\n"
    )

    assert _link_findings(tmp_path) == []


def test_link_check_covers_other_links_on_index_lines(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    readme = "# Docs\n\n- [Install](how-to/install.md): see [gone](../GONE.md) and [old](/src/old.py).\n"
    _write(tmp_path, "docs/README.md", readme)

    assert _link_findings(tmp_path) == [("docs/README.md", 3), ("docs/README.md", 3)]


def test_link_forms_resolve(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    _write(tmp_path, "docs/how-to/my page.md", "# My page\n")
    readme = (
        "# Docs\n\n"
        "- [Install](how-to/install.md?plain=1): install it.\n"
        "- [Mine](<how-to/my page.md>): spaced.\n"
    )
    _write(tmp_path, "docs/README.md", readme)
    page = (
        "# Install\n\n"
        "[a](my%20page.md) [b](my%20page.md?plain=1) [c](<my page.md>) "
        "[d](my%20page.md 'a title') [e](my%20page.md \"a title\")\n"
    )
    _write(tmp_path, "docs/how-to/install.md", page)
    _write(tmp_path, "docs/how-to/README.md", folder_index(tmp_path / "docs/how-to"))

    assert _findings(tmp_path) == []


def test_reference_style_links(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    page = "# Install\n\nSee [the guide][g] and [gone][x].[^1]\n\n[g]: install.md\n[x]: missing.md\n[^1]: A footnote here.\n"
    _write(tmp_path, "docs/how-to/install.md", page)
    readme = (
        tmp_path / "docs/README.md"
    ).read_text() + "- [Ref entry][g]\n\n[g]: how-to/install.md\n"
    _write(tmp_path, "docs/README.md", readme)
    _write(tmp_path, "docs/other.md", "# Other\n")
    readme2 = (
        tmp_path / "docs/README.md"
    ).read_text() + "- [Other][o]\n\n[o]: other.md\n"
    _write(tmp_path, "docs/README.md", readme2)

    findings = _findings(tmp_path)

    assert [
        (f["check"], f["file"], f["line"]) for f in findings if f["check"] == "link"
    ] == [("link", "docs/how-to/install.md", 6)]
    assert ("index", "docs/other.md") in {(f["check"], f["file"]) for f in findings}


def test_angle_bracket_with_inner_brackets_is_not_a_link(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    page = "# Install\n\n[x](<a>b.md>)\n\n[r]: <a>b.md>\n"
    _write(tmp_path, "docs/how-to/install.md", page)

    assert [f for f in _findings(tmp_path) if f["check"] == "link"] == []


def _decision(title: str, heading: str) -> str:
    """A decision record's text with ``title`` in its front matter and ``heading`` as its ``#`` line."""
    return (
        f'---\ntype: decision\ntitle: "{title}"\ndescription: "A choice."\n'
        f"---\n\n# {heading}\n"
    )


def _decision_findings(root: Path) -> list[tuple[str, str, int | None, str]]:
    """The (check, file, line, message) of each error ``kmctl check`` reports for root's decisions."""
    return [
        (f["check"], f["file"], f["line"], f["message"])
        for f in _findings(root)
        if f["file"].startswith(".okf/decisions/")
    ]


def test_decision_check_title_and_heading_number_must_be_the_files(
    tmp_path: Path,
) -> None:
    _good_repo(tmp_path)
    _write(
        tmp_path,
        ".okf/decisions/index.md",
        "# Decisions\n\n- [ADR 0001: First](0001-first.md): the first.\n",
    )
    _write(
        tmp_path,
        ".okf/decisions/0001-first.md",
        _decision("ADR 0002: First", "ADR 0003: First"),
    )

    result = _check(tmp_path)

    assert result.exit_code == 1
    assert _decision_findings(tmp_path) == [
        (
            "decision",
            ".okf/decisions/0001-first.md",
            None,
            "title says ADR 0002, but the file is number 0001; make it ADR 0001",
        ),
        (
            "decision",
            ".okf/decisions/0001-first.md",
            7,
            "# heading says ADR 0003, but the file is number 0001; make it ADR 0001",
        ),
    ]


def test_decision_check_two_records_with_one_number_fail(tmp_path: Path) -> None:
    """Two branches that both added a decision took the same number, and git merged them."""
    _good_repo(tmp_path)
    _write(
        tmp_path,
        ".okf/decisions/index.md",
        "# Decisions\n\n"
        "- [ADR 0001: First](0001-first.md): the first.\n"
        "- [ADR 0001: Other](0001-other.md): the other.\n"
        "- [ADR 0002: Second](0002-second.md): the second.\n",
    )
    for slug, title in (("0001-first", "First"), ("0001-other", "Other")):
        _write(
            tmp_path,
            f".okf/decisions/{slug}.md",
            _decision(f"ADR 0001: {title}", f"ADR 0001: {title}"),
        )
    _write(
        tmp_path,
        ".okf/decisions/0002-second.md",
        _decision("ADR 0002: Second", "ADR 0002: Second"),
    )

    result = _check(tmp_path)

    assert result.exit_code == 1
    assert _decision_findings(tmp_path) == [
        (
            "decision",
            ".okf/decisions/0001-first.md",
            None,
            (
                "number 0001 is also the number of 0001-other.md; if this branch "
                "added this record, move it to the next free number with kmctl's mv "
                "tool (old decisions/0001-first, new decisions/0003-first); kmctl "
                "check --base "
                "origin/main says which record the branch added"
            ),
        ),
        (
            "decision",
            ".okf/decisions/0001-other.md",
            None,
            (
                "number 0001 is also the number of 0001-first.md; if this branch "
                "added this record, move it to the next free number with kmctl's mv "
                "tool (old decisions/0001-other, new decisions/0003-other); kmctl "
                "check --base "
                "origin/main says which record the branch added"
            ),
        ),
    ]


def test_decision_check_one_record_per_number_passes(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    _write(
        tmp_path,
        ".okf/decisions/index.md",
        "# Decisions\n\n"
        "- [ADR 0001: First](0001-first.md): the first.\n"
        "- [ADR 0002: Second](0002-second.md): the second.\n",
    )
    for number, title in (("0001", "First"), ("0002", "Second")):
        _write(
            tmp_path,
            f".okf/decisions/{number}-{title.lower()}.md",
            _decision(f"ADR {number}: {title}", f"ADR {number}: {title}"),
        )

    assert _check(tmp_path).exit_code == 0
    assert _decision_findings(tmp_path) == []


def test_decision_check_entry_is_told_the_corrected_title(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    _write(
        tmp_path,
        ".okf/decisions/index.md",
        "# Decisions\n\n- [ADR 0099: Something](0001-first.md): the first.\n",
    )
    _write(
        tmp_path,
        ".okf/decisions/0001-first.md",
        _decision("ADR 0002: First", "ADR 0001: First"),
    )

    assert _decision_findings(tmp_path) == [
        (
            "decision",
            ".okf/decisions/0001-first.md",
            None,
            "title says ADR 0002, but the file is number 0001; make it ADR 0001",
        ),
        (
            "index",
            ".okf/decisions/index.md",
            3,
            (
                "entry for 0001-first.md reads 'ADR 0099: Something'; make it the "
                "record's title, 'ADR 0001: First', or 'ADR 0001'"
            ),
        ),
    ]


@pytest.mark.parametrize("text", ["ADR 0001", "ADR 0001: First"])
def test_decision_check_entry_may_be_title_or_number(tmp_path: Path, text: str) -> None:
    _good_repo(tmp_path)
    _write(
        tmp_path,
        ".okf/decisions/index.md",
        f"# Decisions\n\n- [{text}](0001-first.md): the first.\n",
    )
    _write(
        tmp_path,
        ".okf/decisions/0001-first.md",
        _decision("ADR 0001: First", "ADR 0001: First"),
    )

    assert _decision_findings(tmp_path) == []


@pytest.mark.parametrize("text", ["ADR 0002", "ADR 0001: Old title", "First"])
def test_decision_check_entry_must_name_its_record(tmp_path: Path, text: str) -> None:
    _good_repo(tmp_path)
    _write(
        tmp_path,
        ".okf/decisions/index.md",
        f"# Decisions\n\n- [{text}](0001-first.md): the first.\n",
    )
    _write(
        tmp_path,
        ".okf/decisions/0001-first.md",
        _decision("ADR 0001: First", "ADR 0001: First"),
    )

    assert _decision_findings(tmp_path) == [
        (
            "index",
            ".okf/decisions/index.md",
            3,
            (
                f"entry for 0001-first.md reads '{text}'; make it the "
                "record's title, 'ADR 0001: First', or 'ADR 0001'"
            ),
        )
    ]


def test_decision_check_reads_numbers_past_9999(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    _write(
        tmp_path,
        ".okf/decisions/index.md",
        "# Decisions\n\n- [ADR 0001](0001-first.md): the first.\n"
        "- [ADR 10000](10000-big.md): a big one.\n",
    )
    _write(tmp_path, ".okf/decisions/10000-big.md", _decision("ADR 0004: Big", "Big"))

    assert _decision_findings(tmp_path) == [
        (
            "decision",
            ".okf/decisions/10000-big.md",
            None,
            "title says ADR 0004, but the file is number 10000; make it ADR 10000",
        )
    ]


def test_decision_check_skips_headings_in_code(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    _write(
        tmp_path,
        ".okf/decisions/index.md",
        "# Decisions\n\n- [ADR 0001](0001-first.md): the first.\n",
    )
    _write(
        tmp_path,
        ".okf/decisions/0001-first.md",
        _decision("ADR 0001: First", "ADR 0001: First")
        + "\n```\n# ADR 0009: Example\n```\n",
    )

    assert _decision_findings(tmp_path) == []


def test_link_check_skips_the_append_only_log(tmp_path: Path) -> None:
    _good_repo(tmp_path)
    _write(
        tmp_path, ".okf/log.md", "# Log\n\n- Added [Gone](decisions/0099-gone.md).\n"
    )
    _write(tmp_path, ".okf/decisions/log.md", "# Log\n\n- See [Gone](0099-gone.md).\n")

    assert [f for f in _findings(tmp_path) if f["check"] == "link"] == []


def _okf_index_repo(root: Path) -> str:
    """A bundle from kmctl init and the new tool's writer; returns the decisions index it wrote."""
    scaffold(root)
    for kind, title in (("decision", "Use a queue"), ("practice", "Measure first")):
        new_concept(root, kind, title, f"{title}.")
    fill(root / ".okf/decisions/0002-use-a-queue.md")
    return (root / ".okf/decisions/index.md").read_text()


def test_okf_index_fix_writes_one_entry_per_concept_as_the_new_tool_does(
    tmp_path: Path,
) -> None:
    """--fix rebuilds a wrong section index into what the new tool wrote, and fills an empty one."""
    written = _okf_index_repo(tmp_path)
    practices = (tmp_path / ".okf/practices/index.md").read_text()
    index = tmp_path / ".okf/decisions/index.md"
    index.write_text("# Decisions\n- [Old wording](0002-use-a-queue.md): stale.\n")
    (tmp_path / ".okf/practices/index.md").write_text("# Practices\n")

    result = _check(tmp_path, "--fix")

    assert result.exit_code == 0, result.output
    assert index.read_text() == written
    assert (tmp_path / ".okf/practices/index.md").read_text() == practices
    assert "fixed .okf/decisions/index.md" in result.stdout
    assert "fixed .okf/practices/index.md" in result.stdout


def test_okf_index_fix_resolves_conflict_markers_in_one_run(tmp_path: Path) -> None:
    """One --fix turns an index holding git conflict lines back into the generated one."""
    written = _okf_index_repo(tmp_path)
    index = tmp_path / ".okf/decisions/index.md"
    head, entries = written.split("\n", 1)
    index.write_text(
        f"{head}\n<<<<<<< HEAD\n{entries}=======\n"
        "- [ADR 0002: Use a stream](0002-use-a-stream.md): Use a stream.\n"
        ">>>>>>> main\n"
    )

    result = _check(tmp_path, "--fix")

    assert result.exit_code == 0, result.output
    assert index.read_text() == written


def test_okf_index_second_fix_run_changes_nothing(tmp_path: Path) -> None:
    """A second --fix writes nothing and prints no fixed line."""
    _okf_index_repo(tmp_path)
    index = tmp_path / ".okf/decisions/index.md"
    index.write_text(index.read_text() + "<<<<<<< HEAD\n=======\n>>>>>>> main\n")
    assert _check(tmp_path, "--fix").exit_code == 0
    before = {p: p.read_text() for p in (tmp_path / ".okf").rglob("*.md")}

    result = _check(tmp_path, "--fix")

    assert result.exit_code == 0, result.output
    assert "fixed" not in result.stdout
    assert {p: p.read_text() for p in (tmp_path / ".okf").rglob("*.md")} == before


def test_okf_index_check_without_fix_fails_on_a_stale_index(tmp_path: Path) -> None:
    """Without --fix, an index missing a concept or linking a gone file fails and is left alone."""
    _okf_index_repo(tmp_path)
    index = tmp_path / ".okf/decisions/index.md"
    stale = "# Decisions\n- [ADR 0001](0001-gone.md): removed.\n"
    index.write_text(stale)

    result = _check(tmp_path)

    assert result.exit_code == 1
    assert {(f["file"], f["message"]) for f in _findings(tmp_path)} >= {
        (".okf/decisions/index.md", "entry links 0001-gone.md, which does not exist"),
        (".okf/decisions/0002-use-a-queue.md", "not listed in .okf/decisions/index.md"),
    }
    assert index.read_text() == stale


def _deprecated(title: str, body: str, status: str = "deprecated") -> str:
    """A decision record with ``status`` and ``body`` below its heading."""
    return (
        f'---\ntype: decision\ntitle: "{title}"\ndescription: "A choice."\n'
        f"status: {status}\n---\n\n# {title}\n\n{body}\n"
    )


def _superseded_repo(root: Path) -> Path:
    """_good_repo with decision 0002 superseded by 0003, 0004 deprecated without the line, and 0005 stable with it."""
    _good_repo(root)
    _write(
        root,
        ".okf/decisions/0002-old.md",
        _deprecated(
            "ADR 0002: Old",
            "Chose it.\n\n## Correction, 2026-11-30\n\n"
            "Superseded by [ADR 0003](0003-new.md).",
        ),
    )
    _write(
        root,
        ".okf/decisions/0003-new.md",
        _deprecated("ADR 0003: New", "Supersedes [ADR 0002](0002-old.md).", "stable"),
    )
    _write(
        root,
        ".okf/decisions/0004-dropped.md",
        _deprecated("ADR 0004: Dropped", "Nobody uses it."),
    )
    _write(
        root,
        ".okf/decisions/0005-quoted.md",
        _deprecated(
            "ADR 0005: Quoted",
            "Superseded by [ADR 0003](0003-new.md).",
            "stable",
        ),
    )
    return root / ".okf/decisions/index.md"


def _entry(index: Path, rel: str) -> str:
    """The one line of ``index`` that links ``rel``."""
    [line] = [line for line in index.read_text().splitlines() if f"]({rel})" in line]
    return line


def test_superseded_marker_said_once_for_a_deprecated_record_with_the_line(
    tmp_path: Path,
) -> None:
    """A deprecated record's entry names its replacement once: the description prefix, with no trailing marker."""
    index = _superseded_repo(tmp_path)

    assert _check(tmp_path, "--fix").exit_code == 0

    assert _entry(index, "0002-old.md") == (
        "- [ADR 0002: Old](0002-old.md): Superseded by ADR 0003. A choice."
    )


def test_superseded_marker_absent_without_the_line_or_deprecation(
    tmp_path: Path,
) -> None:
    """No marker for a stable record, or a deprecated one without the Superseded-by line."""
    index = _superseded_repo(tmp_path)

    assert _check(tmp_path, "--fix").exit_code == 0

    for rel in ("0003-new.md", "0004-dropped.md", "0005-quoted.md"):
        assert "superseded" not in _entry(index, rel), rel


def _git(root: Path, *args: str) -> None:
    """Run git in ``root`` as a fixed author."""
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
        cwd=root,
        check=True,
        capture_output=True,
    )


def _record(root: Path, name: str) -> None:
    """Write decision record ``name`` (such as ``0002-main``) with its title's number."""
    number, word = name.split("-", 1)
    title = f"ADR {number}: {word.capitalize()}"
    _write(root, f".okf/decisions/{name}.md", _decision(title, title))


def _clash_repo(root: Path) -> None:
    """main holds 0001, 0002-main and 0003-main-too; branch topic split at 0001 and adds 0002-branch."""
    _good_repo(root)
    _write(root, ".gitattributes", ".okf/*/index.md merge=union\n")
    _git(root, "init", "-q", "-b", "main")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "first")
    _git(root, "branch", "topic")
    _record(root, "0002-main")
    _record(root, "0003-main-too")
    assert _check(root, "--fix").exit_code == 0
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "main")
    _git(root, "checkout", "-q", "topic")
    _record(root, "0002-branch")
    assert _check(root, "--fix").exit_code == 0
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "branch")


def test_number_clash_with_base_is_reported_before_the_merge(tmp_path: Path) -> None:
    """--base reports a branch record whose number the base took, naming the exact mv tool call and no kmctl mv."""
    _clash_repo(tmp_path)
    assert _check(tmp_path).exit_code == 0  # alone, the branch has no clash

    result = _check(tmp_path, "--base", "main")
    findings = [
        (f["check"], f["file"], f["message"])
        for f in json.loads(_check(tmp_path, "--base", "main", "--json").stdout)
        if f["level"] == "error"
    ]

    assert result.exit_code == 1
    assert findings == [
        (
            "decision",
            ".okf/decisions/0002-branch.md",
            (
                "number 0002 is taken on main by 0002-main.md; move this branch's record "
                "to the next number free on both sides with kmctl's mv tool "
                "(old decisions/0002-branch, new decisions/0004-branch)"
            ),
        )
    ]
    assert "kmctl mv" not in json.dumps(findings)


def test_number_clash_command_from_base_fixes_the_clash(tmp_path: Path) -> None:
    """Calling the mv tool the clash finding names makes check --base pass."""
    _clash_repo(tmp_path)

    moved = tool(
        "mv",
        old="decisions/0002-branch",
        new="decisions/0004-branch",
        path=str(tmp_path),
    )

    assert moved["new"] == "decisions/0004-branch"
    assert _check(tmp_path, "--base", "main").exit_code == 0


def test_number_clash_after_merge_names_mv_for_the_record_base_lacks(
    tmp_path: Path,
) -> None:
    """After the merge, both same-number findings name the mv for the record the base lacks."""
    _clash_repo(tmp_path)
    _git(tmp_path, "merge", "-q", "main", "-m", "merge main")
    assert _check(tmp_path, "--fix").exit_code == 1

    findings = [
        (f["file"], f["message"])
        for f in json.loads(_check(tmp_path, "--base", "main", "--json").stdout)
        if f["level"] == "error"
    ]

    command = "kmctl's mv tool (old decisions/0002-branch, new decisions/0004-branch)"
    assert findings == [
        (
            ".okf/decisions/0002-branch.md",
            (
                "number 0002 is also the number of 0002-main.md; main lacks this record, "
                f"so move it to the next number free on both sides with {command}"
            ),
        ),
        (
            ".okf/decisions/0002-main.md",
            (
                "number 0002 is also the number of 0002-branch.md; main lacks "
                "0002-branch.md, so move that one to the next number free on both sides "
                f"with {command}"
            ),
        ),
    ]


def test_check_base_refuses_a_ref_git_cannot_find(tmp_path: Path) -> None:
    """--base naming no commit exits 2 with the git fetch that fixes it on stderr."""
    _clash_repo(tmp_path)

    result = _check(tmp_path, "--base", "origin/nope")

    assert result.exit_code == 2
    assert result.stdout == ""
    assert "origin/nope" in result.stderr
    assert "git fetch" in result.stderr


def _rename_repo(root: Path) -> None:
    """main holds 0001 and 0002-use-a-queue, then 0003-later; branch topic split before 0003."""
    _good_repo(root)
    _record(root, "0002-use-a-queue")
    assert _check(root, "--fix").exit_code == 0
    _git(root, "init", "-q", "-b", "main")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "first")
    _git(root, "branch", "topic")
    _record(root, "0003-later")
    assert _check(root, "--fix").exit_code == 0
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "main")


def _rename(root: Path, old: str, new: str) -> None:
    """Rename decision ``old`` to ``new`` with the mv tool's writer and commit it."""
    move_concept(root, f"decisions/{old}", f"decisions/{new}")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", f"rename {old}")


def test_number_clash_not_reported_for_a_slug_rename_with_base(
    tmp_path: Path,
) -> None:
    """A branch that renames a decision but keeps its number does not clash with the base."""
    _rename_repo(tmp_path)
    _git(tmp_path, "checkout", "-q", "topic")
    _rename(tmp_path, "0002-use-a-queue", "0002-use-a-job-queue")

    result = _check(tmp_path, "--base", "main")

    assert result.exit_code == 0, result.output
    assert _decision_findings(tmp_path) == []


def test_number_clash_not_reported_when_base_renamed_a_slug_the_branch_keeps(
    tmp_path: Path,
) -> None:
    """The base renamed a decision the branch still holds under its old name: no clash."""
    _rename_repo(tmp_path)
    _rename(tmp_path, "0002-use-a-queue", "0002-use-a-job-queue")
    _git(tmp_path, "checkout", "-q", "topic")

    result = _check(tmp_path, "--base", "main")

    assert result.exit_code == 0, result.output
    assert _decision_findings(tmp_path) == []


def test_number_clash_with_base_when_both_records_are_new_on_the_branch(
    tmp_path: Path,
) -> None:
    """Two records the base lacks share a number: either one may move, and --base is not suggested again."""
    _rename_repo(tmp_path)
    _git(tmp_path, "checkout", "-q", "topic")
    _record(tmp_path, "0004-one")
    _record(tmp_path, "0004-two")
    assert _check(tmp_path, "--fix").exit_code == 1

    findings = [
        (f["file"], f["message"])
        for f in json.loads(_check(tmp_path, "--base", "main", "--json").stdout)
        if f["level"] == "error"
    ]

    assert findings == [
        (
            ".okf/decisions/0004-one.md",
            (
                "number 0004 is also the number of 0004-two.md; both records are new "
                "on this branch, so either one may move to the next number free on "
                "both sides, this one with kmctl's mv tool (old decisions/0004-one, "
                "new decisions/0005-one)"
            ),
        ),
        (
            ".okf/decisions/0004-two.md",
            (
                "number 0004 is also the number of 0004-one.md; both records are new "
                "on this branch, so either one may move to the next number free on "
                "both sides, this one with kmctl's mv tool (old decisions/0004-two, "
                "new decisions/0005-two)"
            ),
        ),
    ]


def _link_branch_record(root: Path) -> None:
    """On topic, link docs/how-to/install.md to 0002-branch as ADR 0002 and commit it."""
    _write(
        root,
        "docs/how-to/install.md",
        "# Install\n\nSee [ADR 0002](../../.okf/decisions/0002-branch.md).\n",
    )
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "link")


def _assert_branch_record_moved(root: Path, merged: bool = False) -> None:
    """0002-branch is now 0004-branch, with its title, heading and the link following; once merged, 0002-main stayed."""
    decisions = root / ".okf/decisions"
    assert not (decisions / "0002-branch.md").exists()
    if merged:
        assert (decisions / "0002-main.md").read_text(encoding="utf-8").count(
            "ADR 0002: Main"
        ) == 2
    moved = (decisions / "0004-branch.md").read_text(encoding="utf-8")
    assert "ADR 0002" not in moved
    assert moved.count("ADR 0004: Branch") == 2
    assert (root / "docs/how-to/install.md").read_text(encoding="utf-8") == (
        "# Install\n\nSee [ADR 0004](../../.okf/decisions/0004-branch.md).\n"
    )


def test_fix_renumbers_before_merge(tmp_path: Path) -> None:
    """check --fix --base moves the branch's record whose number the base took, then passes."""
    _clash_repo(tmp_path)
    _link_branch_record(tmp_path)

    result = _check(tmp_path, "--fix", "--base", "main")

    assert result.exit_code == 0, result.output
    _assert_branch_record_moved(tmp_path)
    assert _check(tmp_path, "--base", "main").exit_code == 0


def test_fix_renumbers_after_merge(tmp_path: Path) -> None:
    """After merging the base, check --fix --base moves the record the base lacks and leaves the base's."""
    _clash_repo(tmp_path)
    _link_branch_record(tmp_path)
    _git(tmp_path, "merge", "-q", "main", "-m", "merge main")

    result = _check(tmp_path, "--fix", "--base", "main")

    assert result.exit_code == 0, result.output
    _assert_branch_record_moved(tmp_path, merged=True)
    assert _check(tmp_path, "--base", "main").exit_code == 0


def test_fix_renumbers_prints_each_file_it_moved_or_rewrote(tmp_path: Path) -> None:
    """--fix prints fixed PATH for the moved record and each file the move rewrote."""
    _clash_repo(tmp_path)
    _link_branch_record(tmp_path)

    result = _check(tmp_path, "--fix", "--base", "main")

    for rel in (
        ".okf/decisions/0004-branch.md",
        ".okf/decisions/index.md",
        "docs/how-to/install.md",
    ):
        assert f"fixed {rel}\n" in result.output, result.output
    assert "ADR 0002" not in result.output  # mv's leftover mentions are not printed


def test_fix_renumbers_with_the_mcp_tool(tmp_path: Path) -> None:
    """The check tool with fix and base makes the same move and lists it in fixed."""
    _clash_repo(tmp_path)
    _link_branch_record(tmp_path)

    got = tool("check", path=str(tmp_path), fix=True, base="main")

    assert [f for f in got["findings"] if f["level"] == "error"] == []
    assert ".okf/decisions/0004-branch.md" in got["fixed"]
    assert "docs/how-to/install.md" in got["fixed"]
    _assert_branch_record_moved(tmp_path)


def test_fix_renumber_mv_refuses_exits_2(tmp_path: Path) -> None:
    """A clashing record mv will not move (not kebab-case) makes --fix --base exit 2 with the reason, no traceback."""
    _clash_repo(tmp_path)
    decisions = tmp_path / ".okf/decisions"
    _git(
        tmp_path,
        "mv",
        ".okf/decisions/0002-branch.md",
        ".okf/decisions/0002-Branch_X.md",
    )
    assert _check(tmp_path, "--fix").exit_code == 0
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "rename by hand")

    result = _check(tmp_path, "--fix", "--base", "main")

    assert result.exit_code == 2
    assert result.exception is None or isinstance(result.exception, SystemExit)
    assert "kmctl check: refused:" in result.stderr
    assert (decisions / "0002-Branch_X.md").exists()


def _partial_repo(root: Path) -> None:
    """_clash_repo, plus a second branch record, 0003-Bad_X, whose number main took and whose name mv refuses."""
    _clash_repo(root)
    _record(root, "0003-bad")
    decisions = root / ".okf/decisions"
    (decisions / "0003-bad.md").rename(decisions / "0003-Bad_X.md")
    assert _check(root, "--fix").exit_code == 0
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "second record")


def test_fix_renumber_partial_cli_prints_the_moves_made(tmp_path: Path) -> None:
    """mv refuses the second move: the CLI still prints the first as fixed and exits 2."""
    _partial_repo(tmp_path)

    result = _check(tmp_path, "--fix", "--base", "main")

    assert result.exit_code == 2
    assert "fixed .okf/decisions/0004-branch.md\n" in result.stdout
    assert "kmctl check: refused:" in result.stderr
    assert (tmp_path / ".okf/decisions/0003-Bad_X.md").exists()


def test_fix_renumber_partial_mcp_refusal_names_the_moves_made(tmp_path: Path) -> None:
    """mv refuses the second move: the check tool's refusal names the first move's files."""
    _partial_repo(tmp_path)

    with pytest.raises(ToolError, match=r"refused: .*0004-branch\.md"):
        tool("check", path=str(tmp_path), fix=True, base="main")
    assert (tmp_path / ".okf/decisions/0004-branch.md").exists()


WORKFLOW_LINE = "# The token comes from Vault (ADR 0002)."


def _leftovers_repo(root: Path) -> None:
    """_clash_repo, plus a page on main that cites main's 0002 and a branch workflow comment that cites the branch's."""
    _clash_repo(root)
    _git(root, "checkout", "-q", "main")
    _write(root, "notes.md", "# Notes\n\nRead ADR 0002 before you change the queue.\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "main: notes")
    _git(root, "checkout", "-q", "topic")
    _write(root, ".github/workflows/ci.yml", f"{WORKFLOW_LINE}\nname: CI\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "topic: workflow")


def _leftover_lines(output: str) -> list[str]:
    """The ``left FILE:LINE`` lines of kmctl check's output."""
    return [line for line in output.splitlines() if line.startswith("left ")]


def test_fix_renumber_leftovers_before_merge(tmp_path: Path) -> None:
    """Before the merge, the branch's workflow comment that still says ADR 0002 is printed."""
    _leftovers_repo(tmp_path)

    result = _check(tmp_path, "--fix", "--base", "main")

    assert result.exit_code == 0, result.output
    assert _leftover_lines(result.stdout) == [
        f"left  .github/workflows/ci.yml:1  {WORKFLOW_LINE}"
    ]


def test_fix_renumber_leftovers_after_merge(tmp_path: Path) -> None:
    """After the merge, main's lines about its own 0002 (record, index entry, notes.md) are left out."""
    _leftovers_repo(tmp_path)
    _git(tmp_path, "merge", "-q", "main", "-m", "merge main")

    result = _check(tmp_path, "--fix", "--base", "main")

    assert result.exit_code == 0, result.output
    assert _leftover_lines(result.stdout) == [
        f"left  .github/workflows/ci.yml:1  {WORKFLOW_LINE}"
    ]


def test_fix_renumber_leftovers_after_a_later_move_renames_their_file(
    tmp_path: Path,
) -> None:
    """Two moves, the second record citing the first: the citation is listed at its new file, no crash."""
    _clash_repo(tmp_path)  # main: 0002-main, 0003-main-too; topic: 0002-branch
    _record(tmp_path, "0003-beta")
    beta = tmp_path / ".okf/decisions/0003-beta.md"
    beta.write_text(beta.read_text() + "\nThis builds on ADR 0002.\n")
    assert _check(tmp_path, "--fix").exit_code == 0
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "topic: beta")

    result = _check(tmp_path, "--fix", "--base", "main")

    assert result.exit_code == 0, result.output
    assert (tmp_path / ".okf/decisions/0005-beta.md").exists()
    assert any(
        line.startswith("left  .okf/decisions/0005-beta.md:")
        and "This builds on ADR 0002." in line
        for line in _leftover_lines(result.stdout)
    ), result.stdout


def test_fix_renumber_leftovers_mcp(tmp_path: Path) -> None:
    """The check tool with fix and base returns the same lines as mentions."""
    _leftovers_repo(tmp_path)
    _git(tmp_path, "merge", "-q", "main", "-m", "merge main")

    got = tool("check", path=str(tmp_path), fix=True, base="main")

    assert got["mentions"] == [
        {"file": ".github/workflows/ci.yml", "line": 1, "text": WORKFLOW_LINE}
    ]


def test_fix_leaves_unattributed_clash_both_new(tmp_path: Path) -> None:
    """Two records new on the branch share a number: --fix --base moves neither and still fails."""
    _rename_repo(tmp_path)
    _git(tmp_path, "checkout", "-q", "topic")
    _record(tmp_path, "0004-one")
    _record(tmp_path, "0004-two")

    result = _check(tmp_path, "--fix", "--base", "main")

    assert result.exit_code == 1
    assert "kmctl's mv tool (old decisions/0004-one" in result.output
    decisions = tmp_path / ".okf/decisions"
    assert (decisions / "0004-one.md").exists()
    assert (decisions / "0004-two.md").exists()


def test_fix_leaves_unattributed_clash_without_base(tmp_path: Path) -> None:
    """After the merge, --fix without --base moves neither record and still fails."""
    _clash_repo(tmp_path)
    _git(tmp_path, "merge", "-q", "main", "-m", "merge main")

    result = _check(tmp_path, "--fix")

    assert result.exit_code == 1
    assert "kmctl's mv tool (old decisions/0002-branch" in result.output
    decisions = tmp_path / ".okf/decisions"
    assert (decisions / "0002-branch.md").exists()
    assert (decisions / "0002-main.md").exists()


# The summary is best-effort: no check says it is behind (ADR 0069) -------------


def _summary_repo(root: Path) -> Path:
    """A git repository set up by kmctl init and a docs page, committed, then a decision added and committed.

    The docs page keeps check's docs-empty warning out of the --strict runs.
    """
    _git(root, "init", "-q", "-b", "main")
    scaffold(root)
    new_doc(root, "how-to", "Install the tool", "How to install it.")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "init")
    new_concept(root, "decision", "Use a queue", "One.", draft=False)
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "a concept the summary does not name")
    return root


def _summary_findings(root: Path, *args: str) -> list[dict]:
    """Every finding of check ``summary`` that ``kmctl check --json`` reports."""
    result = _check(root, "--json", *args)
    return [f for f in json.loads(result.stdout) if f["check"] == "summary"]


def test_summary_is_not_behind_after_a_committed_concept_change(tmp_path: Path) -> None:
    root = _summary_repo(tmp_path)

    assert _summary_findings(root) == []
    assert _check(root, "--strict").exit_code == 0


def test_summary_is_not_behind_after_a_working_tree_concept_change(
    tmp_path: Path,
) -> None:
    root = _summary_repo(tmp_path)
    (decision,) = (root / ".okf/decisions").glob("0002-*.md")
    decision.write_text(decision.read_text() + "\nAn edit the summary does not see.\n")

    result = _check(root, "--strict")

    assert _summary_findings(root) == []
    assert result.exit_code == 0, result.stdout
    assert "behind" not in result.stdout


def test_summary_over_500_words_still_warns(tmp_path: Path) -> None:
    root = _summary_repo(tmp_path)
    path = root / ".okf/summary.md"
    text = path.read_text()
    end = text.index("\n---", 4) + len("\n---\n")
    path.write_text(text[:end] + "\n# Summary\n\n" + " ".join(["word"] * 499) + "\n")

    findings = _summary_findings(root)

    assert [(f["level"], f["file"]) for f in findings] == [
        ("warning", ".okf/summary.md")
    ]
    assert "501 words" in findings[0]["message"]
    assert _check(root).exit_code == 0
    assert _check(root, "--strict").exit_code == 1


# A rewritten accepted decision: a warning with --base, never a failure -------

QUEUE = """---
type: decision
title: "ADR 0002: Use a queue"
description: "Jobs go through a queue."
tags: [decision]
status: {status}
---

# ADR 0002: Use a queue

## Context

Jobs pile up at night; [ADR 0001](0001-first.md) keeps the knowledge.

## Decision

We chose a queue over a cron job because jobs arrive at random.

## Consequences

- Workers poll the queue every 5 seconds.
"""
QUEUE_FILE = ".okf/decisions/0002-use-a-queue.md"


def _accepted_repo(root: Path, status: str = "stable") -> Path:
    """main holds 0001 and decision 0002 with ``status``; the checkout is branch topic, split from main."""
    _good_repo(root)
    _write(root, QUEUE_FILE, QUEUE.format(status=status))
    assert _check(root, "--fix").exit_code == 0
    _git(root, "init", "-q", "-b", "main")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "first")
    _git(root, "checkout", "-q", "-b", "topic")
    return root / QUEUE_FILE


def _rewrite_findings(root: Path) -> list[dict]:
    """The rewrite findings ``kmctl check --base main --json`` reports for ``root``."""
    return [
        f
        for f in json.loads(_check(root, "--base", "main", "--json").stdout)
        if f["check"] == "rewrite"
    ]


def test_rewritten_decision_line_warns_names_the_fix_and_passes(
    tmp_path: Path,
) -> None:
    """A changed line of a stable decision is one warning at that line, naming the fix; check still exits 0."""
    record = _accepted_repo(tmp_path)
    record.write_text(record.read_text().replace("5 seconds", "10 seconds"))

    result = _check(tmp_path, "--base", "main")
    [finding] = _rewrite_findings(tmp_path)

    assert result.exit_code == 0, result.output
    assert finding["level"] == "warning"
    assert finding["file"] == QUEUE_FILE
    assert (
        finding["line"]
        == record.read_text()
        .splitlines()
        .index("- Workers poll the queue every 10 seconds.")
        + 1
    )
    assert "a dated line under `## Corrections`" in finding["message"]
    assert "one line per stale fact" in finding["message"]
    assert "superseding record" in finding["message"]
    assert "supersede tool" in finding["message"]
    assert "warning  rewrite  .okf/decisions/0002-use-a-queue.md:" in result.stdout
    assert "all checks passed, 1 warning" in result.stdout


def test_rewritten_decision_needs_base(tmp_path: Path) -> None:
    """Without --base there is nothing to compare with, so no rewrite finding."""
    record = _accepted_repo(tmp_path)
    record.write_text(record.read_text().replace("5 seconds", "10 seconds"))

    found = json.loads(_check(tmp_path, "--json").stdout)

    assert [f for f in found if f["check"] == "rewrite"] == []


def test_rewritten_decision_silent_for_an_appended_correction(tmp_path: Path) -> None:
    """A dated Correction section appended to a stable decision is no rewrite."""
    record = _accepted_repo(tmp_path)
    record.write_text(
        record.read_text()
        + "\n## Correction, 2026-11-30\n\n- Workers poll every 10 seconds, not 5.\n"
    )

    assert _rewrite_findings(tmp_path) == []
    assert _check(tmp_path, "--base", "main").exit_code == 0


def test_rewritten_decision_silent_for_mv_link_rewrites(tmp_path: Path) -> None:
    """The mv tool rewrites a stable decision's link to the moved concept: no rewrite."""
    record = _accepted_repo(tmp_path)

    move_concept(tmp_path, "decisions/0001-first", "decisions/0001-keep")

    assert "(0001-keep.md)" in record.read_text()
    assert _rewrite_findings(tmp_path) == []


def test_rewritten_decision_silent_for_supersede(tmp_path: Path) -> None:
    """The supersede tool deprecates a stable decision and appends its Correction: no rewrite."""
    record = _accepted_repo(tmp_path)
    new_concept(tmp_path, "decision", "Use a stream", "Why.", draft=False)

    supersede(tmp_path, "2", "3", "the new record replaces it")

    assert "status: deprecated" in record.read_text()
    assert _rewrite_findings(tmp_path) == []


def test_rewritten_decision_silent_for_a_draft(tmp_path: Path) -> None:
    """A draft decision can still change before it is accepted: no rewrite."""
    record = _accepted_repo(tmp_path, status="draft")
    record.write_text(record.read_text().replace("5 seconds", "10 seconds"))

    assert _rewrite_findings(tmp_path) == []


# The draft check with --base: only the drafts the branch adds fail ----------

STREAM_FILE = ".okf/decisions/0003-use-a-stream.md"


def _draft_findings(root: Path, *args: str) -> list[str]:
    """The files of the draft findings ``kmctl check --no-drafts --json ARGS`` reports."""
    result = _check(root, "--no-drafts", "--json", *args)
    return [f["file"] for f in json.loads(result.stdout) if f["check"] == "draft"]


def _add_stream_draft(root: Path) -> None:
    """On the checked-out branch, add draft decision 0003 and commit it."""
    new_concept(
        root, "decision", "Use a stream", "Jobs go through a stream.", draft=True
    )
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "add a draft")


def test_added_drafts_fail_and_base_drafts_pass_with_base(tmp_path: Path) -> None:
    """With --base, the draft the branch adds fails and the base's draft does not."""
    _accepted_repo(tmp_path, status="draft")
    _add_stream_draft(tmp_path)

    result = _check(tmp_path, "--no-drafts", "--base", "main")

    assert result.exit_code == 1
    assert _draft_findings(tmp_path, "--base", "main") == [STREAM_FILE]


def test_added_drafts_all_fail_without_base(tmp_path: Path) -> None:
    """Without --base every draft fails, as before."""
    _accepted_repo(tmp_path, status="draft")
    _add_stream_draft(tmp_path)

    assert _draft_findings(tmp_path) == [QUEUE_FILE, STREAM_FILE]


def test_added_drafts_count_an_uncommitted_new_draft(tmp_path: Path) -> None:
    """A draft written but not yet committed is the branch's too."""
    _accepted_repo(tmp_path, status="draft")
    _add_stream_draft(tmp_path)
    _git(tmp_path, "reset", "-q", "--soft", "HEAD~1")

    assert _draft_findings(tmp_path, "--base", "main") == [STREAM_FILE]


def test_draft_base_body_edit_does_not_fail(tmp_path: Path) -> None:
    """A branch that edits the body of a draft already on the base does not fail on it."""
    record = _accepted_repo(tmp_path, status="draft")
    record.write_text(record.read_text().replace("5 seconds", "10 seconds"))
    _git(tmp_path, "commit", "-qam", "edit the base draft")

    result = _check(tmp_path, "--no-drafts", "--base", "main")

    assert result.exit_code == 0, result.output
    assert _draft_findings(tmp_path, "--base", "main") == []


def test_draft_base_refuses_when_git_cannot_compare(tmp_path: Path) -> None:
    """A base that shares no history with HEAD is refused with the fix, never checked as every draft."""
    _accepted_repo(tmp_path, status="draft")
    _git(tmp_path, "checkout", "-q", "--orphan", "lone")
    _git(tmp_path, "commit", "-q", "-m", "no shared history")

    result = _check(tmp_path, "--no-drafts", "--base", "main")

    assert result.exit_code == 2
    assert result.stdout == ""
    assert "where HEAD split from 'main'" in result.stderr
    assert "git fetch" in result.stderr


def _origin_main(root: Path) -> None:
    """Point origin/main at main, as a pull request's checkout has it."""
    _git(root, "update-ref", "refs/remotes/origin/main", "main")


def test_base_draft_never_blocks_an_unrelated_branch(tmp_path: Path) -> None:
    """main holds a draft; a branch that changes only other files passes the draft check."""
    _accepted_repo(tmp_path, status="draft")
    _origin_main(tmp_path)
    _write(tmp_path, "docs/how-to/install.md", "# Install\n\nRun it.\n")
    _git(tmp_path, "commit", "-qam", "unrelated")

    result = _check(tmp_path, "--no-drafts", "--base", "origin/main")

    assert result.exit_code == 0, result.output
    assert _draft_findings(tmp_path, "--base", "origin/main") == []


def test_base_draft_never_blocks_an_mv_link_rewrite(tmp_path: Path) -> None:
    """The mv tool on a concept the base draft links to rewrites that link; the draft still passes."""
    record = _accepted_repo(tmp_path, status="draft")
    _origin_main(tmp_path)
    move_concept(tmp_path, "decisions/0001-first", "decisions/0001-keep")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "mv")
    assert "(0001-keep.md)" in record.read_text()

    result = _check(tmp_path, "--no-drafts", "--base", "origin/main")

    assert result.exit_code == 0, result.output
    assert _draft_findings(tmp_path, "--base", "origin/main") == []


# Unaccepted: a record a change adds with another status and no human entry --

HUMAN = "verified:\n  - by: human:ada\n    at: 2026-01-01T00:00:00Z\n"


def _add_stream(root: Path, status: str = "stable", verified: str = "") -> Path:
    """On the checked-out branch, write decision 0003, filled in, with ``status`` and ``verified`` lines, uncommitted.

    It is written, so it holds none of the template's comments.
    """
    new_concept(
        root, "decision", "Use a stream", "Jobs go through a stream.", draft=True
    )
    path = root / STREAM_FILE
    fill(path)
    path.write_text(
        without_comments(path.read_text()).replace(
            "status: draft\n", f"status: {status}\n{verified}"
        )
    )
    return path


def _unaccepted_findings(root: Path, *args: str) -> list[dict]:
    """The unaccepted findings ``kmctl check --no-drafts --json ARGS`` reports."""
    result = _check(root, "--no-drafts", "--json", *args)
    return [f for f in json.loads(result.stdout) if f["check"] == "unaccepted"]


@pytest.mark.parametrize("status", ["stable", "deprecated"])
def test_unaccepted_added_record_fails_with_base(tmp_path: Path, status: str) -> None:
    """A record the branch adds with another status and no human entry fails, naming kmctl accept and the suggestion."""
    _accepted_repo(tmp_path)
    _add_stream(tmp_path, status)
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "set stable by hand")

    result = _check(tmp_path, "--no-drafts", "--base", "main")
    [finding] = _unaccepted_findings(tmp_path, "--base", "main")

    assert result.exit_code == 1
    assert finding["file"] == STREAM_FILE and finding["level"] == "error"
    assert (
        f"has status {status} but no verified entry naming a person"
        in finding["message"]
    )
    assert "kmctl accept 3" in finding["message"]
    assert "suggestion kmctl's CI action posts" in finding["message"]
    assert "never set status by hand" in finding["message"]


def test_unaccepted_added_record_with_a_human_entry_passes(tmp_path: Path) -> None:
    """A record the branch adds stable with a human verified entry is accepted and passes."""
    _accepted_repo(tmp_path)
    _add_stream(tmp_path, verified=HUMAN)
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "an accepted record")

    result = _check(tmp_path, "--no-drafts", "--base", "main")

    assert result.exit_code == 0, result.output


def test_unaccepted_base_record_is_never_judged(tmp_path: Path) -> None:
    """A stable record already on the base with no human entry passes, even when the branch renames it."""
    _accepted_repo(tmp_path)
    move_concept(tmp_path, "decisions/0002-use-a-queue", "decisions/0002-use-a-log")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "mv")

    result = _check(tmp_path, "--no-drafts", "--base", "main")

    assert result.exit_code == 0, result.output
    assert _unaccepted_findings(tmp_path, "--base", "main") == []


def test_unaccepted_without_base_judges_only_uncommitted_adds(tmp_path: Path) -> None:
    """Without --base, an untracked unaccepted record fails, and once committed it is no longer new."""
    _accepted_repo(tmp_path)
    _add_stream(tmp_path)

    before = _unaccepted_findings(tmp_path)
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "add")
    after = _unaccepted_findings(tmp_path)

    assert [f["file"] for f in before] == [STREAM_FILE]
    assert after == []


def test_unaccepted_passes_without_no_drafts(tmp_path: Path) -> None:
    """Like a draft, an unaccepted record passes plain kmctl check: only --no-drafts judges it."""
    _accepted_repo(tmp_path)
    _add_stream(tmp_path)

    assert _check(tmp_path).exit_code == 0


def test_draft_message_push_a_draft_accepted_on_the_pull_request(
    tmp_path: Path,
) -> None:
    """The draft check's message and the --no-drafts help say a draft is accepted on the pull request; none says to set status by hand."""
    _accepted_repo(tmp_path, status="draft")
    [finding] = [
        f
        for f in json.loads(_check(tmp_path, "--no-drafts", "--json").stdout)
        if f["check"] == "draft"
    ]
    help_text = " ".join(plain(_check(tmp_path, "--help").output).split())

    assert (
        "suggestion kmctl's CI action posts on the pull request" in finding["message"]
    )
    assert "Pushing a draft is fine" in help_text
    assert "fails only once the pull request is ready for review" in help_text
    assert "never set status by hand" in help_text


def test_draft_base_in_a_subfolder_bundle_passes(tmp_path: Path) -> None:
    """With the bundle in a subfolder of the git repository, a draft already on the base still never fails a branch."""
    outer = tmp_path / "outer"
    root = outer / "pkg"
    root.mkdir(parents=True)
    _accepted_repo(root, status="draft")
    shutil.move(str(root / ".git"), str(outer / ".git"))
    _git(outer, "add", "-A")
    _git(outer, "commit", "-q", "-m", "move the bundle into pkg/")
    _git(outer, "branch", "-f", "main")
    _git(outer, "switch", "-q", "-c", "topic2")

    result = _check(root, "--no-drafts", "--base", "main")

    assert result.exit_code == 0, result.output


# Decision length: caps on the records a change adds -------------------------

LONG_FILE = ".okf/decisions/0002-use-a-queue.md"
NEW_FILE = ".okf/decisions/0003-use-a-stream.md"
CUT = (
    "cut it toward the shape: about 100 words of Context, 150 of Decision, "
    "200 across the three Consequences subsections and 50 of Revisit when; "
    "move detail to a prototype or the pull request"
)


def _words(n: int, word: str = "word") -> str:
    """``n`` words, ten to a line."""
    return "\n".join(" ".join([word] * 10) for _ in range(n // 10)) + (
        "\n" + " ".join([word] * (n % 10)) if n % 10 else ""
    )


def _sized(
    title: str, body_words: int, description_words: int = 5, extra: str = ""
) -> str:
    """A stable decision whose body, from its heading on, holds ``body_words`` words, then ``extra``."""
    heading = f"# {title}"
    # The three "## Name" headings and the one word in Decision and Consequences.
    padding = body_words - len(heading.split()) - 8
    return (
        f'---\ntype: decision\ntitle: "{title}"\n'
        f'description: "{_words(description_words, "why").replace(chr(10), " ")}"\n'
        "status: stable\n---\n\n"
        f"{heading}\n\n## Context\n\n{_words(padding)}\n\n## Decision\n\nchosen\n\n"
        f"## Consequences\n\nsome\n{extra}"
    )


def _length_repo(root: Path) -> Path:
    """main holds 0001 and a 1500-word accepted decision 0002; the checkout is branch topic, split from main."""
    _good_repo(root)
    _write(root, LONG_FILE, _sized("ADR 0002: Use a queue", 1500))
    fixed = _check(root, "--fix")
    # Outside git every record is new, so 0002 warns; length never fails.
    assert fixed.exit_code == 0, fixed.output
    assert f"warning  decision-length  {LONG_FILE}" in fixed.output
    _git(root, "init", "-q", "-b", "main")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "first")
    _git(root, "checkout", "-q", "-b", "topic")
    return root / LONG_FILE


def _add_record(
    root: Path, body_words: int, description_words: int = 5, extra: str = ""
) -> Path:
    """Write decision 0003 with the given sizes and index it; nothing is committed."""
    _write(
        root,
        NEW_FILE,
        _sized("ADR 0003: Use a stream", body_words, description_words, extra),
    )
    assert _check(root, "--fix").exit_code in (0, 1)
    return root / NEW_FILE


def _length_findings(root: Path, *args: str) -> list[dict]:
    """The decision-length findings ``kmctl check --json ARGS`` reports for ``root``."""
    result = _check(root, "--json", *args)
    assert result.exit_code in (0, 1), result.output
    return [f for f in json.loads(result.stdout) if f["check"] == "decision-length"]


def _commit(root: Path, message: str = "change") -> None:
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", message)


def test_decision_length_new_record_over_700_body_words_warns(
    tmp_path: Path,
) -> None:
    """A new 750-word record warns without failing, and the message names the count, the 700-word cap and the fix."""
    _length_repo(tmp_path)
    _add_record(tmp_path, 750)
    _commit(tmp_path)

    result = _check(tmp_path, "--base", "main")
    [finding] = _length_findings(tmp_path, "--base", "main")

    assert result.exit_code == 0, result.output
    assert _check(tmp_path, "--base", "main", "--strict").exit_code == 1
    assert finding["level"] == "warning"
    assert finding["file"] == NEW_FILE
    assert finding["message"] == (
        f"body has 750 words, over the 700-word cap for a new decision record; {CUT}"
    )


def test_decision_length_new_record_over_500_body_words_warns(tmp_path: Path) -> None:
    """A new 550-word record is a warning, and check still passes: 500 is a target."""
    _length_repo(tmp_path)
    _add_record(tmp_path, 550)
    _commit(tmp_path)

    result = _check(tmp_path, "--base", "main")
    [finding] = _length_findings(tmp_path, "--base", "main")

    assert result.exit_code == 0, result.output
    assert finding["level"] == "warning"
    assert finding["message"] == (
        f"body has 550 words, over the 500-word cap for a new decision record; {CUT}"
    )


def test_decision_length_new_record_within_the_caps_passes(tmp_path: Path) -> None:
    """450 and 500 body words, with a 25-word description, are within the caps."""
    _length_repo(tmp_path)
    _add_record(tmp_path, 450, description_words=25)
    _commit(tmp_path)
    assert _length_findings(tmp_path, "--base", "main") == []
    _add_record(tmp_path, 500, description_words=25)
    _commit(tmp_path)

    assert _length_findings(tmp_path, "--base", "main") == []


@pytest.mark.parametrize(("words", "cap"), [(45, 40), (30, 25)])
def test_decision_length_new_record_long_description(
    tmp_path: Path, words: int, cap: int
) -> None:
    """A new record's 45-word and 30-word descriptions both warn, at the description's line, naming the cap they pass."""
    _length_repo(tmp_path)
    record = _add_record(tmp_path, 100, description_words=words)
    _commit(tmp_path)

    [finding] = _length_findings(tmp_path, "--base", "main")

    assert finding["level"] == "warning"
    assert (
        finding["line"]
        == record.read_text()
        .splitlines()
        .index(
            next(
                r
                for r in record.read_text().splitlines()
                if r.startswith("description:")
            )
        )
        + 1
    )
    assert finding["message"] == (
        f"description has {words} words, over the {cap}-word cap for a new "
        "decision record; cut it to one short sentence that states the decision"
    )


def _supersede(root: Path) -> None:
    """Supersede 0002 with a short new decision 0003, through kmctl's library."""
    new_concept(root, "decision", "Use a stream", "Why.", draft=False)
    supersede(root, "2", "3", "the new record replaces it")


@pytest.mark.parametrize(
    "edit",
    ["accept", "supersede", "correction", "body", "description"],
)
def test_decision_length_existing_record_edits_never_count(
    tmp_path: Path, edit: str
) -> None:
    """A 1500-word record already on the base gets no length finding, whatever the branch does to it."""
    record = _length_repo(tmp_path)
    if edit == "accept":
        record.write_text(record.read_text().replace("status: stable", "status: draft"))
        _git(tmp_path, "commit", "-qam", "draft on base")
        _git(tmp_path, "branch", "-f", "main")
        accepted = CliRunner().invoke(
            app, ["accept", "2", "--by", "human:ada", "--path", str(tmp_path)]
        )
        assert accepted.exit_code == 0, accepted.output
    elif edit == "supersede":
        _supersede(tmp_path)
    elif edit == "correction":
        record.write_text(
            record.read_text() + "\n## Corrections\n\n- 2026-11-30: a fact.\n"
        )
    elif edit == "body":
        record.write_text(record.read_text() + "\n" + _words(300) + "\n")
    else:
        record.write_text(
            record.read_text().replace(
                'description: "', f'description: "{_words(50, "more")} '
            )
        )
    _commit(tmp_path, edit)

    assert [f["file"] for f in _length_findings(tmp_path, "--base", "main")] == []
    assert [f["file"] for f in _length_findings(tmp_path)] == []


def test_decision_length_existing_record_beside_a_new_long_one(tmp_path: Path) -> None:
    """The plan's outcome: a branch adds a 750-word record and accepts, supersedes and edits the old one; one warning, on the new record."""
    record = _length_repo(tmp_path)
    _add_record(tmp_path, 750)
    record.write_text(
        record.read_text()
        + "\n"
        + _words(100)
        + "\n\n## Corrections\n\n- 2026-11-30: a fact.\n"
    )
    _commit(tmp_path)

    findings = _length_findings(tmp_path, "--base", "main")

    assert [(f["level"], f["file"]) for f in findings] == [("warning", NEW_FILE)]
    _git(tmp_path, "checkout", "-q", "main")
    assert _length_findings(tmp_path) == []


@pytest.mark.parametrize(
    ("extra", "words"),
    [
        ("\n## Corrections\n\n" + "- 2026-11-30: " + _words(300) + "\n", 450),
        ("\n## Correction, 2026-11-30\n\n" + _words(300) + "\n", 450),
        ("\n## Supersedes\n\n- [ADR 0001](0001-first.md): " + _words(300) + "\n", 450),
        ("\n<!-- " + _words(300) + " -->\n", 450),
        ("\nAlso rejected: " + _words(98) + "\n", 550),
        ("\n## Amended\n\n" + _words(98) + "\n", 550),
    ],
    ids=[
        "corrections",
        "old-correction",
        "supersedes",
        "comment",
        "also-rejected",
        "amended",
    ],
)
def test_decision_length_counting(tmp_path: Path, extra: str, words: int) -> None:
    """Corrections, Supersedes and HTML comments do not count; an Also rejected line and an Amended section do."""
    _length_repo(tmp_path)
    _add_record(tmp_path, 450, extra=extra)
    _commit(tmp_path)

    findings = _length_findings(tmp_path, "--base", "main")

    if words <= 500:
        assert findings == []
    else:
        [finding] = findings
        assert finding["message"].startswith(f"body has {words} words"), finding


def test_decision_length_without_base_untracked_record_warns(tmp_path: Path) -> None:
    """Without --base, an untracked long record is new: it warns, and fails only with --strict."""
    _length_repo(tmp_path)
    _add_record(tmp_path, 750)

    [finding] = _length_findings(tmp_path)

    assert (finding["level"], finding["file"]) == ("warning", NEW_FILE)
    assert _check(tmp_path).exit_code == 0
    assert _check(tmp_path, "--strict").exit_code == 1


def test_decision_length_without_base_staged_record_warns(tmp_path: Path) -> None:
    """Without --base, a long record staged but not committed is new."""
    _length_repo(tmp_path)
    _add_record(tmp_path, 750)
    _git(tmp_path, "add", "-A")

    assert [(f["level"], f["file"]) for f in _length_findings(tmp_path)] == [
        ("warning", NEW_FILE)
    ]


def test_decision_length_without_base_committed_record_is_existing(
    tmp_path: Path,
) -> None:
    """Without --base, a committed long record gives nothing, edited or not."""
    record = _length_repo(tmp_path)
    _add_record(tmp_path, 750)
    _commit(tmp_path)

    assert _length_findings(tmp_path) == []
    record.write_text(record.read_text() + "\n" + _words(100) + "\n")
    (tmp_path / NEW_FILE).write_text(
        (tmp_path / NEW_FILE).read_text() + "\n" + _words(100) + "\n"
    )
    assert _length_findings(tmp_path) == []


def test_decision_length_without_base_a_rename_is_not_new(tmp_path: Path) -> None:
    """The mv tool on a committed long record, staged, does not make it new."""
    _length_repo(tmp_path)
    move_concept(tmp_path, "decisions/0002-use-a-queue", "decisions/0002-keep")
    _git(tmp_path, "add", "-A")

    assert _length_findings(tmp_path) == []
    assert _length_findings(tmp_path, "--base", "main") == []


def test_decision_length_without_base_outside_git_every_record_counts(
    tmp_path: Path,
) -> None:
    """Outside a git repository every record is new."""
    _good_repo(tmp_path)
    _write(tmp_path, LONG_FILE, _sized("ADR 0002: Use a queue", 750))
    assert _check(tmp_path, "--fix").exit_code == 0

    assert [(f["level"], f["file"]) for f in _length_findings(tmp_path)] == [
        ("warning", LONG_FILE)
    ]


def test_decision_length_base_refuses_when_git_cannot_compare(tmp_path: Path) -> None:
    """A base HEAD shares no history with is refused with the fix, never read as every record new."""
    _length_repo(tmp_path)
    _git(tmp_path, "checkout", "-q", "--orphan", "lone")
    _git(tmp_path, "commit", "-q", "-m", "no shared history")

    result = _check(tmp_path, "--base", "main")

    assert result.exit_code == 2
    assert "which decision records this branch adds" in result.stderr
    assert "git fetch" in result.stderr


# Corrections: one section of dated lines; old dated headings still pass ----


def test_corrections_section_old_dated_headings_pass_check(tmp_path: Path) -> None:
    """A record that ends in old dated Correction headings, and a new one with Supersedes and Corrections, pass kmctl check."""
    _length_repo(tmp_path)
    _add_record(
        tmp_path,
        100,
        extra="\n## Supersedes\n\n- [ADR 0001](0001-first.md): why.\n\n"
        "## Corrections\n\n- 2026-11-30: a fact.\n",
    )
    record = tmp_path / LONG_FILE
    record.write_text(
        record.read_text()
        + "\n## Correction, 2026-10-16\n\nA fact.\n\n## Correction, 2026-11-01\n\nAnother.\n"
    )
    # check supersedes holds the replaced record to status deprecated.
    first = tmp_path / ".okf/decisions/0001-first.md"
    first.write_text(
        first.read_text().replace(
            'description: "A note."', 'description: "A note."\nstatus: deprecated'
        )
    )
    _commit(tmp_path)

    result = _check(tmp_path, "--base", "main", "--strict")

    assert result.exit_code == 0, result.output


def test_corrections_section_words_never_count_toward_a_cap(tmp_path: Path) -> None:
    """A new record of 490 words keeps no finding with 400 more words under Supersedes and Corrections."""
    _length_repo(tmp_path)
    _add_record(
        tmp_path,
        490,
        extra="\n## Supersedes\n\n- [ADR 0001](0001-first.md): "
        + _words(200)
        + "\n\n## Corrections\n\n- 2026-11-30: "
        + _words(200)
        + "\n",
    )
    _commit(tmp_path)

    assert _length_findings(tmp_path, "--base", "main") == []


# check supersedes: each ## Supersedes bullet links a deprecated record ------------


def _supersedes_repo(root: Path, status: str, bullet: str) -> None:
    """A good repository whose decision 0002 lists ``bullet`` under ## Supersedes and 0001 has ``status``."""
    _good_repo(root)
    _write(
        root,
        ".okf/decisions/0001-first.md",
        CONCEPT.format(title="ADR 0001").replace(
            'description: "A note."', f'description: "A note."\nstatus: {status}'
        ),
    )
    _write(
        root,
        ".okf/decisions/0002-second.md",
        CONCEPT.format(title="ADR 0002") + f"\n## Supersedes\n\n{bullet}\n",
    )
    _write(
        root,
        ".okf/decisions/index.md",
        "# Decisions\n\n- [ADR 0001](0001-first.md): the first.\n"
        "- [ADR 0002](0002-second.md): the second.\n",
    )


def _supersedes_findings(root: Path) -> list[tuple[str, int, str]]:
    return [
        (f["file"], f["line"], f["message"])
        for f in _findings(root)
        if f["check"] == "supersedes"
    ]


def test_supersedes_section_passes_a_deprecated_record(tmp_path: Path) -> None:
    """A deprecated record passes; a second link, in the reason, is not the record replaced."""
    _supersedes_repo(
        tmp_path,
        "deprecated",
        "- The draft check of [ADR 0001](0001-first.md): [ADR 0002](0002-second.md) says why.",
    )

    assert _supersedes_findings(tmp_path) == []


def test_supersedes_section_fails_a_record_that_is_not_deprecated(
    tmp_path: Path,
) -> None:
    _supersedes_repo(tmp_path, "stable", "- [ADR 0001](0001-first.md): why.")

    [(file, line, message)] = _supersedes_findings(tmp_path)
    result = _check(tmp_path)

    assert result.exit_code == 1
    assert file == ".okf/decisions/0002-second.md" and line == 11
    assert "not deprecated" in message and "supersede tool" in message


def test_supersedes_section_fails_a_link_that_does_not_resolve(tmp_path: Path) -> None:
    _supersedes_repo(tmp_path, "deprecated", "- [ADR 0009](0009-gone.md): why.")

    [(_, _, message)] = _supersedes_findings(tmp_path)

    assert "0009-gone.md, which does not exist" in message
    assert _check(tmp_path).exit_code == 1


def test_supersedes_section_fails_a_bullet_with_no_record(tmp_path: Path) -> None:
    _supersedes_repo(tmp_path, "deprecated", "- ADR 0001, because why.")

    [(_, _, message)] = _supersedes_findings(tmp_path)

    assert "links no record" in message


#: The epic's records, which list what they supersede only in ## Supersedes.
NORMALIZED = range(66, 73)
DECISIONS = Path(__file__).resolve().parents[3] / ".okf" / "decisions"


#: One ## Supersedes bullet: a record, or a part of one, then the reason.
BULLET = re.compile(r"- (?:The .+ of )?\[ADR \d{4}\]\(\d{4}-[a-z0-9-]+\.md\): \S.*\.")
_SECTION = re.compile(r"^## Supersedes\n(.*?)(?=^## |\Z)", re.MULTILINE | re.DOTALL)


@pytest.mark.parametrize("number", NORMALIZED, ids=lambda n: f"{n:04d}")
def test_supersedes_section_only_in_adrs_0066_to_0072(number: int) -> None:
    """Outside its ## Supersedes section the record never says supersedes; each bullet in it has the one form."""
    [path] = DECISIONS.glob(f"{number:04d}-*.md")
    body = path.read_text().split("\n---\n", 1)[1]

    assert "supersedes" not in _SECTION.sub("", body).lower(), path.name
    for section in _SECTION.findall(body):
        bullets = [x for x in section.splitlines() if x.strip()]
        assert bullets, path.name
        for bullet in bullets:
            assert BULLET.fullmatch(bullet), bullet


def test_supersedes_section_part_bullet_needs_only_a_resolving_link(
    tmp_path: Path,
) -> None:
    """A part bullet's record may stay stable; a broken part link still fails."""
    _supersedes_repo(
        tmp_path, "stable", "- The draft check of [ADR 0001](0001-first.md): why."
    )
    assert _supersedes_findings(tmp_path) == []

    _supersedes_repo(
        tmp_path, "stable", "- The draft check of [ADR 0009](0009-gone.md): why."
    )
    [(_, _, message)] = _supersedes_findings(tmp_path)
    assert "does not exist" in message


def test_supersedes_section_adr_0072_part_line_in_adr_0050() -> None:
    """ADR 0072 replaces only ADR 0050's draft check: 0050, deprecated by 0068, names that once, as the dated part line."""
    [old] = DECISIONS.glob("0050-*.md")
    [new] = DECISIONS.glob("0072-*.md")
    text = old.read_text()

    assert "status: deprecated" in text
    assert (
        f"- 2026-11-30: the draft check is superseded by [ADR 0072]({new.name})."
        in text
    )
    assert text.count(f"]({new.name})") == 1
    assert f"- The draft check of [ADR 0050]({old.name}): " in new.read_text()


# decision-comment: a written record a change adds holds no HTML comment ------

COMMENT = "<!-- Write for a teammate who has a few minutes. -->"


def _comment_findings(root: Path, *args: str) -> list[tuple[str, int | None]]:
    """The file and line of each decision-comment error ``kmctl check --json ARGS`` reports."""
    result = _check(root, "--json", *args)
    assert result.exit_code in (0, 1), result.output
    return [
        (f["file"], f["line"])
        for f in json.loads(result.stdout)
        if f["check"] == "decision-comment" and f["level"] == "error"
    ]


def _with_comment(text: str) -> str:
    """``text`` with ``COMMENT`` on its own line under ``## Decision``."""
    return text.replace("## Decision\n", f"## Decision\n\n{COMMENT}\n", 1)


def test_html_comment_in_an_accepted_record_a_change_adds_fails_naming_its_line(
    tmp_path: Path,
) -> None:
    _accepted_repo(tmp_path)
    _write(tmp_path, NEW_FILE, _with_comment(STREAM.format(status="stable")))
    assert _check(tmp_path, "--fix").exit_code == 1
    _commit(tmp_path, "add a record")
    line = (tmp_path / NEW_FILE).read_text().split("\n").index(COMMENT) + 1

    assert _check(tmp_path, "--base", "main").exit_code == 1
    assert _comment_findings(tmp_path, "--base", "main") == [(NEW_FILE, line)]
    assert _comment_findings(tmp_path) == []  # committed, so not new without --base


def test_html_comment_in_an_untracked_accepted_record_fails_without_base(
    tmp_path: Path,
) -> None:
    _accepted_repo(tmp_path)
    _write(tmp_path, NEW_FILE, _with_comment(STREAM.format(status="stable")))
    _check(tmp_path, "--fix")
    line = (tmp_path / NEW_FILE).read_text().split("\n").index(COMMENT) + 1

    assert _comment_findings(tmp_path) == [(NEW_FILE, line)]


def test_html_comment_in_an_added_draft_passes(tmp_path: Path) -> None:
    """A draft still needs the template's tips; accept removes them."""
    _accepted_repo(tmp_path)
    _write(tmp_path, NEW_FILE, _with_comment(STREAM.format(status="draft")))
    _check(tmp_path, "--fix")
    _commit(tmp_path, "add a draft")

    assert _comment_findings(tmp_path, "--base", "main") == []
    assert _comment_findings(tmp_path) == []


def test_html_comment_in_an_accepted_record_already_on_the_base_passes(
    tmp_path: Path,
) -> None:
    """A record merged with old comments, such as this repo's 0074, never fails."""
    record = _accepted_repo(tmp_path)
    record.write_text(_with_comment(record.read_text()))
    _git(tmp_path, "commit", "-qam", "old comments on main")
    _git(tmp_path, "branch", "-qf", "main")

    assert _comment_findings(tmp_path, "--base", "main") == []
    assert _comment_findings(tmp_path) == []


def test_html_comment_only_in_code_passes(tmp_path: Path) -> None:
    _accepted_repo(tmp_path)
    quoted = (
        "Init writes `<!-- kmctl:start -->` to CLAUDE.md.\n\n```\n<!-- x -->\n```\n"
    )
    _write(tmp_path, NEW_FILE, STREAM.format(status="stable") + "\n" + quoted)
    _check(tmp_path, "--fix")
    _commit(tmp_path, "add a record")

    assert _comment_findings(tmp_path, "--base", "main") == []


# decision-unfilled: a draft or a record a change adds must be filled in --------

STREAM = QUEUE.replace("0002", "0003").replace("queue", "stream")


def _unfilled_findings(root: Path, *args: str) -> list[tuple[str, str]]:
    """The file and message of each decision-unfilled finding ``kmctl check --json ARGS`` reports."""
    result = _check(root, "--json", *args)
    assert result.exit_code in (0, 1), result.output
    return [
        (f["file"], f["message"])
        for f in json.loads(result.stdout)
        if f["check"] == "decision-unfilled" and f["level"] == "error"
    ]


def test_unfilled_draft_fails_check_with_and_without_base(tmp_path: Path) -> None:
    """A draft on the base with a TODO and an empty section fails, whether or not the branch adds it."""
    record = _accepted_repo(tmp_path, status="draft")
    text = record.read_text().replace("every 5 seconds.", "every TODO seconds.")
    record.write_text(re.sub(r"(## Decision\n)\n.*?\n", r"\1", text, flags=re.DOTALL))
    _commit(tmp_path, "unfill the draft")
    line = (
        record.read_text()
        .split("\n")
        .index("- Workers poll the queue every TODO seconds.")
        + 1
    )

    for args in ((), ("--base", "main")):
        assert _check(tmp_path, *args).exit_code == 1
        assert _unfilled_findings(tmp_path, *args) == [
            (
                QUEUE_FILE,
                "## Decision is empty; fill the record in before it is accepted",
            ),
            (
                QUEUE_FILE,
                (
                    f"line {line} holds TODO: - Workers poll the queue every TODO "
                    "seconds.; fill the record in before it is accepted"
                ),
            ),
        ]


def test_unfilled_record_a_change_adds_fails_with_base(tmp_path: Path) -> None:
    """A stable record the branch adds with an empty Consequences fails; one that is filled passes."""
    _accepted_repo(tmp_path)
    _write(
        tmp_path,
        NEW_FILE,
        re.sub(
            r"(## Consequences\n)\n.*",
            r"\1",
            STREAM.format(status="stable"),
            flags=re.DOTALL,
        ),
    )
    assert _check(tmp_path, "--fix").exit_code == 1
    _commit(tmp_path, "add a record")

    assert _unfilled_findings(tmp_path, "--base", "main") == [
        (NEW_FILE, "## Consequences is empty; fill the record in before it is accepted")
    ]
    (tmp_path / NEW_FILE).write_text(STREAM.format(status="stable"))
    _commit(tmp_path, "fill it in")
    assert _check(tmp_path, "--base", "main").exit_code == 0


def test_unfilled_accepted_record_a_change_does_not_add_passes(tmp_path: Path) -> None:
    """An accepted record already on the base never fails on its text, even with a TODO."""
    record = _accepted_repo(tmp_path)
    record.write_text(record.read_text().replace("every 5 seconds.", "TODO."))
    _commit(tmp_path, "edit an accepted record")

    assert _unfilled_findings(tmp_path, "--base", "main") == []
    assert _unfilled_findings(tmp_path) == []
    assert _check(tmp_path, "--base", "main").exit_code == 0


def test_unfilled_every_record_in_this_repository_is_filled() -> None:
    """Each decision record on main passes, so the check never fails an upgrade here."""
    from kmctl.accept import unfilled

    records = sorted(DECISIONS.glob("[0-9]*.md"))

    assert len(records) >= 75
    assert {
        r.name: unfilled(r.read_text()) for r in records if unfilled(r.read_text())
    } == {}


# check related: a decision's related front matter names real .okf/ paths ----


@pytest.mark.parametrize(
    ("entries", "messages"),
    [
        ('["/decisions/0001-first.md", "/manifesto.md"]', []),
        ("[]", []),
        (
            '["/decisions/0009-gone.md"]',
            ["related entry /decisions/0009-gone.md does not exist"],
        ),
        (
            '["decisions/0001-first.md"]',
            [
                (
                    "related entry decisions/0001-first.md is not a path from "
                    ".okf/ with a leading /"
                )
            ],
        ),
        ('"/decisions/0001-first.md"', ["related is not a list of paths"]),
        ('["/"]', ["related entry / is not a concept inside .okf/"]),
        (
            '["/../docs/README.md"]',
            ["related entry /../docs/README.md is not a concept inside .okf/"],
        ),
    ],
    ids=["real", "empty", "missing", "no-slash", "not-a-list", "root", "outside"],
)
def test_related_entries_must_exist(
    tmp_path: Path, entries: str, messages: list[str]
) -> None:
    """kmctl check fails a related entry that is not a /-path to something that exists inside .okf/, and passes real ones."""
    _good_repo(tmp_path)
    _write(
        tmp_path,
        ".okf/decisions/0002-second.md",
        '---\ntype: decision\ntitle: "ADR 0002: Second"\ndescription: "A note."\n'
        f"status: stable\nrelated: {entries}\n---\n\n# ADR 0002: Second\n",
    )
    _check(tmp_path, "--fix")

    result = _check(tmp_path, "--json")
    found = [f for f in json.loads(result.stdout) if f["check"] == "related"]

    assert [f["message"].split(";")[0] for f in found] == messages
    assert all(f["level"] == "error" for f in found)
    assert result.exit_code == (1 if messages else 0), result.output


def _grown_bundle(root: Path) -> None:
    """A freshly initialised repository whose bundle then gains one practice, as the Leo repository's did."""
    scaffold(root)
    new_concept(root, "practice", "Retry flaky network calls", "Retry them.")


def _docs_empty(root: Path, *args: str) -> tuple[list[dict], int]:
    """The ``docs-empty`` findings of ``kmctl check --json`` on ``root``, and its exit code."""
    result = _check(root, "--json", *args)
    found = [f for f in json.loads(result.stdout) if f["check"] == "docs-empty"]
    return found, result.exit_code


@pytest.mark.parametrize("shape", ["no-pages", "loose-pages", "no-docs-folder"])
def test_check_docs_empty_warns_on_a_grown_bundle_with_no_diataxis_page(
    tmp_path: Path, shape: str
) -> None:
    """A bundle past what init writes, with no page in a Diataxis folder, gets one warning and exit 0 (#135)."""
    _grown_bundle(tmp_path)
    if shape == "loose-pages":
        for name in ("POC.md", "signing.md", "pipeline-comparison.md"):
            _write(tmp_path, f"docs/{name}", f"# {name}\n")
        index = tmp_path / "docs/README.md"
        index.write_text(
            index.read_text()
            + "\n- [POC](POC.md)\n- [Signing](signing.md)\n"
            + "- [Pipelines](pipeline-comparison.md)\n"
        )
    elif shape == "no-docs-folder":
        shutil.rmtree(tmp_path / "docs")

    [finding], code = _docs_empty(tmp_path)

    assert finding["level"] == "warning"
    assert "new tool, kind doc" in finding["message"]
    for folder in ("tutorials", "how-to", "reference", "explanation"):
        assert folder in finding["message"], folder
    if shape == "loose-pages":
        assert "3 pages outside the Diataxis folders" in finding["message"]
    assert code == 0
    assert _docs_empty(tmp_path, "--strict")[1] == 1


def test_check_docs_empty_is_silent_on_a_fresh_init(tmp_path: Path) -> None:
    """kmctl init writes a manifesto, a summary and a first decision; that is not a grown bundle."""
    scaffold(tmp_path)

    assert _docs_empty(tmp_path) == ([], 0)


def test_check_docs_empty_is_silent_once_a_diataxis_page_exists(tmp_path: Path) -> None:
    _grown_bundle(tmp_path)
    new_doc(tmp_path, "how-to", "Install the tool", "How to install it.")

    found, code = _docs_empty(tmp_path)

    assert found == []
    assert code == 0


# check --fix marks deprecated records at their top --------------------------------

OLD_STYLE = ".okf/decisions/0002-old.md"
DATED = ".okf/decisions/0006-dated.md"


def _marked_repo(root: Path) -> Path:
    """_superseded_repo plus 0006, deprecated with only supersede's dated Corrections line."""
    index = _superseded_repo(root)
    _write(
        root,
        DATED,
        _deprecated(
            "ADR 0006: Dated",
            "- Status: Accepted\n\nChose it.\n\n## Corrections\n\n"
            "- 2026-11-29: superseded by [ADR 0003](0003-new.md).",
        ),
    )
    return index


def test_fix_superseded_top_line_added_to_old_style_and_dated_records(
    tmp_path: Path,
) -> None:
    """--fix adds the top line under each record's title and keeps the line at its end."""
    _marked_repo(tmp_path)
    old_before = (tmp_path / OLD_STYLE).read_text()
    dated_before = (tmp_path / DATED).read_text()

    result = _check(tmp_path, "--fix")

    assert result.exit_code == 0, result.output
    old = (tmp_path / OLD_STYLE).read_text()
    dated = (tmp_path / DATED).read_text()
    assert (
        "# ADR 0002: Old\n\n> Superseded by [ADR 0003](0003-new.md) on 2026-11-30.\n\n"
        "Chose it.\n"
    ) in old
    assert (
        "# ADR 0006: Dated\n\n> Superseded by [ADR 0003](0003-new.md) on 2026-11-29.\n\n"
        "- Status: Accepted\n"
    ) in dated
    assert old.endswith(old_before.split("\n---\n", 1)[1].split("Chose it.", 1)[1])
    assert dated.endswith(dated_before.split("\n---\n", 1)[1].split("Chose it.", 1)[1])
    assert f"fixed {OLD_STYLE}" in result.stdout
    assert f"fixed {DATED}" in result.stdout


def test_fix_superseded_top_line_without_a_date(tmp_path: Path) -> None:
    """An old-style line with no dated heading above it gets a top line with no date."""
    _good_repo(tmp_path)
    _write(
        tmp_path,
        OLD_STYLE,
        _deprecated(
            "ADR 0002: Old", "Chose it.\n\nSuperseded by [ADR 0001](0001-first.md)."
        ),
    )

    assert _check(tmp_path, "--fix").exit_code == 0

    assert (
        "\n\n> Superseded by [ADR 0001](0001-first.md).\n\nChose it."
        in (tmp_path / OLD_STYLE).read_text()
    )


def test_fix_superseded_top_line_leaves_others_alone(tmp_path: Path) -> None:
    """A stable record with the line, a deprecated one without it, and a marked one are left alone."""
    _marked_repo(tmp_path)
    assert _check(tmp_path, "--fix").exit_code == 0
    names = ("0003-new.md", "0004-dropped.md", "0005-quoted.md")
    before = {n: (tmp_path / ".okf/decisions" / n).read_text() for n in names}

    assert _check(tmp_path, "--fix").exit_code == 0

    for name in names:
        assert "> Superseded" not in before[name], name
        assert (tmp_path / ".okf/decisions" / name).read_text() == before[name]


def test_fix_superseded_top_line_second_run_changes_nothing(tmp_path: Path) -> None:
    _marked_repo(tmp_path)
    assert _check(tmp_path, "--fix").exit_code == 0
    before = {p: p.read_bytes() for p in (tmp_path / ".okf").rglob("*.md")}

    result = _check(tmp_path, "--fix")

    assert result.exit_code == 0, result.output
    assert "fixed" not in result.stdout
    assert {p: p.read_bytes() for p in (tmp_path / ".okf").rglob("*.md")} == before


def test_fix_superseded_top_line_through_the_mcp_tool(tmp_path: Path) -> None:
    """The check tool with fix marks the record as the CLI does."""
    _marked_repo(tmp_path)

    result = tool("check", fix=True, path=str(tmp_path))

    assert OLD_STYLE in result["fixed"]
    assert "> Superseded by [ADR 0003]" in (tmp_path / OLD_STYLE).read_text()


def test_fix_superseded_description_prefixed_once(tmp_path: Path) -> None:
    """--fix starts a superseded record's description with "Superseded by ADR N." once."""
    from kmctl.okf import front_matter

    _marked_repo(tmp_path)

    assert _check(tmp_path, "--fix").exit_code == 0
    assert _check(tmp_path, "--fix").exit_code == 0

    for rel in (OLD_STYLE, DATED):
        assert front_matter(tmp_path / rel)["description"] == (
            "Superseded by ADR 0003. A choice."
        ), rel
        assert (tmp_path / rel).read_text().count("Superseded by ADR 0003.") == 1
    for name in ("0003-new.md", "0004-dropped.md", "0005-quoted.md"):
        assert front_matter(tmp_path / ".okf/decisions" / name)["description"] == (
            "A choice."
        )


# The decisions index puts superseded records in their own section ----------------


def test_superseded_section_lists_live_records_then_deprecated_ones(
    tmp_path: Path,
) -> None:
    """Live records first; every deprecated one, superseded or dropped, under ## Superseded."""
    index = _marked_repo(tmp_path)

    assert _check(tmp_path, "--fix").exit_code == 0

    text = index.read_text()
    live, old = text.split("\n\n## Superseded\n\n")
    assert [line.split("](")[1].split(")")[0] for line in old.splitlines()] == [
        "0002-old.md",
        "0004-dropped.md",
        "0006-dated.md",
    ]
    assert [
        x.split("](")[1].split(")")[0] for x in live.splitlines() if x.startswith("- ")
    ] == ["0001-first.md", "0003-new.md", "0005-quoted.md"]
    assert text.count("## Superseded") == 1
    assert text.endswith("\n")


def test_superseded_section_a_rerun_and_an_appended_entry(tmp_path: Path) -> None:
    """A second --fix leaves the index as it was, and moves a live entry appended after the section up."""
    index = _marked_repo(tmp_path)
    assert _check(tmp_path, "--fix").exit_code == 0
    written = index.read_text()

    assert _check(tmp_path, "--fix").exit_code == 0
    assert index.read_text() == written

    _write(tmp_path, ".okf/decisions/0007-later.md", CONCEPT.format(title="ADR 0007"))
    index.write_text(written + "- [ADR 0007](0007-later.md): A note.\n")
    assert _check(tmp_path).exit_code == 0
    assert _check(tmp_path, "--fix").exit_code == 0
    text = index.read_text()
    assert text.index("0007-later.md") < text.index("## Superseded")
    assert _check(tmp_path, "--fix").exit_code == 0
    assert index.read_text() == text


def test_superseded_section_check_passes_an_old_flat_index(tmp_path: Path) -> None:
    """kmctl check judges which entries an index lists, not their order or section."""
    index = _marked_repo(tmp_path)
    assert _check(tmp_path, "--fix").exit_code == 0
    flat = "".join(
        line + "\n"
        for line in index.read_text().splitlines()
        if line.strip() and line != "## Superseded"
    )
    index.write_text(flat)

    result = _check(tmp_path)

    assert result.exit_code == 0, result.output
    assert index.read_text() == flat


def test_superseded_section_one_heading_when_every_record_is_superseded(
    tmp_path: Path,
) -> None:
    _good_repo(tmp_path)
    _write(
        tmp_path,
        ".okf/decisions/0001-first.md",
        _deprecated("ADR 0001: First", "Superseded by [ADR 0001](0001-first.md)."),
    )
    index = tmp_path / ".okf/decisions/index.md"

    assert _check(tmp_path, "--fix").exit_code == 0
    written = index.read_text()
    assert _check(tmp_path, "--fix").exit_code == 0

    assert index.read_text() == written
    assert written.count("## Superseded") == 1
    assert written.startswith("# Decisions\n\n## Superseded\n\n- [ADR 0001: First]")


def test_superseded_section_only_in_decisions(tmp_path: Path) -> None:
    """Other sections keep a flat index, deprecated concepts and all."""
    _good_repo(tmp_path)
    _write(
        tmp_path,
        ".okf/practices/0001-gone.md",
        '---\ntype: practice\ntitle: "Gone"\ndescription: "Old."\nstatus: deprecated\n---\n\n# Gone\n',
    )
    _write(tmp_path, ".okf/practices/index.md", "# Practices\n")

    _check(tmp_path, "--fix")

    assert "## Superseded" not in (tmp_path / ".okf/practices/index.md").read_text()
