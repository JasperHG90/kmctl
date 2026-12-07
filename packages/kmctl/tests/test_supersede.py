import json
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from fixtures.tools import tool
from helpers import HAND_LOG, fill, okf_validate
from mcp.server.mcpserver.exceptions import ToolError
from typer.testing import CliRunner, Result

from kmctl import app
from kmctl.checks import section_index
from kmctl.concepts import ConceptError, new_concept
from kmctl.okf import front_matter
from kmctl.scaffold import scaffold
from kmctl.supersede import supersede

REASON = "the new record replaces it"

OLD = ".okf/decisions/0002-use-a-queue.md"
NEW = ".okf/decisions/0003-use-a-stream.md"


def _invoke(*args: str) -> Result:
    return CliRunner().invoke(app, list(args))


def _repo(root: Path) -> Path:
    """A bundle with init's decision 0001 and two more; 0002 carries a hand-added decision_status."""
    scaffold(root)
    for title in ("Use a queue", "Use a stream"):
        new_concept(root, "decision", title, f"{title}.", draft=False)
    fill(root / OLD)
    fill(root / NEW)
    old = root / OLD
    old.write_text(
        old.read_text().replace(
            "status: stable\n", "status: stable\ndecision_status: Accepted\n"
        )
    )
    return root


def _supersede(root: Path, old: str = "0002", new: str = "0003") -> dict[str, Any]:
    """The JSON kmctl's supersede tool returns, with REASON."""
    return tool("supersede", old=old, new=new, reason=REASON, path=str(root))


def test_supersede_marks_old_record(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    before = (root / OLD).read_text()
    body_before = before.split("\n---\n", 1)[1]

    result = _supersede(root)
    after = (root / OLD).read_text()

    assert result == {
        "old": "decisions/0002-use-a-queue",
        "new": "decisions/0003-use-a-stream",
    }
    assert front_matter(root / OLD)["status"] == "deprecated"
    assert front_matter(root / OLD)["decision_status"] == "Accepted"
    top = (
        f"\n> Superseded by [ADR 0003](0003-use-a-stream.md) on "
        f"{datetime.now(UTC).date().isoformat()}.\n"
    )
    assert after.split("\n---\n", 1)[1].replace(top, "", 1) == body_before


def test_supersede_links_both_ways(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    _supersede(root)

    old = (root / OLD).read_text()
    assert (
        "\n# ADR 0002: Use a queue\n\n> Superseded by [ADR 0003](0003-use-a-stream.md) "
        f"on {datetime.now(UTC).date().isoformat()}.\n"
    ) in old
    assert "\n## Corrections\n" not in old
    assert "## Correction," not in old
    assert (
        (root / NEW)
        .read_text()
        .endswith(f"\n## Supersedes\n\n- [ADR 0002](0002-use-a-queue.md): {REASON}.\n")
    )


def test_supersede_updates_index(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    _supersede(root)

    [line] = [
        line
        for line in (root / ".okf/decisions/index.md").read_text().splitlines()
        if "(0002-use-a-queue.md)" in line
    ]
    assert ": Superseded by ADR 0003. " in line and "(superseded" not in line


def test_supersede_no_log_write(tmp_path: Path) -> None:
    """Superseding a record leaves a kept log as it was."""
    root = _repo(tmp_path)
    log = root / ".okf/log.md"
    log.write_bytes(HAND_LOG)

    supersede(root, "0002", "0003", "a stream keeps order")

    assert log.read_bytes() == HAND_LOG


def test_supersede_validates(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    _supersede(root)

    check = okf_validate(root / ".okf")
    assert check.returncode == 0, check.stdout + check.stderr
    assert _invoke("check", "--path", str(root)).exit_code == 0


def test_supersede_refusals(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    _supersede(root)
    snapshot = {p: p.read_text() for p in (root / ".okf").rglob("*.md")}

    cases = [
        ("0009", "0003"),
        ("0003", "0009"),
        ("0002", "0003"),
        ("0003", "0003"),
        ("\u00b2", "0003"),
    ]
    for old, new in cases:
        with pytest.raises(ToolError, match="refused:"):
            _supersede(root, old, new)

    assert {p: p.read_text() for p in (root / ".okf").rglob("*.md")} == snapshot


def test_supersede_then_fix_superseded_marker_unchanged(tmp_path: Path) -> None:
    """kmctl check --fix after a supersede leaves the index, marker included, as supersede wrote it."""
    root = _repo(tmp_path)
    index = root / ".okf/decisions/index.md"
    index.write_text(
        index.read_text().replace("Use a stream.", "Use a stream. (amended: hand note)")
    )
    _supersede(root)
    written = index.read_text()

    result = _invoke("check", "--fix", "--path", str(root))

    assert result.exit_code == 0, result.output
    assert index.read_text() == written
    [line] = [line for line in written.splitlines() if "(0002-use-a-queue.md)" in line]
    assert line.endswith(": Superseded by ADR 0003. Use a queue.")


# The ## Supersedes section and the dated Corrections line ----------------------

NOW = datetime(2026, 11, 30, 12, tzinfo=UTC)


def test_supersedes_section_is_the_new_record_s_last(tmp_path: Path) -> None:
    """The new record ends in ## Supersedes with one bullet, the reason ending in one full stop."""
    root = _repo(tmp_path)
    before = (root / NEW).read_text()

    supersede(root, "2", "3", "a stream keeps the order.", now=NOW)

    after = (root / NEW).read_text()
    assert after.startswith(before.rstrip("\n"))
    assert after.endswith(
        "\n\n## Supersedes\n\n- [ADR 0002](0002-use-a-queue.md): a stream keeps the order.\n"
    )


def test_supersedes_section_part_bullet(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    supersede(root, "2", "3", "it keeps order", part="draft check", now=NOW)

    assert (
        (root / NEW)
        .read_text()
        .endswith(
            "- The draft check of [ADR 0002](0002-use-a-queue.md): it keeps order.\n"
        )
    )


def test_supersedes_section_takes_a_second_bullet_before_corrections(
    tmp_path: Path,
) -> None:
    """A second supersede adds its bullet to the same section, which stays before ## Corrections."""
    root = _repo(tmp_path)
    new_concept(root, "decision", "Use a log", "Use a log.", draft=False)
    fill(root / ".okf/decisions/0004-use-a-log.md")
    new = root / NEW
    new.write_text(new.read_text() + "\n## Corrections\n\n- 2026-11-29: a fact.\n")

    supersede(root, "2", "3", "first reason", now=NOW)
    supersede(root, "4", "3", "second reason", now=NOW)

    text = new.read_text()
    assert text.endswith(
        "## Supersedes\n\n"
        "- [ADR 0002](0002-use-a-queue.md): first reason.\n"
        "- [ADR 0004](0004-use-a-log.md): second reason.\n\n"
        "## Corrections\n\n- 2026-11-29: a fact.\n"
    )
    assert len(re.findall(r"^## Supersedes$", text, re.MULTILINE)) == 1


def test_supersedes_section_old_record_keeps_its_corrections(
    tmp_path: Path,
) -> None:
    """The old record's existing ## Corrections stays as it was; only the top line is added to its body."""
    root = _repo(tmp_path)
    old = root / OLD
    old.write_text(old.read_text() + "\n## Corrections\n\n- 2026-11-29: a fact.\n")
    body = old.read_text().split("\n---\n", 1)[1]

    supersede(root, "2", "3", "a reason", now=NOW)

    text = old.read_text()
    top = "\n> Superseded by [ADR 0003](0003-use-a-stream.md) on 2026-11-30.\n"
    assert text.split("\n---\n", 1)[1].replace(top, "", 1) == body
    assert text.endswith("## Corrections\n\n- 2026-11-29: a fact.\n")
    assert front_matter(old)["status"] == "deprecated"


def test_supersedes_section_index_marker_reads_the_new_line(tmp_path: Path) -> None:
    """The index marker comes from supersede's top line alone, and from an older record's Superseded by line."""
    root = _repo(tmp_path)
    supersede(root, "2", "3", "a reason", now=NOW)
    legacy = root / ".okf/decisions/0001-keep-project-knowledge-in-an-okf-bundle.md"
    legacy.write_text(
        legacy.read_text().replace("status: draft", "status: deprecated")
        + "\n## Correction, 2026-01-01\n\nSuperseded by [ADR 0003](0003-use-a-stream.md).\n"
    )

    assert _invoke("check", "--fix", "--path", str(root)).exit_code in (0, 1)

    index = (root / ".okf/decisions/index.md").read_text()
    for name in ("0001-", "0002-"):
        [line] = [x for x in index.splitlines() if f"({name}" in x]
        assert ": Superseded by ADR 0003. " in line and "(superseded" not in line, line


def test_supersedes_section_refuses_an_empty_reason_or_part(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    snapshot = {p: p.read_text() for p in (root / ".okf").rglob("*.md")}

    for reason, part in ((" ", None), ("why", " ")):
        try:
            supersede(root, "2", "3", reason, part=part)
        except ConceptError as error:
            assert "empty" in str(error)
        else:
            raise AssertionError((reason, part))

    assert {p: p.read_text() for p in (root / ".okf").rglob("*.md")} == snapshot


# supersede with part: only that part is replaced ---------------------------------


def _index_line(root: Path, name: str) -> str:
    [line] = [
        x
        for x in (root / ".okf/decisions/index.md").read_text().splitlines()
        if f"({name}" in x
    ]
    return line


def test_supersedes_section_part_keeps_a_stable_record_stable(tmp_path: Path) -> None:
    """With part, a stable old record stays stable, gets a dated part line and no index marker."""
    root = _repo(tmp_path)

    supersede(root, "2", "3", "it keeps order", part="draft check", now=NOW)

    old = (root / OLD).read_text()
    assert front_matter(root / OLD)["status"] == "stable"
    assert (
        "\n\n> The draft check is superseded by [ADR 0003](0003-use-a-stream.md) "
        "on 2026-11-30.\n\n"
    ) in old
    assert "> Superseded by" not in old
    assert "superseded by ADR" not in _index_line(root, "0002-")
    assert _invoke("check", "--path", str(root)).exit_code == 0


def test_supersedes_section_part_accepts_a_deprecated_record(tmp_path: Path) -> None:
    """ADR 0072's case: a part of a record another one already deprecated; its status and marker stay."""
    root = _repo(tmp_path)
    new_concept(root, "decision", "Use a log", "Use a log.", draft=False)
    fill(root / ".okf/decisions/0004-use-a-log.md")
    supersede(root, "2", "3", "a stream keeps order", now=NOW)
    before = (root / OLD).read_text()

    supersede(root, "2", "4", "a log keeps more", part="draft check", now=NOW)

    after = (root / OLD).read_text()
    assert front_matter(root / OLD)["status"] == "deprecated"
    part = (
        "> The draft check is superseded by [ADR 0004](0004-use-a-log.md) "
        "on 2026-11-30.\n\n"
    )
    assert part in after
    assert after.replace(part, "", 1) == before
    assert ": Superseded by ADR 0003. " in _index_line(root, "0002-")
    assert (
        (root / ".okf/decisions/0004-use-a-log.md")
        .read_text()
        .endswith(
            "- The draft check of [ADR 0002](0002-use-a-queue.md): a log keeps more.\n"
        )
    )
    assert _invoke("check", "--path", str(root)).exit_code == 0


def test_supersedes_section_whole_record_still_refuses_a_deprecated_one(
    tmp_path: Path,
) -> None:
    root = _repo(tmp_path)
    supersede(root, "2", "3", "a reason", now=NOW)
    snapshot = {p: p.read_text() for p in (root / ".okf").rglob("*.md")}

    try:
        supersede(root, "2", "1", "again")
    except ConceptError as error:
        assert "already deprecated" in str(error)
    else:
        raise AssertionError("superseded a deprecated record whole")
    assert {p: p.read_text() for p in (root / ".okf").rglob("*.md")} == snapshot


# The top line under the old record's title ---------------------------------------


def _body_lines(path: Path) -> list[str]:
    """The non-blank lines of a record's body, after its front matter."""
    body = path.read_text().split("\n---\n", 1)[1]
    return [line for line in body.splitlines() if line.strip()]


def _git(root: Path, *args: str) -> None:
    """Run git in ``root`` as a fixed author."""
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
        cwd=root,
        check=True,
        capture_output=True,
    )


def test_supersede_top_line_sits_right_under_the_title(tmp_path: Path) -> None:
    """The superseded-by line is the first body line under the # title, not under ## Corrections."""
    root = _repo(tmp_path)
    before = _body_lines(root / OLD)

    supersede(root, "2", "3", "a reason", now=NOW)

    lines = _body_lines(root / OLD)
    assert lines[0] == "# ADR 0002: Use a queue"
    assert lines[1] == (
        "> Superseded by [ADR 0003](0003-use-a-stream.md) on 2026-11-30."
    )
    assert lines[:1] + lines[2:] == before
    text = (root / OLD).read_text()
    assert "# ADR 0002: Use a queue\n\n> Superseded by" in text
    assert "> Superseded by [ADR 0003](0003-use-a-stream.md) on 2026-11-30.\n\n" in text
    assert "\n## Corrections\n" not in text
    assert front_matter(root / OLD)["status"] == "deprecated"
    assert (
        (root / NEW)
        .read_text()
        .endswith("\n## Supersedes\n\n- [ADR 0002](0002-use-a-queue.md): a reason.\n")
    )


def test_supersede_top_line_for_a_part(tmp_path: Path) -> None:
    """A part supersede words the top line for the part and keeps the record's status."""
    root = _repo(tmp_path)

    supersede(root, "2", "3", "it keeps order", part="draft check", now=NOW)

    lines = _body_lines(root / OLD)
    assert lines[1] == (
        "> The draft check is superseded by [ADR 0003](0003-use-a-stream.md) "
        "on 2026-11-30."
    )
    assert front_matter(root / OLD)["status"] == "stable"
    assert "\n## Corrections\n" not in (root / OLD).read_text()


def test_supersede_top_line_part_goes_below_the_whole_line(tmp_path: Path) -> None:
    """A part supersede of a deprecated record adds its line below the whole-record line."""
    root = _repo(tmp_path)
    new_concept(root, "decision", "Use a log", "Use a log.", draft=False)
    fill(root / ".okf/decisions/0004-use-a-log.md")
    supersede(root, "2", "3", "a stream keeps order", now=NOW)

    supersede(root, "2", "4", "a log keeps more", part="draft check", now=NOW)

    lines = _body_lines(root / OLD)
    assert lines[1:3] == [
        "> Superseded by [ADR 0003](0003-use-a-stream.md) on 2026-11-30.",
        (
            "> The draft check is superseded by [ADR 0004](0004-use-a-log.md) "
            "on 2026-11-30."
        ),
    ]


def test_supersede_top_line_alone_gives_the_index_marker(tmp_path: Path) -> None:
    """The index marker reads a record that carries only the top line."""
    root = _repo(tmp_path)

    supersede(root, "2", "3", "a reason", now=NOW)

    assert ": Superseded by ADR 0003. " in _index_line(root, "0002-")
    assert _invoke("check", "--path", str(root)).exit_code == 0


def test_supersede_top_line_alone_gives_the_index_marker_without_the_prefix(
    tmp_path: Path,
) -> None:
    """With no description prefix, the index entry ends in the marker read from the top line alone."""
    root = _repo(tmp_path)
    supersede(root, "2", "3", "a reason", now=NOW)
    path = root / OLD
    path.write_text(path.read_text().replace("Superseded by ADR 0003. ", "", 1))
    assert "Superseded by [ADR" not in path.read_text().split("> Superseded by", 1)[1]

    index = section_index(root / ".okf" / "decisions")

    [line] = [row for row in index.splitlines() if "(0002-" in row]
    assert line.endswith(" (superseded by ADR 0003)"), line


def test_supersede_top_line_is_no_rewrite(tmp_path: Path) -> None:
    """check --base reports no rewrite for an accepted record supersede marked."""
    root = _repo(tmp_path)
    _git(root, "init", "-q", "-b", "main")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "first")
    _git(root, "checkout", "-q", "-b", "topic")

    supersede(root, "2", "3", "a reason", now=NOW)

    result = _invoke("check", "--base", "main", "--json", "--path", str(root))
    assert [f for f in json.loads(result.stdout) if f["check"] == "rewrite"] == []


# The description prefix ----------------------------------------------------------


def test_supersede_superseded_description_prefixed_once(tmp_path: Path) -> None:
    """The old record's description starts with "Superseded by ADR N." and only once."""
    root = _repo(tmp_path)

    supersede(root, "2", "3", "a reason", now=NOW)
    assert _invoke("check", "--fix", "--path", str(root)).exit_code == 0

    description = front_matter(root / OLD)["description"]
    assert description == "Superseded by ADR 0003. Use a queue."
    assert (root / OLD).read_text().count("Superseded by ADR 0003.") == 1
    assert front_matter(root / NEW)["description"] == "Use a stream."


def test_supersede_superseded_description_not_for_a_part(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    supersede(root, "2", "3", "it keeps order", part="draft check", now=NOW)

    assert front_matter(root / OLD)["description"] == "Use a queue."


@pytest.mark.parametrize(
    "line",
    [
        "description: 'It''s a queue.'",
        "description: It is a queue.",
        'description: "It is a \\"queue\\"."',
        "description: >-\n  It is a\n  queue.",
    ],
)
def test_supersede_superseded_description_keeps_its_quoting(
    tmp_path: Path, line: str
) -> None:
    """Only the description changes, in its own quoting, and it still parses."""
    root = _repo(tmp_path)
    old = root / OLD
    old.write_text(old.read_text().replace('description: "Use a queue."', line))
    expected = "Superseded by ADR 0003. " + front_matter(old)["description"]
    head = old.read_text().split("\n---\n", 1)[0]

    supersede(root, "2", "3", "a reason", now=NOW)

    assert front_matter(old)["description"] == expected
    new_head = old.read_text().split("\n---\n", 1)[0]
    others = [x for x in new_head.splitlines() if not x.startswith("status:")]
    assert len(others) == len(
        [x for x in head.splitlines() if not x.startswith("status:")]
    )
