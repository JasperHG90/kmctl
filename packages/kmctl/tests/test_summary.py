"""The bundle summary, .okf/summary.md: its kind and word limit (ADR 0027), and no ack or freshness check (ADR 0069)."""

import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path

import pytest
from conftest import okf_validate
from test_action import _kmctl_bin
from test_action import _run as _run_action
from typer.testing import CliRunner, Result

from kmctl import app
from kmctl.kinds import SUMMARY_SECTIONS
from kmctl.okf import field, front_matter
from kmctl.scaffold import BLOCK, SUMMARY_LINE, SUMMARY_PROMPTS

ROOT = Path(__file__).resolve().parents[3]
SUMMARY = ".okf/summary.md"
#: The summary's sections, by what a reader needs rather than by concept folder.
FOUR_SECTIONS = [
    "The project",
    "How it works",
    "What it has settled",
    "Where it stands",
]
#: A prompt that asks for a link or an entry per concept, as the old ones did.
LINK_EACH = re.compile(r"\b(link|list)\w*\s+each\b", re.IGNORECASE)
#: Where the guidance on writing the summary lives, besides the AGENTS.md block.
GUIDANCE = (
    ".claude/rules/okf-bundle.md",
    "packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md",
    "packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md",
    "docs/reference/commands.md",
)


def _invoke(*args: str) -> Result:
    return CliRunner().invoke(app, list(args))


def _git(root: Path, *args: str) -> None:
    """Run git in ``root`` with a fixed author, failing the test on error."""
    env = os.environ | {
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.com",
    }
    subprocess.run(["git", *args], cwd=root, env=env, check=True, capture_output=True)


def _commit(root: Path, message: str = "c") -> None:
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", message)


def _init(root: Path, git: bool = True) -> Path:
    """A repository set up by kmctl init; with ``git``, a git repository with it committed."""
    if git:
        _git(root, "init", "-q", "-b", "main")
    result = _invoke("init", "--path", str(root))
    assert result.exit_code == 0, result.output
    if git:
        _commit(root, "init")
    return root


def _new(root: Path, kind: str, title: str) -> str:
    """Add a concept with kmctl new; returns its id."""
    result = _invoke(
        "new", kind, title, "--description", "One.", "--path", str(root), "--json"
    )
    assert result.exit_code == 0, result.output
    return json.loads(result.stdout)["id"]


def _due(root: Path) -> dict[str, list[str]]:
    result = _invoke("review", "due", "--path", str(root), "--json")
    assert result.exit_code == 0, result.output
    return {d["id"]: d["reasons"] for d in json.loads(result.stdout)["due"]}


def _append(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(text)


def _body(words: int) -> str:
    return "# Summary\n\n" + " ".join(["word"] * (words - 2)) + "\n"


def _set_body(root: Path, body: str) -> None:
    path = root / SUMMARY
    text = path.read_text(encoding="utf-8")
    end = text.index("\n---", 4) + len("\n---\n")
    path.write_text(text[:end] + "\n" + body, encoding="utf-8")


def _write_checked(root: Path, against: list[str]) -> None:
    """Give the summary the ``checked`` block kmctl wrote before ADR 0048."""
    path = root / SUMMARY
    block = "checked:\n  at: 2026-10-19T10:00:00Z\n  against:\n"
    block += "".join(f"    - {cid}\n" for cid in against)
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("\n---\n", f"\n{block}---\n", 1), encoding="utf-8")


# r1: the kind and init ---------------------------------------------------------


def test_init_writes_the_summary_sections(tmp_path: Path) -> None:
    _init(tmp_path, git=False)
    path = tmp_path / SUMMARY
    text = path.read_text(encoding="utf-8")
    headings = [line[3:] for line in text.splitlines() if line.startswith("## ")]
    index = (tmp_path / ".okf/index.md").read_text(encoding="utf-8")

    assert field(front_matter(path), "type") == "summary"
    assert headings == SUMMARY_SECTIONS == FOUR_SECTIONS
    for heading in SUMMARY_SECTIONS:
        after = text.split(f"## {heading}\n\n", 1)[1].split("\n", 1)[0]
        assert after and not after.startswith("#"), heading
        assert after == SUMMARY_PROMPTS[heading]
        assert not LINK_EACH.search(after), after
    assert "evidence" in SUMMARY_PROMPTS["What it has settled"]
    assert "never one bullet per decision" in SUMMARY_PROMPTS["What it has settled"]
    assert "theme by theme" not in text
    assert "](summary.md)" in index
    check = okf_validate(tmp_path / ".okf")
    assert check.returncode == 0, check.stdout + check.stderr
    assert _invoke("check", "--path", str(tmp_path)).exit_code == 0


def test_init_summary_kind_has_a_schema_with_its_sections(tmp_path: Path) -> None:
    result = _invoke("schema", "summary")

    assert result.exit_code == 0, result.output
    schema = json.loads(result.stdout)
    assert schema["properties"]["type"]["const"] == "summary"
    assert set(schema["properties"]) == {
        "type",
        "title",
        "description",
        "tags",
        "generated",
        "checked",
    }
    assert schema["x-kmctl-sections"] == SUMMARY_SECTIONS == FOUR_SECTIONS
    assert set(schema["properties"]["checked"]["properties"]) == {"at", "against"}


def test_init_summary_is_not_a_kmctl_new_kind(tmp_path: Path) -> None:
    _init(tmp_path, git=False)

    result = _invoke(
        "new", "summary", "Another", "--description", "One.", "--path", str(tmp_path)
    )
    help_text = _invoke("new", "--help").stdout

    assert result.exit_code != 0
    assert "summary" not in help_text.lower()
    assert not list((tmp_path / ".okf").glob("**/another*"))


# r2: the word limit ------------------------------------------------------------


@pytest.mark.parametrize(("words", "warns"), [(500, False), (501, True)])
def test_word_limit_warns(tmp_path: Path, words: int, warns: bool) -> None:
    _init(tmp_path, git=False)
    _set_body(tmp_path, _body(words))

    result = _invoke("check", "--path", str(tmp_path), "--json")
    findings = [f for f in json.loads(result.stdout) if f["check"] == "summary"]

    assert result.exit_code == 0, result.stdout
    if warns:
        [finding] = findings
        assert finding["level"] == "warning"
        assert finding["file"] == SUMMARY
        assert "501 words" in finding["message"]
        assert "500" in finding["message"].replace("501", "")
    else:
        assert findings == []


@pytest.mark.parametrize(("words", "fails"), [(500, False), (501, True)])
def test_word_limit_fails_with_strict(tmp_path: Path, words: int, fails: bool) -> None:
    _init(tmp_path, git=False)
    _set_body(tmp_path, _body(words))

    result = _invoke("check", "--path", str(tmp_path), "--strict")

    assert (result.exit_code == 1) is fails, result.stdout
    if fails:
        assert "(failing: --strict)" in result.stdout


def test_word_limit_ignores_front_matter(tmp_path: Path) -> None:
    _init(tmp_path, git=False)
    _set_body(tmp_path, _body(500))
    path = tmp_path / SUMMARY
    text = path.read_text(encoding="utf-8")
    long = " ".join(["tag"] * 50)
    path.write_text(text.replace("tags: [summary]", f"tags: [summary]\n# {long}"))

    assert _invoke("check", "--path", str(tmp_path)).exit_code == 0


def test_word_limit_links_are_checked(tmp_path: Path) -> None:
    _init(tmp_path, git=False)
    _set_body(tmp_path, "# Summary\n\nSee [the code](../src/missing.py).\n")

    result = _invoke("check", "--path", str(tmp_path), "--json")

    assert result.exit_code == 1
    assert any(
        f["check"] == "link" and f["file"] == SUMMARY for f in json.loads(result.stdout)
    )


def test_review_due_lists_the_summary_like_any_page(tmp_path: Path) -> None:
    """ADR 0067: review due lists the summary for stale_after, never for concepts changed."""
    root = _init(tmp_path)
    path = root / SUMMARY
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "tags: [summary]", "tags: [summary]\nstale_after: 2020-01-01T00:00:00Z"
        ),
        encoding="utf-8",
    )
    _commit(root)
    _new(root, "decision", "Use a queue")
    _commit(root)

    assert _due(root) == {"summary": ["stale_after passed"]}


def test_ci_action_lists_what_the_pull_request_made_due(tmp_path: Path) -> None:
    """ADR 0055: on a pull request the job summary first lists the pages it made due."""
    root = tmp_path / "repo"
    root.mkdir()
    _init(root)
    for name in ("old.py", "new.py"):
        (root / name).write_text("x = 1\n")
    old = _new_with_source(root, "Use a queue", "old.py")
    _commit(root)
    (root / "old.py").write_text("x = 2\n")
    _commit(root, "main changed old.py")
    _git(root, "remote", "add", "origin", str(root))
    _git(root, "switch", "-q", "-c", "feature")
    new = _new_with_source(root, "Use a cache", "new.py")
    _commit(root, "branch decision")
    (root / "new.py").write_text("x = 2\n")
    _commit(root, "branch changed new.py")

    proc, report = _run_action(
        root, _kmctl_bin(tmp_path), tmp_path, {"GITHUB_BASE_REF": "main"}
    )

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "## Pages this pull request made due" in report
    section, every = report.split("## Pages this pull request made due", 1)[1].split(
        "## kmctl review due", 1
    )
    assert new in section and old not in section
    assert old in every and new in every


def _new_with_source(root: Path, title: str, source: str) -> str:
    """Add a decision with kmctl new and one --source; returns its id."""
    result = _invoke(
        "new",
        "decision",
        title,
        "--description",
        "One.",
        "--source",
        source,
        "--path",
        str(root),
        "--json",
    )
    assert result.exit_code == 0, result.output
    return json.loads(result.stdout)["id"]


# r5: checked is a named extension field ----------------------------------------


def test_checked_fields_read_through_okf_field(tmp_path: Path) -> None:
    """A ``checked`` block an older kmctl wrote still reads as OKF fields."""
    root = _init(tmp_path)
    _write_checked(root, ["decisions/0002-use-a-queue"])

    meta = front_matter(root / SUMMARY)

    at = field(meta, "checked.at")
    assert isinstance(at, datetime) and at.tzinfo is not None
    assert field(meta, "checked.against") == ["decisions/0002-use-a-queue"]
    assert set(field(meta, "checked")) == {"at", "against"}


def test_checked_named_in_invariant_i4() -> None:
    manifesto = (ROOT / ".okf" / "manifesto.md").read_text(encoding="utf-8")
    i4 = manifesto[manifesto.index("- **I4.") :].split("\n- **", 1)[0]

    assert "`handoff_key`" in i4 and "`checked`" in i4
    assert "The only one is" not in i4


# r6: the AGENTS.md block ---------------------------------------------------------


def test_summary_block_points_to_it_and_gives_the_duty(tmp_path: Path) -> None:
    _init(tmp_path, git=False)
    written = (tmp_path / "CLAUDE.md").read_text(encoding="utf-8")

    for text in (BLOCK, written):
        assert "Start at `.okf/summary.md`" in text
        assert "Start at `.okf/index.md`" not in text
        duty = next(line for line in text.splitlines() if "distils" in line)
        assert "Update `.okf/summary.md` when a change makes it wrong" in duty
        assert "Nothing checks that it is current" in duty
        assert "summary ack" not in duty


def test_guidance_says_the_summary_distils_the_knowledge() -> None:
    duty = next(line for line in BLOCK.splitlines() if "distils" in line)
    texts = {"the block's duty": duty, "SUMMARY_LINE": SUMMARY_LINE}
    texts |= {rel: (ROOT / rel).read_text(encoding="utf-8") for rel in GUIDANCE}

    for name, text in texts.items():
        assert "theme by theme" not in text, name
        assert "each theme linking" not in text, name
    for name in ("the block's duty", *GUIDANCE):
        flat = " ".join(texts[name].split())
        assert "distils what the knowledge says as a whole" in flat, name
        assert "the indexes list the concepts" in flat, name
    reference = " ".join(texts["docs/reference/commands.md"].split())
    assert "(The project, How it works, What it has settled, Where it stands)" in (
        reference
    )
    assert "Decisions, Architecture, Open work" not in reference


# r7: this repository -------------------------------------------------------------


def _sections(body: str) -> dict[str, str]:
    """Each ``##`` section of ``body`` by its heading, with its text."""
    parts = re.split(r"^## (.+)$", body, flags=re.MULTILINE)
    return dict(zip(parts[1::2], parts[2::2], strict=True))


def _bullets(text: str) -> list[str]:
    """The top-level bullets in ``text``, each with its wrapped lines joined."""
    return [" ".join(b.split()) for b in re.split(r"^- ", text, flags=re.MULTILINE)[1:]]


def _single_decision_link(bullet: str) -> bool:
    """A bullet whose only link points at one decision record."""
    links = re.findall(r"\]\(([^)\s]+)\)", bullet)
    return len(links) == 1 and links[0].startswith("decisions/")


def test_this_repository_has_a_summary_within_the_limit() -> None:
    path = ROOT / SUMMARY
    text = path.read_text(encoding="utf-8")
    end = text.index("\n---", 4) + len("\n---")
    words = len(text[end:].split())
    headings = [line[3:] for line in text.splitlines() if line.startswith("## ")]
    links = re.findall(r"\]\(([^)\s]+)\)", text[end:])

    assert field(front_matter(path), "type") == "summary"
    assert 0 < words <= 500, words
    assert headings == SUMMARY_SECTIONS == FOUR_SECTIONS
    assert links
    for link in links:
        assert (path.parent / link.split("#")[0]).resolve().is_file(), link
    assert any(link.startswith("decisions/0") for link in links)
    assert any(link.startswith("architecture/") for link in links)
    assert "](summary.md)" in (ROOT / ".okf/index.md").read_text(encoding="utf-8")


def test_this_repository_summary_does_not_list_the_decisions() -> None:
    path = ROOT / SUMMARY
    text = path.read_text(encoding="utf-8")
    body = text[text.index("\n---", 4) + len("\n---") :]

    for heading, section in _sections(body).items():
        bullets = _bullets(section)
        single = [b for b in bullets if _single_decision_link(b)]
        assert len(single) * 2 <= len(bullets), (heading, single)
    assert "theme by theme" not in text
    assert "theme by theme" not in (ROOT / ".okf/index.md").read_text(encoding="utf-8")


def test_this_repository_single_decision_link_is_what_the_check_counts() -> None:
    listed = _bullets(
        "- **A.** One ([ADR 0004](decisions/0004-x.md)).\n"
        "- **B.** Two ([ADR 0005](decisions/0005-x.md),\n"
        "  [ADR 0023](decisions/0023-x.md)).\n"
        "- **C.** The [overview](architecture/overview.md).\n"
    )

    assert [_single_decision_link(b) for b in listed] == [True, False, False]


def test_this_repository_passes_kmctl_check() -> None:
    result = _invoke("check", "--path", str(ROOT))

    assert result.exit_code == 0, result.stdout


def test_this_repository_records_the_best_effort_summary() -> None:
    """ADR 0069 keeps the summary and its 500-word limit, and drops the ack."""
    decisions = [
        " ".join(p.read_text(encoding="utf-8").split())
        for p in (ROOT / ".okf/decisions").glob("0*.md")
    ]
    reference = (ROOT / "docs/reference/commands.md").read_text(encoding="utf-8")

    [record] = [d for d in decisions if "The summary is best-effort" in d]
    assert "500 words" in record
    assert "summary.md" in record and "kmctl summary ack" in record
    assert "### `kmctl summary ack`" not in reference


def test_base_never_lists_the_summary_for_the_branch_concepts(tmp_path: Path) -> None:
    """ADR 0067: with --base, a concept the branch changed does not list the summary."""
    root = _init(tmp_path)
    _new(root, "decision", "Use a queue")
    _commit(root, "main's decision")
    _git(root, "switch", "-q", "-c", "feature")
    _append(root, "notes.txt", "unrelated\n")
    _commit(root, "no concept")

    def listed() -> dict[str, list[str]]:
        result = _invoke(
            "review", "due", "--path", str(root), "--base", "main", "--json"
        )
        assert result.exit_code == 0, result.output
        return {d["id"]: d["reasons"] for d in json.loads(result.stdout)["due"]}

    assert "summary" not in listed()
    _new(root, "decision", "Use a cache")
    _commit(root, "branch decision")
    assert "summary" not in listed()


def test_ci_action_lists_the_pages_without_fetching(tmp_path: Path) -> None:
    """A private repository checked out with persist-credentials: false cannot fetch, but has origin/BASE."""
    root = tmp_path / "repo"
    root.mkdir()
    _init(root)
    _new(root, "decision", "Use a queue")
    _commit(root)
    _git(root, "remote", "add", "origin", str(tmp_path / "unreachable"))
    _git(root, "update-ref", "refs/remotes/origin/main", "main")
    _git(root, "switch", "-q", "-c", "feature")
    (root / "app.py").write_text("x = 1\n")
    new = _new_with_source(root, "Use a cache", "app.py")
    _commit(root, "branch decision")
    (root / "app.py").write_text("x = 2\n")
    _commit(root, "branch changed app.py")

    proc, report = _run_action(
        root, _kmctl_bin(tmp_path), tmp_path, {"GITHUB_BASE_REF": "main"}
    )

    assert proc.returncode == 0, proc.stdout + proc.stderr
    section = report.split("## Pages this pull request made due", 1)[1]
    assert new in section.split("## kmctl review due", 1)[0]
