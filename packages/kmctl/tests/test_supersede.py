import re
from datetime import UTC, date, datetime
from pathlib import Path

from conftest import HAND_LOG, okf_validate
from typer.testing import CliRunner, Result

from kmctl import app
from kmctl.concepts import ConceptError
from kmctl.okf import front_matter
from kmctl.supersede import CLI_REASON, supersede

OLD = ".okf/decisions/0002-use-a-queue.md"
NEW = ".okf/decisions/0003-use-a-stream.md"


def _invoke(*args: str) -> Result:
    return CliRunner().invoke(app, list(args))


def _repo(root: Path) -> Path:
    """A bundle with init's decision 0001 and two more; 0002 carries a hand-added decision_status."""
    assert _invoke("init", "--path", str(root)).exit_code == 0
    for title in ("Use a queue", "Use a stream"):
        result = _invoke(
            "new", "decision", title, "--description", f"{title}.", "--path", str(root)
        )
        assert result.exit_code == 0, result.output
    old = root / OLD
    old.write_text(
        old.read_text().replace(
            "status: stable\n", "status: stable\ndecision_status: Accepted\n"
        )
    )
    return root


def _supersede(root: Path, old: str = "0002", new: str = "0003") -> Result:
    return _invoke("decision", "supersede", old, "--by", new, "--path", str(root))


def test_supersede_marks_old_record(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    before = (root / OLD).read_text()
    body_before = before.split("\n---\n", 1)[1]

    result = _supersede(root)
    after = (root / OLD).read_text()

    assert result.exit_code == 0, result.output
    assert front_matter(root / OLD)["status"] == "deprecated"
    assert front_matter(root / OLD)["decision_status"] == "Accepted"
    assert after.split("\n---\n", 1)[1].startswith(body_before)


def test_supersede_links_both_ways(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    _supersede(root)

    old = (root / OLD).read_text()
    assert old.endswith(
        f"\n## Corrections\n\n- {date.today().isoformat()}: superseded by "
        "[ADR 0003](0003-use-a-stream.md).\n"
    )
    assert "## Correction," not in old
    assert (
        (root / NEW)
        .read_text()
        .endswith(
            f"\n## Supersedes\n\n- [ADR 0002](0002-use-a-queue.md): {CLI_REASON}.\n"
        )
    )


def test_supersede_updates_index(tmp_path: Path) -> None:
    root = _repo(tmp_path)

    _supersede(root)

    [line] = [
        line
        for line in (root / ".okf/decisions/index.md").read_text().splitlines()
        if "(0002-use-a-queue.md)" in line
    ]
    assert "(superseded by ADR 0003)" in line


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
        result = _supersede(root, old, new)
        assert result.exit_code == 1, (old, new, result.output)
        assert "refused:" in result.stderr, (old, new)

    assert {p: p.read_text() for p in (root / ".okf").rglob("*.md")} == snapshot


def test_supersede_then_fix_superseded_marker_unchanged(tmp_path: Path) -> None:
    """kmctl check --fix after a supersede leaves the index, marker included, as supersede wrote it."""
    root = _repo(tmp_path)
    index = root / ".okf/decisions/index.md"
    index.write_text(
        index.read_text().replace("Use a stream.", "Use a stream. (amended: hand note)")
    )
    assert _supersede(root).exit_code == 0
    written = index.read_text()

    result = _invoke("check", "--fix", "--path", str(root))

    assert result.exit_code == 0, result.output
    assert index.read_text() == written
    [line] = [line for line in written.splitlines() if "(0002-use-a-queue.md)" in line]
    assert line.endswith(": Use a queue. (superseded by ADR 0003)")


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
    assert (
        _invoke(
            "new",
            "decision",
            "Use a log",
            "--description",
            "Use a log.",
            "--path",
            str(root),
        ).exit_code
        == 0
    )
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


def test_supersedes_section_old_record_gets_a_dated_corrections_line(
    tmp_path: Path,
) -> None:
    """The old record's existing ## Corrections gets the dated line at its end; its body stays."""
    root = _repo(tmp_path)
    old = root / OLD
    old.write_text(old.read_text() + "\n## Corrections\n\n- 2026-11-29: a fact.\n")
    body = old.read_text().split("\n---\n", 1)[1]

    supersede(root, "2", "3", "a reason", now=NOW)

    text = old.read_text()
    assert text.split("\n---\n", 1)[1] == body + (
        "- 2026-11-30: superseded by [ADR 0003](0003-use-a-stream.md).\n"
    )
    assert front_matter(old)["status"] == "deprecated"


def test_supersedes_section_index_marker_reads_the_new_line(tmp_path: Path) -> None:
    """The index marker comes from the dated line alone, and from an older record's Superseded by line."""
    root = _repo(tmp_path)
    supersede(root, "2", "3", "a reason", now=NOW)
    legacy = root / ".okf/decisions/0001-keep-project-knowledge-in-an-okf-bundle.md"
    legacy.write_text(
        legacy.read_text().replace("status: stable", "status: deprecated")
        + "\n## Correction, 2026-01-01\n\nSuperseded by [ADR 0003](0003-use-a-stream.md).\n"
    )

    assert _invoke("check", "--fix", "--path", str(root)).exit_code in (0, 1)

    index = (root / ".okf/decisions/index.md").read_text()
    for name in ("0001-", "0002-"):
        [line] = [x for x in index.splitlines() if f"({name}" in x]
        assert line.endswith("(superseded by ADR 0003)"), line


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
    assert old.endswith(
        "\n## Corrections\n\n- 2026-11-30: the draft check is superseded by "
        "[ADR 0003](0003-use-a-stream.md).\n"
    )
    assert "- 2026-11-30: superseded by" not in old
    assert "superseded by ADR" not in _index_line(root, "0002-")
    assert _invoke("check", "--path", str(root)).exit_code == 0


def test_supersedes_section_part_accepts_a_deprecated_record(tmp_path: Path) -> None:
    """ADR 0072's case: a part of a record another one already deprecated; its status and marker stay."""
    root = _repo(tmp_path)
    assert (
        _invoke(
            "new",
            "decision",
            "Use a log",
            "--description",
            "Use a log.",
            "--path",
            str(root),
        ).exit_code
        == 0
    )
    supersede(root, "2", "3", "a stream keeps order", now=NOW)
    before = (root / OLD).read_text()

    supersede(root, "2", "4", "a log keeps more", part="draft check", now=NOW)

    after = (root / OLD).read_text()
    assert front_matter(root / OLD)["status"] == "deprecated"
    assert after == before + (
        "- 2026-11-30: the draft check is superseded by [ADR 0004](0004-use-a-log.md).\n"
    )
    assert _index_line(root, "0002-").endswith("(superseded by ADR 0003)")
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
