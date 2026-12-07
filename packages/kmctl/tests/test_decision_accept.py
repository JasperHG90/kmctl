"""kmctl accept: status stable and a verified entry naming the person, through one library function (ADR 0068)."""

import json
import os
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest
from helpers import HAND_LOG, fill, okf_validate
from typer.testing import CliRunner, Result

from kmctl import app
from kmctl.accept import accept, accepted_text, unfilled
from kmctl.concepts import ConceptError, new_concept
from kmctl.okf import front_matter

DRAFT = ".okf/decisions/0002-use-a-queue.md"
NOW = datetime(2026, 11, 30, 12, 0, 0, 500, tzinfo=UTC)
#: The ``verified`` lines accept adds for human:ada at NOW, to the UTC second.
ENTRY = "verified:\n  - by: human:ada\n    at: 2026-11-30T12:00:00Z"


def _invoke(*args: str, env: dict[str, str] | None = None) -> Result:
    return CliRunner(env=env).invoke(app, list(args))


def _repo(root: Path) -> Path:
    """A git repository with init's decision 0001, accepted, and a filled draft decision 0002."""
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    assert _invoke("init", "--path", str(root)).exit_code == 0
    accept(root, "1", "human:ada", NOW)
    new_concept(root, "decision", "Use a queue", "Use a queue.", draft=True)
    fill(root / DRAFT)
    return root


def _gh(tmp_path: Path, login: str | None) -> dict[str, str]:
    """An env whose PATH starts with a fake gh: ``gh api user`` prints ``login``, or fails when None."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    script = bin_dir / "gh"
    if login is None:
        script.write_text("#!/bin/sh\necho 'gh: not logged in' >&2\nexit 1\n")
    else:
        script.write_text(f"#!/bin/sh\necho {login}\n")
    script.chmod(0o755)
    return {"PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}


def _accept(root: Path, *extra: str, env: dict[str, str] | None = None) -> Result:
    return _invoke("accept", "2", "--path", str(root), *extra, env=env)


def _no_template_comments(body: str) -> str:
    """``body`` as ``new`` writes it, filled in, without each comment and the blank line before it."""
    return re.sub(r"\n\n<!--.*?-->(?=\n)", "", body, flags=re.DOTALL)


def test_accept_changes_the_status_line_adds_one_verified_entry_and_drops_html_comments(
    tmp_path: Path,
) -> None:
    root = _repo(tmp_path / "repo")
    before = (root / DRAFT).read_text()

    accepted = accept(root, "2", "human:ada", NOW)

    head, body = before.split("\n---\n", 1)
    expected = head.replace("status: draft", "status: stable") + "\n" + ENTRY
    assert (root / DRAFT).read_text() == (
        expected + "\n---\n" + _no_template_comments(body)
    )
    assert front_matter(root / DRAFT)["verified"] == [
        {"by": "human:ada", "at": datetime(2026, 11, 30, 12, 0, tzinfo=UTC)}
    ]
    assert (accepted.by, accepted.at) == ("human:ada", "2026-11-30T12:00:00Z")


def test_accept_leaves_a_record_check_and_strict_validation_pass(
    tmp_path: Path,
) -> None:
    root = _repo(tmp_path / "repo")

    accept(root, "2", "human:ada", NOW)

    check = _invoke("check", "--path", str(root), "--no-drafts")
    assert check.exit_code == 0, check.output
    assert okf_validate(root / ".okf").returncode == 0


def test_accept_appends_to_a_verified_list_the_draft_already_has(
    tmp_path: Path,
) -> None:
    root = _repo(tmp_path / "repo")
    path = root / DRAFT
    old = "verified:\n  - by: human:bo\n    at: 2026-01-01T00:00:00Z\n"
    path.write_text(
        path.read_text().replace("status: draft\n", f"status: draft\n{old}")
    )

    accept(root, "2", "human:ada", NOW)

    assert [e["by"] for e in front_matter(path)["verified"]] == [
        "human:bo",
        "human:ada",
    ]


def test_accept_no_log_write(tmp_path: Path) -> None:
    """Accepting a draft writes no log line and leaves a kept log as it was."""
    root = _repo(tmp_path / "repo")
    log = root / ".okf/log.md"
    log.write_bytes(HAND_LOG)

    accept(root, "2", "human:ada", NOW)

    assert log.read_bytes() == HAND_LOG


def test_accept_writes_no_log_when_there_is_none(tmp_path: Path) -> None:
    root = _repo(tmp_path / "repo")

    accept(root, "2", "human:ada", NOW)

    assert not (root / ".okf/log.md").exists()


@pytest.mark.parametrize("by", ["claude-opus/5.5", "ada", "human:"])
def test_accept_refuses_a_by_that_is_not_a_person(tmp_path: Path, by: str) -> None:
    root = _repo(tmp_path / "repo")
    before = (root / DRAFT).read_text()

    with pytest.raises(ConceptError, match="only a person accepts"):
        accept(root, "2", by, NOW)

    assert (root / DRAFT).read_text() == before


def test_accept_refuses_a_record_a_person_already_accepted(tmp_path: Path) -> None:
    root = _repo(tmp_path / "repo")
    accept(root, "2", "human:ada", NOW)
    before = (root / DRAFT).read_text()

    with pytest.raises(
        ConceptError,
        match="has status stable and a verified entry naming a person already",
    ):
        accept(root, "2", "human:ada", NOW)

    assert (root / DRAFT).read_text() == before


def test_cli_by_names_the_person(tmp_path: Path) -> None:
    root = _repo(tmp_path / "repo")

    result = _accept(root, "--by", "human:jasper", "--json")

    data = json.loads(result.stdout)
    assert {k: data[k] for k in ("id", "path", "by")} == {
        "id": "decisions/0002-use-a-queue",
        "path": DRAFT,
        "by": "human:jasper",
    }
    assert data["at"]
    assert front_matter(root / DRAFT)["verified"][0]["by"] == "human:jasper"


def test_cli_by_defaults_to_the_gh_login(tmp_path: Path) -> None:
    root = _repo(tmp_path / "repo")

    result = _accept(root, env=_gh(tmp_path, "octo-ada"))

    assert result.exit_code == 0, result.output
    assert "accepted decisions/0002-use-a-queue by human:octo-ada" in result.stdout
    assert "Next: kmctl check --no-drafts" in result.stdout
    assert front_matter(root / DRAFT)["status"] == "stable"
    assert front_matter(root / DRAFT)["verified"][0]["by"] == "human:octo-ada"


def test_cli_refuses_with_the_by_fix_when_gh_gives_no_login(tmp_path: Path) -> None:
    root = _repo(tmp_path / "repo")
    before = (root / DRAFT).read_text()

    result = _accept(root, env=_gh(tmp_path, None))

    assert result.exit_code == 1
    assert "gh api user gave no login" in result.stderr
    assert "give --by human:<id>" in result.stderr
    assert (root / DRAFT).read_text() == before


def test_cli_refuses_an_agent_as_the_person(tmp_path: Path) -> None:
    root = _repo(tmp_path / "repo")

    result = _accept(root, "--by", "claude-opus/5.5")

    assert result.exit_code == 1
    assert "only a person accepts" in result.stderr
    assert front_matter(root / DRAFT)["status"] == "draft"


def test_cli_refuses_a_missing_record(tmp_path: Path) -> None:
    root = _repo(tmp_path / "repo")

    result = _invoke("accept", "9", "--by", "human:ada", "--path", str(root))

    assert result.exit_code == 1
    assert "no decision 0009" in result.stderr


def test_check_no_drafts_fails_until_the_draft_is_accepted(tmp_path: Path) -> None:
    root = _repo(tmp_path / "repo")

    plain = _invoke("check", "--path", str(root))
    strict = _invoke("check", "--path", str(root), "--no-drafts", "--json")
    _accept(root, "--by", "human:ada")
    after = _invoke("check", "--path", str(root), "--no-drafts")

    assert plain.exit_code == 0, plain.output
    assert strict.exit_code == 1
    [finding] = [f for f in json.loads(strict.stdout) if f["check"] == "draft"]
    assert finding["file"] == DRAFT
    assert finding["level"] == "error"
    assert "kmctl accept 2" in finding["message"]
    assert after.exit_code == 0, after.output


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_accepted_text_equals_the_bytes_accept_writes(
    tmp_path: Path, newline: str
) -> None:
    """The returned text is byte for byte what accept writes, for LF and CRLF records."""
    root = _repo(tmp_path / "repo")
    path = root / DRAFT
    path.write_bytes(path.read_bytes().replace(b"\n", newline.encode()))
    raw = path.read_bytes()

    text = accepted_text(raw.decode("utf-8"), "human:ada", NOW)

    assert path.read_bytes() == raw, "accepted_text writes nothing"
    accept(root, "2", "human:ada", NOW)
    assert text.encode("utf-8") == path.read_bytes()
    stripped = _no_template_comments(raw.decode("utf-8").replace(newline, "\n"))
    assert text.count(newline) == stripped.count("\n") + 3


def test_accepted_text_refuses_what_accept_refuses(tmp_path: Path) -> None:
    root = _repo(tmp_path / "repo")
    raw = (root / DRAFT).read_text()

    with pytest.raises(ConceptError, match="only a person accepts"):
        accepted_text(raw, "claude-opus/5.5", NOW)
    stable = accepted_text(raw, "human:ada", NOW)
    with pytest.raises(
        ConceptError,
        match="has status stable and a verified entry naming a person already",
    ):
        accepted_text(stable, "human:ada", NOW)


def test_cli_accept_writes_the_bytes_the_library_writes(tmp_path: Path) -> None:
    """kmctl accept N writes what kmctl decision accept N wrote: accepted_text at the time it reports."""
    root = _repo(tmp_path / "repo")
    raw = (root / DRAFT).read_text()

    result = _accept(root, "--by", "human:ada", "--json")

    assert result.exit_code == 0, result.output
    at = datetime.fromisoformat(json.loads(result.stdout)["at"])
    assert (root / DRAFT).read_text() == accepted_text(raw, "human:ada", at)


# unfilled: no route accepts a record with an empty section or a TODO ---------


def _template(root: Path) -> Path:
    """Draft 0002 as ``new`` writes it, its sections empty."""
    path = root / DRAFT
    new_concept(root, "decision", "Use a queue", "Use a queue.", draft=True)
    return path


def test_unfilled_names_each_empty_section_of_the_template(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    assert _invoke("init", "--path", str(tmp_path)).exit_code == 0
    text = _template(tmp_path).read_text()

    assert unfilled(text) == [
        "## Context is empty",
        "### Who this affects is empty",
        "## Decision is empty",
        "### What becomes easier is empty",
        "### What becomes harder is empty",
        "### Risks we accept is empty",
        "## Revisit when is empty",
    ]


def test_unfilled_template_judges_consequences_by_its_subsections(
    tmp_path: Path,
) -> None:
    """An empty Consequences subsection or Revisit when is named; with each filled, nothing is, and the record is accepted."""
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    assert _invoke("init", "--path", str(tmp_path)).exit_code == 0
    path = _template(tmp_path)
    text = (
        path.read_text()
        .replace("## Context\n", "## Context\n\nJobs pile up.\n")
        .replace("### Who this affects\n", "### Who this affects\n\nThe ops team.\n")
        .replace("## Decision\n", "## Decision\n\nWe chose a queue.\n")
        .replace("### What becomes easier\n", "### What becomes easier\n\n- Retries.\n")
        .replace("### What becomes harder\n", "### What becomes harder\n\n- Ops.\n")
    )

    assert unfilled(text) == [
        "### Risks we accept is empty",
        "## Revisit when is empty",
    ]
    done = text.replace(
        "### Risks we accept\n", "### Risks we accept\n\n- Loss.\n"
    ).replace("## Revisit when\n", "## Revisit when\n\n- Load drops.\n")
    assert unfilled(done) == []
    path.write_text(done)
    accept(tmp_path, "2", "human:ada", NOW)
    assert "status: stable" in path.read_text()


def test_unfilled_names_each_todo_tbd_and_fixme_line(tmp_path: Path) -> None:
    root = _repo(tmp_path / "repo")
    path = root / DRAFT
    text = path.read_text().replace(
        "## Consequences\n", "## Consequences\n\n- TODO: say who.\n- TBD and FIXME.\n"
    )
    number = text.split("\n").index("- TODO: say who.") + 1

    assert unfilled(text) == [
        f"line {number} holds TODO: - TODO: say who.",
        f"line {number + 1} holds FIXME, TBD: - TBD and FIXME.",
    ]


@pytest.mark.parametrize(
    "extra",
    [
        "Run `kmaudit todo` to list them.",
        "The todo verb lists open items.",
        "Run `kmaudit\nTODO` across two lines.",
        "```\nTODO = 1\n```",
        "~~~~\n``` TODO\nTODO\n~~~~",
        "<!-- a comment -->",
        "TODOS and MYTODO are other words.",
    ],
)
def test_unfilled_skips_lowercase_todo_and_todo_in_code(
    tmp_path: Path, extra: str
) -> None:
    root = _repo(tmp_path / "repo")
    text = (
        (root / DRAFT)
        .read_text()
        .replace("## Consequences\n", f"## Consequences\n\n{extra}\n")
    )

    assert unfilled(text) == []


def test_unfilled_skips_a_missing_section_but_not_a_code_only_one(
    tmp_path: Path,
) -> None:
    root = _repo(tmp_path / "repo")
    text = (root / DRAFT).read_text()
    head, _ = text.split("## Consequences", 1)
    code = text.replace("- Workers read from the queue.", "```\nlog()\n```")

    assert unfilled(head) == []
    assert unfilled(code) == []


def test_unfilled_ignores_a_todo_in_the_front_matter(tmp_path: Path) -> None:
    root = _repo(tmp_path / "repo")
    text = (root / DRAFT).read_text().replace("tags: [", "tags: [TODO, ", 1)

    assert unfilled(text) == []


def test_accept_refuses_an_unfilled_record_naming_what_is_missing(
    tmp_path: Path,
) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    assert _invoke("init", "--path", str(tmp_path)).exit_code == 0
    path = _template(tmp_path)
    path.write_text(
        path.read_text().replace("## Decision\n", "## Decision\n\nWe chose TODO.\n")
    )
    before = path.read_text()

    with pytest.raises(ConceptError) as caught:
        accept(tmp_path, "2", "human:ada", NOW)
    with pytest.raises(ConceptError, match="not filled in"):
        accepted_text(before, "human:ada", NOW)

    message = str(caught.value)
    assert "## Context is empty" in message
    assert "### Risks we accept is empty" in message
    assert "## Revisit when is empty" in message
    assert "## Decision is empty" not in message
    assert "holds TODO: We chose TODO." in message
    assert path.read_text() == before


def test_cli_accept_refuses_a_todo_and_writes_nothing(tmp_path: Path) -> None:
    root = _repo(tmp_path / "repo")
    path = root / DRAFT
    path.write_text(path.read_text().replace("restarts.", "restarts. FIXME"))
    before = path.read_text()

    result = _accept(root, "--by", "human:ada")

    assert result.exit_code == 1
    assert "holds FIXME" in result.stderr
    assert path.read_text() == before


def test_accept_takes_a_filled_record_with_a_todo_in_code(tmp_path: Path) -> None:
    root = _repo(tmp_path / "repo")
    path = root / DRAFT
    path.write_text(
        path.read_text().replace("restarts.", "restarts; see `kmaudit TODO`.")
    )

    assert _accept(root, "--by", "human:ada").exit_code == 0
    assert front_matter(path)["status"] == "stable"


# HTML comments: a written record holds none outside code -------------------


def test_accept_removes_every_html_comment_new_wrote(tmp_path: Path) -> None:
    """The record new wrote, filled and accepted, holds no comment, no doubled blank line and one final newline."""
    root = _repo(tmp_path / "repo")
    path = root / DRAFT
    assert path.read_text().count("<!--") == 10

    assert _accept(root, "--by", "human:ada").exit_code == 0

    text = path.read_text()
    assert "<!--" not in text and "-->" not in text
    assert "\n\n\n" not in text
    assert text.endswith("\n") and not text.endswith("\n\n")
    assert unfilled(text) == []


def test_accept_html_comment_inside_code_stays(tmp_path: Path) -> None:
    """A comment in a code span or a fenced block is text the author wrote, so accept keeps it."""
    root = _repo(tmp_path / "repo")
    path = root / DRAFT
    span = "Init writes `<!-- kmctl:start -->` to CLAUDE.md."
    fence = "```html\n<!-- kept -->\n```"
    path.write_text(
        path.read_text().replace("restarts.\n", f"restarts.\n\n{span}\n\n{fence}\n", 1)
    )

    accept(root, "2", "human:ada", NOW)

    text = path.read_text()
    assert span in text and fence in text
    assert text.count("<!--") == 2


def test_accept_html_comment_inside_a_line_is_cut_and_the_line_kept(
    tmp_path: Path,
) -> None:
    root = _repo(tmp_path / "repo")
    path = root / DRAFT
    path.write_text(
        path.read_text().replace(
            "Jobs pile up when", "Jobs pile up <!-- at night? --> when", 1
        )
    )

    accept(root, "2", "human:ada", NOW)

    assert "Jobs pile up when the worker restarts." in path.read_text()


@pytest.mark.parametrize(
    ("line", "kept"),
    [
        ("<!-- why --> Jobs pile up.", "Jobs pile up."),
        ("Jobs pile up. <!-- why -->", "Jobs pile up."),
        ("Jobs <!-- why --> pile up.", "Jobs pile up."),
    ],
)
def test_accept_html_comment_inside_a_line_takes_one_space_with_it(
    tmp_path: Path, line: str, kept: str
) -> None:
    root = _repo(tmp_path / "repo")
    path = root / DRAFT
    path.write_text(
        path.read_text().replace("restarts.\n", f"restarts.\n\n{line}\n", 1)
    )

    accept(root, "2", "human:ada", NOW)

    assert f"\n{kept}\n" in path.read_text()


def test_accept_html_comment_removal_keeps_crlf_line_endings(tmp_path: Path) -> None:
    root = _repo(tmp_path / "repo")
    path = root / DRAFT
    raw = path.read_text().replace("\n", "\r\n")

    text = accepted_text(raw, "human:ada", NOW)

    assert "<!--" not in text
    assert "\n" not in text.replace("\r\n", "")


# An unaccepted record: not a draft, and no verified entry naming a person ----


def _unaccepted(root: Path, status: str, verified: str = "") -> Path:
    """Draft 0002 rewritten with ``status`` and the ``verified`` lines given, as an agent or a hand edit leaves it."""
    path = root / DRAFT
    path.write_text(
        path.read_text().replace("status: draft\n", f"status: {status}\n{verified}")
    )
    return path


@pytest.mark.parametrize("status", ["stable", "deprecated"])
def test_accept_unaccepted_record_keeps_its_status_and_adds_the_entry(
    tmp_path: Path, status: str
) -> None:
    """A stable or deprecated record with no human entry is accepted: one entry is added and its status stays."""
    root = _repo(tmp_path / "repo")
    path = _unaccepted(root, status)
    before = path.read_text()

    done = accept(root, "2", "human:ada", NOW)

    head, rest = before.split("\n---\n", 1)
    assert path.read_text() == (
        head + "\n" + ENTRY + "\n---\n" + _no_template_comments(rest)
    )
    assert done.status == status
    assert front_matter(path)["status"] == status


def test_accept_unaccepted_record_with_an_agent_entry_is_accepted(
    tmp_path: Path,
) -> None:
    """An entry that names no person, such as an agent's, does not count as accepted."""
    root = _repo(tmp_path / "repo")
    path = _unaccepted(
        root,
        "stable",
        "verified:\n  - by: agent:claude\n    at: 2026-01-01T00:00:00Z\n",
    )

    accept(root, "2", "human:ada", NOW)

    assert [e["by"] for e in front_matter(path)["verified"]] == [
        "agent:claude",
        "human:ada",
    ]


def test_accept_unaccepted_refuses_a_record_with_a_human_entry(
    tmp_path: Path,
) -> None:
    """A record with a human entry is accepted already; accepting it again writes nothing."""
    root = _repo(tmp_path / "repo")
    path = _unaccepted(
        root, "stable", "verified:\n  - by: human:bob\n    at: 2026-01-01T00:00:00Z\n"
    )
    before = path.read_text()

    with pytest.raises(ConceptError, match="naming a person already"):
        accept(root, "2", "human:ada", NOW)

    assert path.read_text() == before
