import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from helpers import DECISION_BAR, DECISION_LEAD, HAND_LOG, okf_validate
from typer.testing import CliRunner

from kmctl import app, plugin
from kmctl.scaffold import (
    FIRST_DECISION,
    MANIFESTO_LINE,
    SUMMARY_LINE,
    ScaffoldResult,
    scaffold,
)

ROOT = Path(__file__).resolve().parents[3]
BASE_FILES = (
    "docs/README.md",
    ".okf/index.md",
    ".okf/manifesto.md",
    ".okf/summary.md",
)
DECISION = ".okf/decisions/0001-keep-project-knowledge-in-an-okf-bundle.md"
FILES = (
    *BASE_FILES,
    "CLAUDE.md",
    ".gitattributes",
    ".okf/decisions/index.md",
    DECISION,
)
UNION = (
    ".okf/log.md merge=union\n.okf/index.md merge=union\n.okf/*/index.md merge=union\n"
)
START, END = "<!-- kmctl:start -->", "<!-- kmctl:end -->"


def _init(root: Path, *args: str):
    return CliRunner().invoke(app, ["init", "--path", str(root), *args])


def _snapshot(root: Path) -> dict[str, tuple[bytes, int]]:
    """Every file under ``root`` with its bytes and modification time."""
    return {
        p.relative_to(root).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns)
        for p in root.rglob("*")
        if p.is_file()
    }


def test_init_creates_docs_and_bundle(tmp_path: Path) -> None:
    result = _init(tmp_path)

    assert result.exit_code == 0, result.output
    for f in FILES:
        assert (tmp_path / f).is_file(), f
        assert f in result.stdout, f


def test_init_twice_changes_nothing(tmp_path: Path) -> None:
    _init(tmp_path)
    before = _snapshot(tmp_path)

    result = _init(tmp_path)

    assert result.exit_code == 0, result.output
    assert _snapshot(tmp_path) == before
    assert "created" not in result.stdout.lower()


def test_init_keeps_existing_files(tmp_path: Path) -> None:
    (tmp_path / "docs").mkdir()
    (tmp_path / ".okf").mkdir()
    (tmp_path / "docs" / "README.md").write_text("my docs\n")
    (tmp_path / ".okf" / "manifesto.md").write_text("my manifesto\n")

    _init(tmp_path)

    assert (tmp_path / "docs" / "README.md").read_text() == "my docs\n"
    assert (tmp_path / ".okf" / "manifesto.md").read_text() == "my manifesto\n"


@pytest.mark.parametrize("rel", [f for f in FILES if f != "CLAUDE.md"])
def test_init_keeps_each_edited_file(tmp_path: Path, rel: str) -> None:
    """A second init leaves a file the user edited byte for byte, and lists it as neither created nor updated.

    CLAUDE.md is left out: its kmctl block is the documented exception, and
    test_init_claude_md_appends_and_keeps_text covers the text around it.
    """
    _init(tmp_path)
    path = tmp_path / rel
    path.write_text(path.read_text() + "\nA line the user wrote.\n")
    before = _snapshot(tmp_path)

    result = _init(tmp_path, "--json")

    assert result.exit_code == 0, result.output
    assert _snapshot(tmp_path) == before
    report = json.loads(result.stdout)
    assert rel not in report["created"] + report["updated"]


def test_init_bundle_is_conformant(tmp_path: Path) -> None:
    _init(tmp_path)

    check = okf_validate(tmp_path / ".okf")

    assert check.returncode == 0, check.stdout + check.stderr


def test_init_creates_no_empty_folders(tmp_path: Path) -> None:
    _init(tmp_path)

    dirs = [p for p in tmp_path.rglob("*") if p.is_dir()]
    assert [p for p in dirs if not any(p.iterdir())] == []


def test_init_json_output(tmp_path: Path) -> None:
    first = json.loads(_init(tmp_path, "--json").stdout)
    second = json.loads(_init(tmp_path, "--json").stdout)

    assert sorted(first["created"]) == sorted(FILES)
    assert first["skipped"] == first["updated"] == []
    assert second["created"] == second["updated"] == []
    assert sorted(second["skipped"]) == sorted(
        [*BASE_FILES, "CLAUDE.md", ".gitattributes"]
    )


def test_init_refuses_missing_path(tmp_path: Path) -> None:
    missing = tmp_path / "typo"

    result = _init(missing)

    assert result.exit_code != 0
    assert not missing.exists()


def test_init_refuses_file_path(tmp_path: Path) -> None:
    target = tmp_path / "a-file"
    target.write_text("")

    result = _init(target)

    assert result.exit_code != 0
    assert result.exception is None or isinstance(result.exception, SystemExit)


def _partial_bundle(root: Path) -> str:
    (root / ".okf").mkdir()
    index = '---\nokf_version: "0.2"\n---\n\n# Bundle\n'
    (root / ".okf" / "index.md").write_text(index)
    (root / ".okf" / "log.md").write_bytes(HAND_LOG)
    return index


SUMMARY_ENTRY = f"- [Summary](summary.md): {SUMMARY_LINE}\n"
MANIFESTO_ENTRY = f"- [Manifesto](manifesto.md): {MANIFESTO_LINE}\n"


def test_init_links_new_pages_from_a_kept_index(tmp_path: Path) -> None:
    index = _partial_bundle(tmp_path)

    result = _init(tmp_path)

    assert result.exit_code == 0, result.output
    assert (tmp_path / ".okf" / "index.md").read_text() == (
        index
        + SUMMARY_ENTRY
        + MANIFESTO_ENTRY
        + "- [Decisions](decisions/index.md): the decisions.\n"
    )
    assert "warning" not in result.stderr
    assert "linked   .okf/manifesto.md from .okf/index.md" in result.stdout
    assert "linked   .okf/summary.md from .okf/index.md" in result.stdout
    check = CliRunner().invoke(app, ["check", "--path", str(tmp_path)])
    assert check.exit_code == 0, check.output


def test_init_json_lists_linked_pages_and_no_warnings(tmp_path: Path) -> None:
    _partial_bundle(tmp_path)

    data = json.loads(_init(tmp_path, "--json").stdout)

    assert data["warnings"] == []
    assert data["linked"] == [".okf/manifesto.md", ".okf/summary.md"]
    assert ".okf/index.md" in data["updated"]


def test_init_update_adds_the_summary_to_an_old_bundle(tmp_path: Path) -> None:
    """A bundle from before the summary: update writes it, links it, and check passes."""
    _init(tmp_path)
    okf = tmp_path / ".okf"
    fresh_index = (okf / "index.md").read_text()
    (okf / "summary.md").unlink()
    (okf / "index.md").write_text(fresh_index.replace(SUMMARY_ENTRY, ""))

    result = CliRunner().invoke(app, ["update", "--path", str(tmp_path)])

    assert result.exit_code == 0, result.output
    assert "warning" not in result.stderr
    assert (okf / "index.md").read_text() == fresh_index
    check = CliRunner().invoke(app, ["check", "--path", str(tmp_path)])
    assert check.exit_code == 0, check.output
    before = _snapshot(tmp_path)
    again = CliRunner().invoke(app, ["update", "--path", str(tmp_path)])
    assert again.exit_code == 0, again.output
    assert _snapshot(tmp_path) == before


@pytest.mark.parametrize(
    "setup",
    ["partial-bundle", "no-decisions", "old-bundle-no-summary", "set-up"],
)
def test_init_no_log_write(tmp_path: Path, setup: str) -> None:
    """init leaves a kept log as it was, whether it links new pages, writes the first decision, or has nothing to do."""
    okf = tmp_path / ".okf"
    if setup == "partial-bundle":
        _partial_bundle(tmp_path)
    elif setup == "no-decisions":
        _copy_bundle_without_decisions(tmp_path)
    else:
        _init(tmp_path)
        if setup == "old-bundle-no-summary":
            (okf / "summary.md").unlink()
            index = (okf / "index.md").read_text()
            (okf / "index.md").write_text(index.replace(SUMMARY_ENTRY, ""))
    (okf / "log.md").write_bytes(HAND_LOG)

    result = _init(tmp_path, "--json")

    assert result.exit_code == 0, result.output
    assert (okf / "log.md").read_bytes() == HAND_LOG
    assert "log.md" not in result.stdout


def test_init_leaves_a_kept_log_that_is_not_utf8_alone(tmp_path: Path) -> None:
    """A kept log.md that is not UTF-8 gets no warning: init never reads or writes it."""
    _init(tmp_path)
    okf = tmp_path / ".okf"
    fresh_index = (okf / "index.md").read_text()
    (okf / "summary.md").unlink()
    (okf / "index.md").write_text(fresh_index.replace(SUMMARY_ENTRY, ""))
    (okf / "log.md").write_bytes(b"\xff\xfe not utf-8\n")

    result = CliRunner().invoke(app, ["update", "--path", str(tmp_path)])

    assert result.exit_code == 0, result.output
    assert "linked   .okf/summary.md from .okf/index.md\n" in result.stdout
    assert "log.md" not in result.output
    assert (okf / "log.md").read_bytes() == b"\xff\xfe not utf-8\n"


def test_init_update_links_the_manifesto_after_a_wrapped_entry(tmp_path: Path) -> None:
    """A missing manifesto goes in after the summary's entry, even one wrapped over lines."""
    _init(tmp_path)
    okf = tmp_path / ".okf"
    (okf / "manifesto.md").unlink()
    head = '---\nokf_version: "0.2"\n---\n\n# Bundle\n\n'
    summary = (
        "- [Summary](summary.md): what the bundle knows,\n  wrapped onto two lines.\n"
    )
    rest = "- [Decisions](decisions/index.md): the decisions.\n"
    (okf / "index.md").write_text(head + summary + rest)

    result = _init(tmp_path)

    assert result.exit_code == 0, result.output
    assert (okf / "index.md").read_text() == head + summary + MANIFESTO_ENTRY + rest
    check = CliRunner().invoke(app, ["check", "--path", str(tmp_path)])
    assert check.exit_code == 0, check.output
    before = _snapshot(tmp_path)
    assert _init(tmp_path).exit_code == 0
    assert _snapshot(tmp_path) == before


def test_init_no_warning_when_kept_index_already_links_manifesto(
    tmp_path: Path,
) -> None:
    (tmp_path / ".okf").mkdir()
    index = (
        '---\nokf_version: "0.2"\n---\n\n- [Manifesto](manifesto.md): the design.\n'
        "- [Summary](summary.md): start here.\n"
    )
    (tmp_path / ".okf" / "index.md").write_text(index)
    (tmp_path / ".okf" / "log.md").write_text(
        "# Log\n\n- Wrote `manifesto` and `summary`.\n"
    )

    result = _init(tmp_path)

    assert result.exit_code == 0, result.output
    assert "warning" not in result.stderr


def test_init_warns_on_non_utf8_kept_index(tmp_path: Path) -> None:
    (tmp_path / ".okf").mkdir()
    (tmp_path / ".okf" / "index.md").write_bytes(
        b'---\nokf_version: "0.2"\n---\n\xe9\n'
    )

    result = _init(tmp_path)

    assert result.exit_code == 0, result.output
    assert result.exception is None
    assert "not UTF-8" in result.stderr


# Rules come with kmctl's APM package, not from init (apm-only-install r8)


def test_init_writes_no_rules(tmp_path: Path) -> None:
    """init writes nothing in .claude/; the knowledge rules come with the APM package."""
    result = _init(tmp_path, "--json")

    assert result.exit_code == 0, result.output
    report = json.loads(result.stdout)
    listed = report["created"] + report["updated"] + report["skipped"]
    assert [rel for rel in listed if rel.startswith(".claude/")] == []
    assert not (tmp_path / ".claude").exists()


def test_init_leaves_existing_rules(tmp_path: Path) -> None:
    """A rule already in .claude/rules/, even one named like kmctl's, is left alone."""
    rules = tmp_path / ".claude" / "rules"
    rules.mkdir(parents=True)
    for name in ("okf-bundle.md", "my-rule.md"):
        (rules / name).write_text("mine\n")
    before = _snapshot(rules)

    for _ in range(2):
        report = json.loads(_init(tmp_path, "--json").stdout)
        listed = report["created"] + report["updated"] + report["skipped"]
        assert [rel for rel in listed if rel.startswith(".claude/")] == []

    assert _snapshot(rules) == before


def test_init_block_states_the_decision_bar(tmp_path: Path) -> None:
    """The CLAUDE.md block's decision duty and table row carry the bar, and the old duty and next step are gone."""
    out = _init(tmp_path).stdout
    block = " ".join(_block((tmp_path / "CLAUDE.md").read_text()).split())
    first = " ".join((tmp_path / DECISION).read_text().split())

    assert DECISION_BAR in block
    assert "Record each choice as a decision" not in block
    assert "one record per choice" not in block
    assert "record each choice" not in out
    assert "Each choice gets a decision record" not in first
    assert "Each change that makes a choice also writes a decision record" not in first


def test_init_block_duty_one_writes_the_draft_unasked(tmp_path: Path) -> None:
    """Duty 1 of the CLAUDE.md block opens with the lead sentence, then the bar, and drops the old clause."""
    _init(tmp_path)
    block = " ".join(_block((tmp_path / "CLAUDE.md").read_text()).split())

    assert f"1. {DECISION_LEAD} {DECISION_BAR} Write it with the `new` tool" in block
    assert "Write one when you make such a choice" not in block
    assert block.count("without being asked") == 1


def test_init_next_line_installs_the_package_with_apm(tmp_path: Path) -> None:
    """init's Next: line starts with installing kmctl's package with APM, which brings the rules."""
    last = _init(tmp_path).stdout.strip().splitlines()[-1]

    assert last.startswith("Next: install kmctl's package with APM")
    assert "apm install" in last and "kmctl update" in last
    assert "plugin patch" not in last
    assert "knowledge rules" in last
    assert "plugin install" not in last


def test_init_help_says_rules_come_from_plugin_install() -> None:
    help_text = CliRunner().invoke(app, ["init", "--help"], terminal_width=80).stdout
    flat = " ".join(help_text.split())

    assert "It writes no rules" in flat
    assert "apm install" in flat and "kmctl update" in flat
    assert "plugin patch" not in flat


# The agent-file block (r2)


def _block(text: str) -> str:
    assert text.count(START) == text.count(END) == 1, text
    return text[text.index(START) : text.index(END) + len(END)]


def test_init_claude_md_written_when_missing(tmp_path: Path) -> None:
    _init(tmp_path)

    block = _block((tmp_path / "CLAUDE.md").read_text())
    for where in (
        "docs/",
        ".okf/manifesto.md",
        ".okf/decisions/",
        ".okf/architecture/",
    ):
        assert where in block, where
    assert "the `new` tool of kmctl's MCP server (kind `decision`" in block
    assert "kmctl new" not in block
    assert "Keep `.okf/architecture/` matching the code" in block
    assert "Run `kmctl check` before you finish" in block
    assert not (tmp_path / "AGENTS.md").exists()


def test_init_claude_md_appends_and_keeps_text(tmp_path: Path) -> None:
    mine = "# My project\n\nBuild with make.\n"
    (tmp_path / "CLAUDE.md").write_text(mine)
    (tmp_path / "AGENTS.md").write_text(mine)

    result = _init(tmp_path)

    for name in ("CLAUDE.md", "AGENTS.md"):
        text = (tmp_path / name).read_text()
        assert text.startswith(mine), name
        assert text.replace(_block(text), "").rstrip() == mine.rstrip(), name
        assert f"updated {name}" in result.stdout, name


def test_init_claude_md_replaces_only_the_block(tmp_path: Path) -> None:
    before, after = "# Top\n\n", "\n\n## Bottom\n\nKeep me.\n"
    old = f"{START}\nold routing\n{END}"
    (tmp_path / "AGENTS.md").write_text(before + old + after)

    _init(tmp_path)

    text = (tmp_path / "AGENTS.md").read_text()
    assert text.startswith(before) and text.endswith(after)
    assert "old routing" not in text
    assert ".okf/decisions/" in _block(text)
    assert (tmp_path / "CLAUDE.md").read_text() == "@AGENTS.md\n"


def test_init_claude_md_symlink_gets_one_block(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").write_text("# Agents\n")
    (tmp_path / "CLAUDE.md").symlink_to("AGENTS.md")

    _init(tmp_path)
    _init(tmp_path)

    assert (tmp_path / "CLAUDE.md").is_symlink()
    _block((tmp_path / "AGENTS.md").read_text())


def test_init_claude_md_second_run_adds_no_block(tmp_path: Path) -> None:
    (tmp_path / "CLAUDE.md").write_text("# Mine\n")
    _init(tmp_path)

    result = _init(tmp_path)

    _block((tmp_path / "CLAUDE.md").read_text())
    assert "kept    CLAUDE.md" in result.stdout


def test_init_claude_md_with_broken_markers_is_left_alone(tmp_path: Path) -> None:
    mine = f"# Mine\n\n{START}\nhalf a block\n"
    (tmp_path / "CLAUDE.md").write_text(mine)

    result = _init(tmp_path)

    assert result.exit_code == 0, result.output
    assert (tmp_path / "CLAUDE.md").read_text() == mine
    assert "CLAUDE.md has <!-- kmctl:start --> without" in result.stderr


# CLAUDE.md beside AGENTS.md imports it (init-claude-md-always r1)


def test_init_agents_only_adds_block_and_writes_import(tmp_path: Path) -> None:
    mine = "# Agents\n\nBuild with make.\n"
    (tmp_path / "AGENTS.md").write_text(mine)

    result = _init(tmp_path)

    assert result.exit_code == 0, result.output
    text = (tmp_path / "AGENTS.md").read_text()
    assert text.startswith(mine)
    assert text.replace(_block(text), "").rstrip() == mine.rstrip()
    assert (tmp_path / "CLAUDE.md").read_text() == "@AGENTS.md\n"
    assert "created CLAUDE.md" in result.stdout
    assert "updated AGENTS.md" in result.stdout


def test_init_agents_only_rule_leaves_empty_repo_with_block_in_claude_md(
    tmp_path: Path,
) -> None:
    _init(tmp_path)

    _block((tmp_path / "CLAUDE.md").read_text())
    assert not (tmp_path / "AGENTS.md").exists()


def test_init_agents_only_twice_changes_nothing(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").write_text("# Agents\n")
    _init(tmp_path)
    before = _snapshot(tmp_path)

    result = _init(tmp_path)

    assert result.exit_code == 0, result.output
    assert _snapshot(tmp_path) == before
    assert (tmp_path / "CLAUDE.md").read_text() == "@AGENTS.md\n"
    assert "kept    CLAUDE.md" in result.stdout


def test_init_agents_only_importing_claude_md_gets_no_block(tmp_path: Path) -> None:
    mine = "# Mine\n\n@AGENTS.md\n\nUse uv.\n"
    (tmp_path / "CLAUDE.md").write_text(mine)
    (tmp_path / "AGENTS.md").write_text("# Agents\n")

    _init(tmp_path)

    assert (tmp_path / "CLAUDE.md").read_text() == mine
    _block((tmp_path / "AGENTS.md").read_text())


# Symlinks that are dangling or leave the repository (init-claude-md-always r2)


def _repo_and_outside(tmp_path: Path) -> tuple[Path, Path]:
    repo, outside = tmp_path / "repo", tmp_path / "outside"
    repo.mkdir()
    outside.mkdir()
    return repo, outside


def test_init_unsafe_link_dangling_claude_md_is_left_alone(tmp_path: Path) -> None:
    (tmp_path / "CLAUDE.md").symlink_to("missing.md")

    result = _init(tmp_path)

    assert result.exit_code == 0, result.output
    assert (tmp_path / "CLAUDE.md").is_symlink()
    assert not (tmp_path / "missing.md").exists()
    assert not (tmp_path / "AGENTS.md").exists()
    assert "CLAUDE.md is a symlink to missing.md" in result.stderr


def test_init_unsafe_link_dangling_claude_md_beside_agents_md(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").write_text("# Agents\n")
    (tmp_path / "CLAUDE.md").symlink_to("missing.md")

    result = _init(tmp_path)

    assert (tmp_path / "CLAUDE.md").is_symlink()
    assert not (tmp_path / "missing.md").exists()
    _block((tmp_path / "AGENTS.md").read_text())
    assert "CLAUDE.md is a symlink to missing.md" in result.stderr


def test_init_unsafe_link_claude_md_outside_repo(tmp_path: Path) -> None:
    repo, outside = _repo_and_outside(tmp_path)
    (outside / "theirs.md").write_text("# Theirs\n")
    (repo / "CLAUDE.md").symlink_to(outside / "theirs.md")
    (repo / "AGENTS.md").symlink_to(outside / "gone.md")

    result = _init(repo)

    assert result.exit_code == 0, result.output
    assert (outside / "theirs.md").read_text() == "# Theirs\n"
    assert not (outside / "gone.md").exists()
    assert (repo / "CLAUDE.md").is_symlink() and (repo / "AGENTS.md").is_symlink()
    assert f"CLAUDE.md is a symlink to {outside / 'theirs.md'}" in result.stderr
    assert f"AGENTS.md is a symlink to {outside / 'gone.md'}" in result.stderr


def test_init_unsafe_link_agents_md_with_no_claude_md(tmp_path: Path) -> None:
    repo, outside = _repo_and_outside(tmp_path)
    (outside / "agents.md").write_text("# Theirs\n")
    (repo / "AGENTS.md").symlink_to(outside / "agents.md")

    result = _init(repo)

    assert result.exit_code == 0, result.output
    assert (outside / "agents.md").read_text() == "# Theirs\n"
    assert not (repo / "CLAUDE.md").exists()
    assert "AGENTS.md is a symlink to" in result.stderr
    assert "wrote no CLAUDE.md" in result.stderr
    assert "fix the link, then run kmctl init again" in result.stderr
    assert (repo / ".okf" / "manifesto.md").is_file()


def test_init_unsafe_link_dangling_agents_md_with_no_claude_md(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").symlink_to("missing.md")

    result = _init(tmp_path)

    assert not (tmp_path / "CLAUDE.md").exists()
    assert not (tmp_path / "missing.md").exists()
    assert "AGENTS.md is a symlink to missing.md" in result.stderr
    assert "wrote no CLAUDE.md" in result.stderr


def test_init_unsafe_link_importing_claude_md_beside_dangling_agents_md(
    tmp_path: Path,
) -> None:
    (tmp_path / "CLAUDE.md").write_text("@AGENTS.md\n")
    (tmp_path / "AGENTS.md").symlink_to("missing.md")

    result = _init(tmp_path)

    assert (tmp_path / "CLAUDE.md").read_text() == "@AGENTS.md\n"
    assert not (tmp_path / "missing.md").exists()
    assert "AGENTS.md is a symlink to missing.md" in result.stderr


def test_init_unsafe_link_rule_writes_through_in_repo_link_once(tmp_path: Path) -> None:
    real = tmp_path / "real"
    real.mkdir()
    (real / "docs").mkdir()
    (real / "docs" / "agents.md").write_text("# Agents\n")
    (real / "CLAUDE.md").symlink_to("docs/agents.md")
    (real / "AGENTS.md").symlink_to("CLAUDE.md")
    via = tmp_path / "via"
    via.symlink_to(real)

    result = _init(via)
    _init(via)

    assert result.exit_code == 0, result.output
    assert "symlink" not in result.stderr
    assert (real / "CLAUDE.md").is_symlink()
    _block((real / "docs" / "agents.md").read_text())


# This repository's record of the import rule (init-claude-md-always r4)


def test_init_agents_import_documented() -> None:
    adr = next((ROOT / ".okf" / "decisions").glob("0011-*.md")).read_text()
    corrections = adr.split("## Correction, 2026-10-15")[1:]
    assert any("@AGENTS.md" in c and "symlink" in c for c in corrections)

    help_text = CliRunner().invoke(app, ["init", "--help"], terminal_width=80).stdout
    assert "@AGENTS.md" in " ".join(help_text.split())
    for doc in (ScaffoldResult.__doc__, scaffold.__doc__):
        assert "@AGENTS.md" in " ".join((doc or "").split())
    reference = (ROOT / "docs" / "reference" / "commands.md").read_text()
    assert "@AGENTS.md" in reference
    log = (ROOT / ".okf" / "log.md").read_text()
    assert "@AGENTS.md" in log


# The first decision (r3)


def _sections(text: str) -> list[str]:
    return re.findall(r"^## (.+)$", text, re.MULTILINE)


def test_init_first_decision_in_a_fresh_repo(tmp_path: Path) -> None:
    result = _init(tmp_path)

    text = (tmp_path / DECISION).read_text()
    assert f'title: "ADR 0001: {FIRST_DECISION}"' in text
    assert _sections(text) == ["Context", "Decision", "Consequences"]
    decision = text.split("## Decision", 1)[1].split("## Consequences", 1)[0]
    for alternative in ("wiki", "README", "nothing"):
        assert alternative in decision, alternative
    index = (tmp_path / ".okf" / "decisions" / "index.md").read_text()
    assert "(0001-keep-project-knowledge-in-an-okf-bundle.md)" in index
    assert DECISION in result.stdout
    assert _invoke_check(tmp_path).exit_code == 0
    validate = okf_validate(tmp_path / ".okf")
    assert validate.returncode == 0, validate.stdout + validate.stderr


#: One "We chose X over Y because Z." sentence: no sentence ends inside it.
ONE_CHOICE = (
    r"We chose (?:(?![.?!]\s).)+ over (?:(?![.?!]\s).)+ because (?:(?![.?!]\s).)+\."
)


def test_init_first_decision_short_shape_passes_the_caps_in_a_fresh_git_repo(
    tmp_path: Path,
) -> None:
    """kmctl init in a fresh git repository writes a first decision that kmctl check passes with no decision-length finding."""
    _git(tmp_path, "init", "-q")
    assert _init(tmp_path).exit_code == 0

    result = CliRunner().invoke(app, ["check", "--path", str(tmp_path), "--json"])
    text = (tmp_path / DECISION).read_text()
    decision = text.split("## Decision", 1)[1].split("## Consequences", 1)[0]
    sentence, also = (" ".join(p.split()) for p in decision.strip().split("\n\n"))

    assert result.exit_code == 0, result.output
    assert [
        f for f in json.loads(result.stdout) if f["check"] == "decision-length"
    ] == []
    assert re.fullmatch(ONE_CHOICE, sentence), sentence
    assert also.startswith("Also rejected: ")
    assert "<!--" not in text


def test_init_first_decision_short_shape_in_the_tutorial() -> None:
    """The get-started tutorial's sample decision follows the shape: one We chose sentence, three sentences of context at most."""
    page = (ROOT / "docs" / "tutorials" / "get-started-with-kmctl.md").read_text()
    sample = page.split("### 5. Write the decision", 1)[1].split("### 6.", 1)[0]
    sections = dict(
        re.findall(
            r"^## (\w+)\n\n(.*?)(?=\n## |\n```)", sample, re.MULTILINE | re.DOTALL
        )
    )

    assert list(sections) == ["Context", "Decision", "Consequences"]
    assert len(re.findall(r"[.!?](?:\s|$)", sections["Context"])) <= 3
    first, *rest = sections["Decision"].strip().split("\n\n")
    assert re.fullmatch(ONE_CHOICE, " ".join(first.split())), first
    assert all(r.startswith("Also rejected: ") for r in rest)
    bullets = [
        line for line in sections["Consequences"].splitlines() if line.startswith("- ")
    ]
    assert 1 <= len(bullets) <= 3


def _invoke_check(root: Path):
    return CliRunner().invoke(app, ["check", "--path", str(root)])


def _copy_bundle_without_decisions(root: Path) -> None:
    """Copy this repository's .okf/ into ``root`` with no decision records left."""
    shutil.copytree(ROOT / ".okf", root / ".okf")
    decisions = root / ".okf" / "decisions"
    for record in decisions.glob("*.md"):
        if record.name != "index.md":
            record.unlink()
    (decisions / "index.md").write_text("# Decisions\n")


def test_init_first_decision_not_written_twice(tmp_path: Path) -> None:
    _copy_bundle_without_decisions(tmp_path)
    _init(tmp_path)
    decisions = tmp_path / ".okf" / "decisions"
    written = sorted(decisions.glob("*-keep-project-knowledge-in-an-okf-bundle.md"))
    assert len(written) == 1
    snapshot = {p.name: p.read_bytes() for p in decisions.iterdir()}

    _init(tmp_path)

    assert {p.name: p.read_bytes() for p in decisions.iterdir()} == snapshot


def test_init_first_decision_kept_when_records_exist(tmp_path: Path) -> None:
    _init(tmp_path)
    decisions = tmp_path / ".okf" / "decisions"
    record = decisions / "0001-keep-project-knowledge-in-an-okf-bundle.md"
    moved = decisions / "0003-keep-project-knowledge-in-an-okf-bundle.md"
    record.rename(moved)
    index = decisions / "index.md"
    index.write_text(index.read_text().replace("0001-", "0003-"))
    for n in ("0001", "0002"):
        CliRunner().invoke(
            app,
            [
                "new",
                "decision",
                f"Other {n}",
                "--description",
                "x.",
                "--path",
                str(tmp_path),
            ],
        )
    before = _snapshot(tmp_path)

    _init(tmp_path)

    assert _snapshot(tmp_path) == before


def test_init_writes_no_first_decision_over_other_records(tmp_path: Path) -> None:
    shutil.copytree(ROOT / ".okf", tmp_path / ".okf")
    okf = tmp_path / ".okf"
    assert not list(okf.glob("decisions/*-keep-project-knowledge-in-an-okf-bundle.md"))
    before = _snapshot(okf)

    result = _init(tmp_path, "--json")

    assert result.exit_code == 0, result.output
    assert _snapshot(okf) == before


def test_init_writes_first_decision_into_empty_decisions(tmp_path: Path) -> None:
    decisions = tmp_path / ".okf" / "decisions"
    decisions.mkdir(parents=True)
    (decisions / "index.md").write_text("# Decisions\n")

    _init(tmp_path)

    assert sorted(p.name for p in decisions.iterdir()) == [
        "0001-keep-project-knowledge-in-an-okf-bundle.md",
        "index.md",
    ]
    text = (tmp_path / DECISION).read_text()
    assert f'title: "ADR 0001: {FIRST_DECISION}"' in text


def test_init_counts_unparseable_record(tmp_path: Path) -> None:
    decisions = tmp_path / ".okf" / "decisions"
    decisions.mkdir(parents=True)
    (decisions / "index.md").write_text("# Decisions\n\n- [Old](0001-old.md): x.\n")
    (decisions / "0001-old.md").write_text("---\ntitle: [unclosed\n---\n\n# Old\n")

    result = _init(tmp_path)

    assert result.exit_code == 0, result.output
    assert sorted(p.name for p in decisions.iterdir()) == ["0001-old.md", "index.md"]


def test_init_counts_records_in_subfolders(tmp_path: Path) -> None:
    decisions = tmp_path / ".okf" / "decisions"
    (decisions / "old").mkdir(parents=True)
    (decisions / "index.md").write_text("# Decisions\n")
    (decisions / "old" / "index.md").write_text("# Old\n")
    (decisions / "old" / "0001-moved.md").write_text("---\ntitle: Moved\n---\n")

    result = _init(tmp_path)

    assert result.exit_code == 0, result.output
    assert not list(decisions.rglob("*-keep-project-knowledge-in-an-okf-bundle.md"))
    assert (decisions / "index.md").read_text() == "# Decisions\n"


# Next steps (r4)


def test_init_next_steps_in_order(tmp_path: Path) -> None:
    out = _init(tmp_path).stdout

    last = out.strip().splitlines()[-1]
    assert last.startswith("Next: ")
    steps = [
        last.find(s) for s in (".okf/manifesto.md", ".okf/architecture/", "new tool")
    ]
    assert -1 not in steps and steps == sorted(steps), last
    assert "operator" in last


# Twice (r5)


def test_init_twice_with_existing_agent_files_changes_nothing(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").write_text("# Agents\n")
    (tmp_path / "CLAUDE.md").symlink_to("AGENTS.md")
    _init(tmp_path)
    before = _snapshot(tmp_path)

    result = _init(tmp_path)

    assert result.exit_code == 0, result.output
    assert _snapshot(tmp_path) == before
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        ".gitattributes",
        ".okf",
        "AGENTS.md",
        "CLAUDE.md",
        "docs",
    ]


# This repository's record of the change (r8)


def test_decision_record_for_seeding(tmp_path: Path) -> None:
    decisions = ROOT / ".okf" / "decisions"
    adr2 = "0002-briefing-and-rules-injected-by-the-cli.md"
    adr3 = "0003-claude-code-plugin-first-depends-on-okf.md"
    found = [
        p
        for p in sorted(decisions.glob("[0-9][0-9][0-9][0-9]-*.md"))
        if ".claude/rules/" in (t := p.read_text())
        and "CLAUDE.md" in t
        and f"({adr2})" in t
        and f"({adr3})" in t
    ]
    assert found, "no decision records why init writes rule files and the block"
    correction = (decisions / adr2).read_text().split("## Correction", 2)
    assert any(f"({found[0].name})" in part for part in correction[1:])

    help_text = CliRunner().invoke(app, ["init", "--help"], terminal_width=80).stdout
    flat = " ".join(help_text.split())
    assert "kmctl block" in flat and "first decision" in flat
    assert "never changed." not in flat
    doc = " ".join((ScaffoldResult.__doc__ or "").split())
    assert "kmctl block" in doc and "first decision" in doc


def test_init_writes_no_log_on_an_empty_repository(tmp_path: Path) -> None:
    """A fresh init writes no .okf/log.md, still writes the first decision, and keeps the union merge lines."""
    result = _init(tmp_path)

    assert result.exit_code == 0, result.output
    assert not (tmp_path / ".okf" / "log.md").exists()
    assert "log.md" not in result.stdout
    assert (tmp_path / DECISION).is_file()
    assert "warning" not in result.stderr
    assert (tmp_path / ".gitattributes").read_text().endswith(UNION)


def test_init_reports_kept_files_it_changed_as_updated(tmp_path: Path) -> None:
    _copy_bundle_without_decisions(tmp_path)

    result = _init(tmp_path, "--json")
    data = json.loads(result.stdout)

    assert ".okf/decisions/index.md" in data["updated"]
    assert ".okf/decisions/index.md" not in data["skipped"]


def test_init_broken_marker_warning_says_what_is_wrong(tmp_path: Path) -> None:
    cases = {
        "end-only": (f"# Mine\n{END}\n", f"has {END} with no {START} before it"),
        "two-starts": (f"{START}\na\n{START}\nb\n{END}\n", "markers, not one of each"),
        "start-only": (f"# Mine\n{START}\n", f"has {START} without a {END} after it"),
    }
    for name, (text, expected) in cases.items():
        root = tmp_path / name
        root.mkdir()
        (root / "CLAUDE.md").write_text(text)

        result = _init(root)

        assert (root / "CLAUDE.md").read_text() == text, name
        assert expected in result.stderr, name


def test_init_human_output_names_why_each_file_was_updated(tmp_path: Path) -> None:
    _copy_bundle_without_decisions(tmp_path)
    (tmp_path / "CLAUDE.md").write_text("# Mine\n")

    out = _init(tmp_path).stdout

    assert "updated CLAUDE.md (kmctl block)" in out
    assert "updated .okf/decisions/index.md (first decision's entry)" in out
    assert "updated .okf/decisions/index.md (kmctl block)" not in out
    assert "updated .okf/log.md" not in out


def test_init_agents_only_folder_is_not_a_file(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").mkdir()

    result = _init(tmp_path)

    assert _block((tmp_path / "CLAUDE.md").read_text())
    assert "AGENTS.md is not a file" in result.stderr
    (tmp_path / "CLAUDE.md").write_text("@AGENTS.md\n")

    again = _init(tmp_path)

    assert _block((tmp_path / "CLAUDE.md").read_text()), (
        "an import of a folder loads nothing"
    )
    assert "AGENTS.md is not a file" in again.stderr


def test_init_block_names_freshness(tmp_path: Path) -> None:
    _init(tmp_path)

    block = _block((tmp_path / "CLAUDE.md").read_text())

    assert "name that code in `sources`" in block
    assert "the `review_due` tool lists the concept" in block
    assert "`stale_after`" in block
    assert "the `new` tool (kind `doc`) writes them" in block
    assert "--source" not in block and "kmctl review due" not in block


# consumer-surfaces r4: the block names each installed harness's rules folder (#23)

RULES_FOLDERS = {
    "claude": ".claude/rules/",
    "antigravity": ".agents/rules/",
}


def _installed_for(root: Path, *harnesses: str) -> None:
    """Write the apm.yml ``apm install`` reads, naming kmctl's package for ``harnesses``."""
    (root / "apm.yml").write_text(
        json.dumps(
            {
                "name": "repo",
                "version": "0.1.0",
                "dependencies": {"apm": [plugin.new_entry()]},
                "targets": list(harnesses),
            }
        )
    )


@pytest.mark.parametrize(
    "harnesses",
    [("antigravity",), ("claude",), ("claude", "antigravity")],
)
def test_update_block_names_the_rules_folder_of_each_installed_harness(
    tmp_path: Path, harnesses: tuple[str, ...]
) -> None:
    (tmp_path / "AGENTS.md").write_text("# Agents\n")
    _installed_for(tmp_path, *harnesses)

    result = CliRunner().invoke(app, ["update", "--path", str(tmp_path)])

    assert result.exit_code == 0, result.output
    block = _block((tmp_path / "AGENTS.md").read_text())
    for harness, folder in RULES_FOLDERS.items():
        assert (f"`{folder}`" in block) == (harness in harnesses), (harness, block)


def test_init_block_names_every_rules_folder_with_its_tool_when_none_is_found(
    tmp_path: Path,
) -> None:
    _init(tmp_path)

    block = _block((tmp_path / "CLAUDE.md").read_text())

    for folder, tool in zip(
        RULES_FOLDERS.values(), ("Claude Code", "Antigravity"), strict=True
    ):
        assert f"`{folder}` ({tool})" in block, block
    assert "rules/` (" in block and block.count("/rules/` (") == 2, block


@pytest.mark.parametrize("name", ["apm.yml", "apm.lock.yaml"])
def test_init_over_a_non_utf8_apm_file_still_writes_the_rules_folder_block(
    tmp_path: Path, name: str
) -> None:
    """An apm.yml or apm.lock.yaml that is not UTF-8 counts as no harness found, not a crash."""
    (tmp_path / name).write_bytes(b"\xff\xfe targets: [antigravity]\n")

    result = _init(tmp_path)

    assert result.exit_code == 0, result.output
    block = _block((tmp_path / "CLAUDE.md").read_text())
    assert all(f"`{folder}`" in block for folder in RULES_FOLDERS.values()), block


def test_init_writes_a_union_merge_for_the_log_and_indexes(tmp_path: Path) -> None:
    result = _init(tmp_path)

    text = (tmp_path / ".gitattributes").read_text()
    assert result.exit_code == 0, result.output
    assert text.startswith("# OKF bookkeeping:")
    assert text.endswith(UNION)
    assert "created .gitattributes" in result.stdout


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "-c",
            "user.email=a@example.com",
            "-c",
            "user.name=A",
            *args,
        ],
        capture_output=True,
        text=True,
        check=False,
    )


def test_two_branches_that_add_log_lines_merge_without_a_conflict(
    tmp_path: Path,
) -> None:
    """The point of the lines: a local merge keeps both branches' hand-written log lines (ADR 0051)."""
    _git(tmp_path, "init", "-q", "-b", "main")
    _init(tmp_path)
    log = tmp_path / ".okf/log.md"
    log.write_bytes(HAND_LOG + b"\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "init")
    for branch in ("a", "b"):
        _git(tmp_path, "checkout", "-qb", branch, "main")
        log.write_text(log.read_text() + f"- Added `practices/{branch}`.\n")
        _git(tmp_path, "commit", "-qam", branch)

    merged = _git(tmp_path, "merge", "-q", "--no-edit", "a")

    assert merged.returncode == 0, merged.stdout + merged.stderr
    assert log.read_text().endswith("- Added `practices/b`.\n- Added `practices/a`.\n")


def test_init_appends_the_lines_to_a_kept_gitattributes(tmp_path: Path) -> None:
    (tmp_path / ".gitattributes").write_text("*.png binary")

    result = _init(tmp_path, "--json")

    text = (tmp_path / ".gitattributes").read_text()
    assert text.startswith("*.png binary\n\n# OKF bookkeeping:")
    assert text.endswith(UNION)
    assert ".gitattributes" in json.loads(result.stdout)["updated"]


def test_init_says_why_it_updated_gitattributes(tmp_path: Path) -> None:
    (tmp_path / ".gitattributes").write_text("*.png binary\n")

    out = _init(tmp_path).stdout

    assert "updated .gitattributes (union merge for the OKF log and indexes)" in out


def test_init_keeps_a_merge_driver_the_user_chose(tmp_path: Path) -> None:
    mine = ".okf/log.md merge=mine\n.okf/index.md -merge\n"
    (tmp_path / ".gitattributes").write_text(mine)

    _init(tmp_path)

    assert (
        tmp_path / ".gitattributes"
    ).read_text() == mine + "\n.okf/*/index.md merge=union\n"


def test_init_keeps_crlf_line_endings_in_gitattributes(tmp_path: Path) -> None:
    (tmp_path / ".gitattributes").write_bytes(b"*.png binary\r\n")

    _init(tmp_path)

    raw = (tmp_path / ".gitattributes").read_bytes()
    assert raw.startswith(b"*.png binary\r\n\r\n# OKF bookkeeping:")
    assert b"\n" not in raw.replace(b"\r\n", b"")


def test_init_leaves_a_gitattributes_that_is_not_utf8_alone(tmp_path: Path) -> None:
    (tmp_path / ".gitattributes").write_bytes(b"\xff\xfe")

    result = _init(tmp_path)

    assert (tmp_path / ".gitattributes").read_bytes() == b"\xff\xfe"
    assert ".gitattributes is not a UTF-8 file" in result.stderr
    assert ".okf/log.md merge=union" in result.stderr


# kmctl-thin-cli: kmctl update tidies the install after apm install ------------------

APM_HOOKS = ".agents/hooks.json"
SESSION = {"type": "command", "command": "echo start", "timeout": 10}
OKF_STOP = {
    "type": "command",
    "command": 'bash ".agents/hooks/okf-skills/hooks/okf-stop-check.sh"',
    "timeout": 10,
}
OTHER_STOP = {"type": "command", "command": "echo stop", "timeout": 10}
#: An agent in the format the patch verb wrote for that harness, and APM's copy.
PATCHED_AGENT = (
    "---\nname: kmctl-auditor\ndescription: d\nmode: subagent\n---\n\nBody.\n"
)
APM_AGENT = "---\nname: kmctl-auditor\ndescription: d\ntools: Read\n---\n\nBody.\n"
#: The harness folder the patch verb wrote into before kmctl dropped that harness.
OC = ".opencode"


def _update(root: Path, *args: str):
    return CliRunner().invoke(app, ["update", "--path", str(root), *args])


def _write(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)


def _tree(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): p.read_text()
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def test_update_removes_apms_okf_stop_handler_and_nothing_else(tmp_path: Path) -> None:
    hooks = {
        "kmctl": {"SessionStart": [SESSION]},
        "okf": {"Stop": [OKF_STOP]},
        "theirs": {"Stop": [OTHER_STOP, OKF_STOP]},
    }
    _write(tmp_path, {APM_HOOKS: json.dumps(hooks)})
    assert _init(tmp_path).exit_code == 0
    before = _tree(tmp_path)

    result = _update(tmp_path)

    assert result.exit_code == 0, result.output
    assert f"removed {APM_HOOKS} (APM's okf Stop handler)" in result.stdout
    assert json.loads((tmp_path / APM_HOOKS).read_text()) == {
        "kmctl": {"SessionStart": [SESSION]},
        "theirs": {"Stop": [OTHER_STOP]},
    }
    after = _tree(tmp_path)
    assert {k for k in after if after[k] != before.get(k)} == {APM_HOOKS}
    assert _update(tmp_path).stdout.count("removed") == 0


def test_update_removes_what_the_patch_verb_left_and_nothing_else(
    tmp_path: Path,
) -> None:
    """.agents/plugins/kmctl/ and the files the patch verb wrote for the dropped harness go; APM's agents and other keys stay."""
    left = {
        ".agents/plugins/kmctl/plugin.json": "{}\n",
        ".agents/plugins/kmctl/agents/kmctl-auditor.md": PATCHED_AGENT,
        f"{OC}/plugins/kmctl.js": "export default {}\n",
        f"{OC}/rules/okf-bundle.md": "a rule\n",
        f"{OC}/rules/docs-layout.md": "a rule\n",
        f"{OC}/agents/kmctl-auditor.md": PATCHED_AGENT,
        f"{OC}/agents/bundle-weaver.md": APM_AGENT.replace(
            "kmctl-auditor", "bundle-weaver"
        ),
        f"{OC[1:]}.json": json.dumps(
            {"mcp": {"bundle": {}}, "instructions": [f"{OC}/rules/*.md", "mine.md"]}
        ),
    }
    kept = {
        ".agents/plugins/other/plugin.json": "{}\n",
        f"{OC}/rules/mine.md": "my rule\n",
        f"{OC}/plugins/mine.js": "export default {}\n",
    }
    _write(tmp_path, {**left, **kept})
    assert _init(tmp_path).exit_code == 0
    before = _tree(tmp_path)

    result = _update(tmp_path, "--json")

    assert result.exit_code == 0, result.output
    removed = json.loads(result.stdout)["removed"]
    assert removed == [
        ".agents/plugins/kmctl/",
        f"{OC}/plugins/kmctl.js",
        f"{OC}/rules/docs-layout.md",
        f"{OC}/rules/okf-bundle.md",
        f"{OC}/agents/kmctl-auditor.md",
        f"{OC[1:]}.json ({OC}/rules/*.md entry)",
    ]
    after = _tree(tmp_path)
    gone = {k for k in before if k not in after}
    assert gone == set(left) - {f"{OC}/agents/bundle-weaver.md", f"{OC[1:]}.json"}
    assert all(after[k] == v for k, v in kept.items())
    assert (
        after[f"{OC}/agents/bundle-weaver.md"] == left[f"{OC}/agents/bundle-weaver.md"]
    )
    assert json.loads(after[f"{OC[1:]}.json"]) == {
        "mcp": {"bundle": {}},
        "instructions": ["mine.md"],
    }
    assert {k for k in after if after[k] != before.get(k) and k in before} == {
        f"{OC[1:]}.json"
    }


def test_update_removes_an_empty_config_and_folders_the_patch_verb_left(
    tmp_path: Path,
) -> None:
    _write(
        tmp_path,
        {
            f"{OC}/plugins/kmctl.js": "x\n",
            f"{OC[1:]}.json": json.dumps({"instructions": [f"{OC}/rules/*.md"]}),
        },
    )

    assert _update(tmp_path).exit_code == 0

    assert not (tmp_path / OC).exists()
    assert not (tmp_path / f"{OC[1:]}.json").exists()


def test_update_json_is_inits_plus_removed(tmp_path: Path) -> None:
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    by_init = json.loads(_init(tmp_path / "a", "--json").stdout)
    by_update = json.loads(_update(tmp_path / "b", "--json").stdout)

    assert by_update.pop("removed") == []
    assert by_update == by_init


def test_update_help_names_the_tidy_step_and_when_it_goes() -> None:
    result = CliRunner().invoke(app, ["update", "--help"], terminal_width=200)
    flat = " ".join(result.stdout.replace("│", " ").split())

    assert result.exit_code == 0
    for words in (
        "Run it after apm install",
        "APM's okf Stop handler in .agents/hooks.json",
        "kmctl doctor reports it when it is back",
        (
            "This step goes when APM writes agy hook paths relative to .agents/, "
            "or okf ships hooks in agy's format"
        ),
        ".agents/plugins/kmctl/",
        "An agent APM wrote is kept",
    ):
        assert words in flat, words


def test_update_next_line_says_start_a_session_then_doctor(tmp_path: Path) -> None:
    """update runs after apm install, so its Next: line does not say to install the package again."""
    (tmp_path / "AGENTS.md").write_text("# Agents\n")

    last = _update(tmp_path).stdout.strip().splitlines()[-1]

    assert last == "Next: start a new agent session, then kmctl doctor"
    assert _update(tmp_path).stdout.strip().splitlines()[-1] == (
        "Nothing to do: every file already exists."
    )
