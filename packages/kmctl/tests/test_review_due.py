"""The review_due library function (kmctl's review_due MCP tool): each page against its own last commit, with no verified entry in play (ADR 0067)."""

import json
import os
import subprocess
from dataclasses import asdict
from pathlib import Path

import pytest

from kmctl.accept import accept
from kmctl.review_due import review_due

OLD = "2026-01-01T00:00:00+00:00"
VERIFIED = "2026-06-01T00:00:00Z"
NEW = "2026-09-01T00:00:00+00:00"


def _git(root: Path, *args: str, date: str = OLD) -> None:
    """Run git in ``root`` with a fixed author and commit date."""
    env = os.environ | {
        "GIT_AUTHOR_DATE": date,
        "GIT_COMMITTER_DATE": date,
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.com",
    }
    subprocess.run(["git", *args], cwd=root, env=env, check=True, capture_output=True)


def _write(root: Path, rel: str, text: str) -> None:
    """Write ``text`` to ``root / rel``, making its folders."""
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _concept(root: Path, rel: str, extra: str = "", verified: bool = True) -> None:
    """Write a concept at ``.okf/rel`` with optional extra front matter lines."""
    stamp = f"verified:\n  - {{by: 'human:j', at: '{VERIFIED}'}}\n" if verified else ""
    _write(
        root,
        f".okf/{rel}",
        f'---\ntype: note\ntitle: "{rel}"\ndescription: "A note."\n{stamp}{extra}---\n\n# {rel}\n',
    )


def _repo(root: Path) -> None:
    """A git repository with a bundle and one committed source file."""
    _git(root, "init", "-q", "-b", "main")
    _write(root, ".okf/index.md", '---\nokf_version: "0.2"\n---\n')
    _write(root, "src/app.py", "x = 1\n")


def _commit(root: Path, date: str = OLD) -> None:
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "c", date=date)


def _data(root: Path, base: str | None = None) -> dict:
    """What review_due returns, as the JSON the MCP tool gives."""
    return json.loads(json.dumps(asdict(review_due(root, base=base))))


def _reasons(root: Path) -> dict[str, list[str]]:
    return {d["id"]: d["reasons"] for d in _data(root)["due"]}


def test_due_stale_after(tmp_path: Path) -> None:
    _repo(tmp_path)
    _concept(tmp_path, "stale.md", "stale_after: 2020-01-01T00:00:00Z\n")
    _concept(tmp_path, "fresh.md", "stale_after: 2999-01-01T00:00:00Z\n")
    _commit(tmp_path)

    assert _reasons(tmp_path) == {"stale": ["stale_after passed"]}


def test_has_passed_at_the_exact_instant() -> None:
    """A stale_after is passed from its exact instant on, not a second before."""
    from datetime import UTC, datetime

    from kmctl.okf import has_passed

    now = datetime(2026, 10, 15, 12, 0, tzinfo=UTC)

    assert has_passed("2026-10-15T12:00:00Z", now)
    assert not has_passed("2026-10-15T12:00:01Z", now)


def test_overflowing_stale_after_does_not_crash(tmp_path: Path) -> None:
    """A stale_after that overflows when moved to UTC is unreadable, so never due, and does not crash."""
    _repo(tmp_path)
    _concept(tmp_path, "edge.md", "stale_after: 0001-01-01T00:00:00+01:00\n")
    _commit(tmp_path)

    assert _reasons(tmp_path) == {}


def test_page_without_verified_is_not_due_for_that(tmp_path: Path) -> None:
    _repo(tmp_path)
    _concept(tmp_path, "new.md", verified=False)
    _concept(
        tmp_path,
        "watched.md",
        "sources:\n  - {id: s, resource: 'src/app.py'}\n",
        verified=False,
    )
    _docs_page(tmp_path, "how-to/run.md", 'description: "Run it."\n')
    _commit(tmp_path)

    assert _reasons(tmp_path) == {}


def test_due_source_changed_each_form(tmp_path: Path) -> None:
    _repo(tmp_path)
    _write(tmp_path, ".okf/decisions/notes.txt", "n\n")
    _concept(tmp_path, "target.md")
    forms = {
        "bundle-root": "/target.md",
        "concept-relative": "notes.txt",
        "repo-root": "src/app.py",
        "concept-id": "target",
    }
    for name, resource in forms.items():
        _concept(
            tmp_path,
            f"decisions/{name}.md",
            f"sources:\n  - {{id: s, resource: '{resource}'}}\n",
        )
    _commit(tmp_path)

    assert _reasons(tmp_path) == {}

    for rel in ("src/app.py", ".okf/decisions/notes.txt"):
        (tmp_path / rel).write_text("changed\n")
    target = (tmp_path / ".okf/target.md").read_text()
    (tmp_path / ".okf/target.md").write_text(target + "\nmore\n")
    _commit(tmp_path, date=NEW)

    reasons = _reasons(tmp_path)
    assert {k: v for k, v in reasons.items() if k != "target"} == {
        f"decisions/{name}": [f"source changed: {forms[name]}"] for name in forms
    }


def test_sources_urls_and_unresolved(tmp_path: Path) -> None:
    _repo(tmp_path)
    _concept(
        tmp_path,
        "mixed.md",
        "sources:\n  - {id: u, resource: 'https://example.com/x'}\n"
        "  - {id: f, resource: 'all queries in project X'}\n",
    )
    _commit(tmp_path)

    data = _data(tmp_path)

    assert data["due"] == []
    assert [(n["id"], n["resource"]) for n in data["notices"]] == [
        ("mixed", "all queries in project X")
    ]


def test_a_repository_s_own_section_is_checked_like_any_other(tmp_path: Path) -> None:
    """A section kmctl does not write, such as notes/, is listed by stale_after like the rest."""
    _repo(tmp_path)
    _concept(
        tmp_path,
        "notes/live.md",
        "stale_after: 2999-01-01T00:00:00Z\n",
        verified=False,
    )
    _concept(
        tmp_path,
        "notes/old.md",
        "stale_after: 2020-01-01T00:00:00Z\n",
        verified=False,
    )
    _commit(tmp_path)

    data = _data(tmp_path)

    assert {d["id"]: d["reasons"] for d in data["due"]} == {
        "notes/old": ["stale_after passed"]
    }


def test_shallow_clone_skips_history(tmp_path: Path) -> None:
    origin = tmp_path / "origin"
    origin.mkdir()
    _repo(origin)
    _concept(origin, "c.md", "sources:\n  - {id: s, resource: 'src/app.py'}\n")
    _commit(origin)
    (origin / "src/app.py").write_text("changed\n")
    _commit(origin, date=NEW)
    clone = tmp_path / "clone"
    subprocess.run(
        ["git", "clone", "-q", "--depth", "1", origin.resolve().as_uri(), str(clone)],
        check=True,
        capture_output=True,
    )

    data = _data(clone)

    assert data["due"] == []
    assert "shallow" in data["history_skipped"]


def test_exit_and_json(tmp_path: Path) -> None:
    _repo(tmp_path)
    _concept(tmp_path, "new.md", "stale_after: 2020-01-01T00:00:00Z\n", verified=False)
    _commit(tmp_path)

    data = _data(tmp_path)

    assert [d["id"] for d in data["due"]] == ["new"]
    assert {"due", "notices", "history_skipped"} <= data.keys()


def test_due_source_with_non_ascii_name(tmp_path: Path) -> None:
    _repo(tmp_path)
    _write(tmp_path, "src/café.py", "x = 1\n")
    _concept(tmp_path, "c.md", "sources:\n  - {id: s, resource: 'src/café.py'}\n")
    _commit(tmp_path)
    (tmp_path / "src/café.py").write_text("x = 2\n")
    _commit(tmp_path, date=NEW)

    assert _reasons(tmp_path) == {"c": ["source changed: src/café.py"]}


def test_due_source_folder(tmp_path: Path) -> None:
    _repo(tmp_path)
    _concept(tmp_path, "c.md", "sources:\n  - {id: s, resource: 'src'}\n")
    _commit(tmp_path)
    (tmp_path / "src/app.py").write_text("x = 2\n")
    _commit(tmp_path, date=NEW)

    assert _reasons(tmp_path) == {"c": ["source changed: src"]}


def _docs_page(root: Path, rel: str, front: str) -> None:
    """Write a docs page at ``docs/rel`` with ``front`` as its front matter, or none when empty."""
    head = f"---\n{front}---\n\n" if front else ""
    _write(root, f"docs/{rel}", f"{head}# {rel}\n")


def test_docs_page_stale_after(tmp_path: Path) -> None:
    _repo(tmp_path)
    _docs_page(tmp_path, "how-to/old.md", "stale_after: 2020-01-01\n")
    _docs_page(tmp_path, "how-to/fresh.md", "stale_after: 2999-01-01\n")
    _docs_page(tmp_path, "how-to/plain.md", "")
    _commit(tmp_path)

    data = _data(tmp_path)

    assert {d["id"]: d["reasons"] for d in data["due"]} == {
        "docs/how-to/old": ["stale_after passed"]
    }
    assert data["due"][0]["path"] == "docs/how-to/old.md"
    assert set(data) == {"due", "notices", "history_skipped"}


def test_docs_page_source_changed_after_page_commit(tmp_path: Path) -> None:
    _repo(tmp_path)
    _docs_page(tmp_path, "reference/app.md", "sources:\n  - src/app.py\n")
    _commit(tmp_path)

    assert _reasons(tmp_path) == {}

    (tmp_path / "src/app.py").write_text("x = 2\n")
    _commit(tmp_path, date=NEW)

    assert _reasons(tmp_path) == {"docs/reference/app": ["source changed: src/app.py"]}

    page = tmp_path / "docs/reference/app.md"
    page.write_text(page.read_text() + "\nUpdated.\n")
    _commit(tmp_path, date="2026-09-02T00:00:00+00:00")

    assert _reasons(tmp_path) == {}


@pytest.mark.parametrize("target", ["concept", "docs"])
def test_old_verified_entry_source_changed_is_due_until_an_edit(
    tmp_path: Path, target: str
) -> None:
    """A page whose verified entry predates a source change is due; an edit, not a new entry, clears it."""
    _repo(tmp_path)
    stamp = f"verified:\n  - {{by: 'human:j', at: '{VERIFIED}'}}\n"
    if target == "concept":
        pid, rel = "watched", ".okf/watched.md"
        _concept(
            tmp_path, "watched.md", "sources:\n  - {id: s, resource: 'src/app.py'}\n"
        )
    else:
        pid, rel = "docs/reference/app", "docs/reference/app.md"
        _docs_page(tmp_path, "reference/app.md", f"{stamp}sources:\n  - src/app.py\n")
    _commit(tmp_path, date=NEW)
    (tmp_path / "src/app.py").write_text("x = 2\n")
    _commit(tmp_path, date="2026-09-02T00:00:00+00:00")

    assert _reasons(tmp_path) == {pid: ["source changed: src/app.py"]}

    page = tmp_path / rel
    page.write_text(page.read_text() + "\nUpdated for x = 2.\n")
    _commit(tmp_path)  # dated before the source change: the order still counts

    assert _reasons(tmp_path) == {}


def test_docs_page_without_okf(tmp_path: Path) -> None:
    _git(tmp_path, "init", "-q", "-b", "main")
    _docs_page(tmp_path, "how-to/old.md", "stale_after: 2020-01-01\n")
    _commit(tmp_path)

    assert _reasons(tmp_path) == {"docs/how-to/old": ["stale_after passed"]}


def test_json_keys_unchanged(tmp_path: Path) -> None:
    _repo(tmp_path)
    _concept(tmp_path, "new.md", verified=False)
    _commit(tmp_path)

    data = _data(tmp_path)

    assert set(data) == {"due", "notices", "history_skipped"}


# Commit order, not dates, decides (issues #17 and #18). These commit dates
# run against the order on purpose: a landing is dated after the edit, and a
# later change may carry an earlier date.
LANDED = "2026-09-01T00:00:00+00:00"
CONCEPT = ("decisions/use-app", ".okf/decisions/use-app.md")
PAGE = ("docs/reference/app", "docs/reference/app.md")
LANDINGS = ("squash", "rebase", "merge")


def _file(root: Path, target: tuple[str, str]) -> None:
    """Write the concept or docs page ``target`` with src/app.py as its source, unverified."""
    if target == CONCEPT:
        _concept(
            root,
            "decisions/use-app.md",
            "sources:\n  - {id: s, resource: 'src/app.py'}\n",
            verified=False,
        )
    else:
        _docs_page(
            root,
            "reference/app.md",
            'description: "A page."\nsources:\n  - src/app.py\n',
        )


def _edit(root: Path, rel: str) -> None:
    """Append a line to the body of the file at ``rel``."""
    path = root / rel
    path.write_text(path.read_text() + "\nEdited.\n")


def _landed(root: Path, how: str, target: tuple[str, str]) -> None:
    """Issue #17: ``target`` is edited on a branch after its source changed, then lands by ``how``."""
    _repo(root)
    _file(root, target)
    _commit(root)
    _git(root, "switch", "-q", "-c", "feature")
    (root / "src/app.py").write_text("x = 2\n")
    _commit(root)
    _edit(root, target[1])
    _commit(root, date=VERIFIED)
    _git(root, "switch", "-q", "main")
    _write(root, "other.txt", "main moved on\n")
    _commit(root, date=VERIFIED)
    if how == "squash":
        _git(root, "merge", "-q", "--squash", "feature", date=LANDED)
        _commit(root, date=LANDED)
    elif how == "rebase":
        _git(root, "switch", "-q", "feature")
        _git(root, "rebase", "-q", "main", date=LANDED)
        _git(root, "switch", "-q", "main")
        _git(root, "merge", "-q", "--ff-only", "feature", date=LANDED)
    else:
        _git(root, "merge", "-q", "--no-ff", "-m", "merge", "feature", date=LANDED)


@pytest.mark.parametrize("target", [CONCEPT, PAGE], ids=["concept", "docs"])
@pytest.mark.parametrize("how", LANDINGS)
def test_not_due_after_landing(
    tmp_path: Path, how: str, target: tuple[str, str]
) -> None:
    _landed(tmp_path, how, target)

    assert _reasons(tmp_path) == {}


@pytest.mark.parametrize("target", [CONCEPT, PAGE], ids=["concept", "docs"])
@pytest.mark.parametrize("how", LANDINGS)
def test_source_changed_after_landing(
    tmp_path: Path, how: str, target: tuple[str, str]
) -> None:
    _landed(tmp_path, how, target)
    (tmp_path / "src/app.py").write_text("x = 3\n")
    _commit(tmp_path)  # dated before the landing: the order still counts

    assert _reasons(tmp_path) == {target[0]: ["source changed: src/app.py"]}


@pytest.mark.parametrize("target", [CONCEPT, PAGE], ids=["concept", "docs"])
def test_baseline_is_the_page_own_last_commit(
    tmp_path: Path, target: tuple[str, str]
) -> None:
    _repo(tmp_path)
    _file(tmp_path, target)
    _commit(tmp_path, date=NEW)
    (tmp_path / "src/app.py").write_text("x = 2\n")
    _commit(tmp_path)  # dated before the page's commit, but made after it

    assert _reasons(tmp_path) == {target[0]: ["source changed: src/app.py"]}


@pytest.mark.parametrize("target", [CONCEPT, PAGE], ids=["concept", "docs"])
def test_never_edited_after_verification(
    tmp_path: Path, target: tuple[str, str]
) -> None:
    """An edit after a verified entry is no reason: no page is listed as edited after verification."""
    _repo(tmp_path)
    _file(tmp_path, target)
    path = tmp_path / target[1]
    path.write_text(
        path.read_text().replace(
            "sources:",
            f"verified:\n  - {{by: 'human:j', at: '{VERIFIED}'}}\nsources:",
            1,
        )
    )
    _commit(tmp_path)
    _edit(tmp_path, target[1])
    _commit(tmp_path, date=NEW)

    data = _data(tmp_path)

    assert data["due"] == []
    assert "edited after verification" not in json.dumps(data)


def test_an_uncommitted_edit_does_not_clear_a_page(tmp_path: Path) -> None:
    _repo(tmp_path)
    _file(tmp_path, CONCEPT)
    _commit(tmp_path)
    (tmp_path / "src/app.py").write_text("x = 2\n")
    _commit(tmp_path, date=NEW)
    _edit(tmp_path, CONCEPT[1])

    assert _reasons(tmp_path) == {CONCEPT[0]: ["source changed: src/app.py"]}


DECISION = ("decisions/0001-use-app", ".okf/decisions/0001-use-app.md")


def test_accepting_a_draft_clears_its_source_changed(tmp_path: Path) -> None:
    """Accepting a draft edits the record, so a source change before it no longer counts."""
    _repo(tmp_path)
    _write(
        tmp_path,
        DECISION[1],
        '---\ntype: decision\ntitle: "ADR 0001: Use app"\ndescription: "We use app."\n'
        "tags: [decision]\nstatus: draft\nsources:\n  - {id: s, resource: 'src/app.py'}\n"
        "---\n\n# ADR 0001: Use app\n",
    )
    _commit(tmp_path)
    (tmp_path / "src/app.py").write_text("x = 2\n")
    _commit(tmp_path, date=NEW)
    assert _reasons(tmp_path) == {DECISION[0]: ["source changed: src/app.py"]}

    accept(tmp_path, "1", "human:j")
    _commit(tmp_path)

    assert _reasons(tmp_path) == {}


def test_docs_page_with_a_spaced_path_deleted_in_history(tmp_path: Path) -> None:
    _repo(tmp_path)
    rel = "docs/how/my page.md"
    _write(tmp_path, rel, "---\nsources:\n  - src/app.py\n---\n\n# Page\n")
    _commit(tmp_path)
    _git(tmp_path, "rm", "-q", rel)
    _commit(tmp_path)
    (tmp_path / "src/app.py").write_text("x = 2\n")
    _commit(tmp_path)
    _git(tmp_path, "checkout", "HEAD~2", "--", rel)
    _commit(tmp_path)

    assert _data(tmp_path)["due"] == []


# The summary is a page like any other: no concepts changed reason ------------

SUMMARY_PAGE = (
    '---\ntype: summary\ntitle: "Summary"\ndescription: "What the bundle says."\n'
    "tags: [summary]\n{extra}---\n\n# Summary\n"
)


def _summary(root: Path, extra: str = "") -> None:
    """Write .okf/summary.md with ``extra`` front matter lines."""
    _write(root, ".okf/summary.md", SUMMARY_PAGE.format(extra=extra))


@pytest.mark.parametrize("base", [False, True], ids=["all", "base"])
def test_summary_never_listed_with_concepts_changed(tmp_path: Path, base: bool) -> None:
    _repo(tmp_path)
    _summary(tmp_path)
    _commit(tmp_path)
    _git(tmp_path, "switch", "-q", "-c", "feature")
    _concept(tmp_path, "decisions/new.md")
    _commit(tmp_path, date=NEW)
    _concept(tmp_path, "decisions/newer.md")  # and one in the working tree

    data = _data(tmp_path, "main" if base else None)

    assert data["due"] == []
    assert "concepts changed" not in json.dumps(data)


def test_summary_listed_for_stale_after_passed(tmp_path: Path) -> None:
    _repo(tmp_path)
    _summary(tmp_path, "stale_after: 2020-01-01T00:00:00Z\n")
    _commit(tmp_path)

    assert _reasons(tmp_path) == {"summary": ["stale_after passed"]}


def test_summary_listed_for_a_changed_source(tmp_path: Path) -> None:
    _repo(tmp_path)
    _summary(tmp_path, "sources:\n  - {id: s, resource: 'src/app.py'}\n")
    _commit(tmp_path)
    (tmp_path / "src/app.py").write_text("x = 2\n")
    _commit(tmp_path, date=NEW)

    assert _reasons(tmp_path) == {"summary": ["source changed: src/app.py"]}


# ADR 0055: --base keeps what the branch made due ----------------------------


def _branch_repo(root: Path) -> None:
    """main: a stale concept, and one with src/app.py as source; then a branch."""
    _repo(root)
    _concept(root, "old.md", "stale_after: 2020-01-01T00:00:00Z\n", verified=False)
    _concept(root, "watched.md", "sources:\n  - {id: s, resource: 'src/app.py'}\n")
    _commit(root)
    _git(root, "switch", "-q", "-c", "feature")


def test_base_lists_only_what_the_branch_made_due(tmp_path: Path) -> None:
    _branch_repo(tmp_path)
    _concept(tmp_path, "new.md", "stale_after: 2020-01-01T00:00:00Z\n", verified=False)
    (tmp_path / "src/app.py").write_text("x = 2\n")
    _commit(tmp_path, date=NEW)

    every = _reasons(tmp_path)
    data = _data(tmp_path, "main")

    assert set(every) == {"old", "new", "watched"}
    assert {d["id"]: d["reasons"] for d in data["due"]} == {
        "new": ["stale_after passed"],
        "watched": ["source changed: src/app.py"],
    }


def test_base_leaves_out_what_main_made_due(tmp_path: Path) -> None:
    _branch_repo(tmp_path)
    _git(tmp_path, "switch", "-q", "main")
    (tmp_path / "src/app.py").write_text("x = 2\n")
    _commit(tmp_path, date=NEW)
    _git(tmp_path, "switch", "-q", "feature")
    _git(tmp_path, "merge", "-q", "--no-edit", "main", date=NEW)
    _write(tmp_path, "notes.txt", "unrelated\n")
    _commit(tmp_path, date=NEW)

    assert "watched" in _reasons(tmp_path)
    assert _data(tmp_path, "main")["due"] == []


def test_base_an_edit_on_the_branch_clears_a_page(tmp_path: Path) -> None:
    _branch_repo(tmp_path)
    (tmp_path / "src/app.py").write_text("x = 2\n")
    _commit(tmp_path, date=NEW)
    assert "watched" in _reasons(tmp_path)
    _edit(tmp_path, ".okf/watched.md")
    _commit(tmp_path, date=NEW)

    data = _data(tmp_path, "main")

    assert data["due"] == []
    assert "watched" not in _reasons(tmp_path)


def test_base_that_git_cannot_compare_is_refused(tmp_path: Path) -> None:
    _branch_repo(tmp_path)

    with pytest.raises(ValueError, match="no-such-branch"):
        review_due(tmp_path, base="no-such-branch")


def test_this_repository_lists_only_source_changed_or_stale() -> None:
    """On this repository, every reason is a changed source or a passed stale_after (ADR 0067).

    The exact list moves with every commit that touches a source, so the
    test pins the kinds of reason rather than the ids.
    """
    root = Path(__file__).resolve().parents[3]

    data = _data(root)

    reasons = [r for d in data["due"] for r in d["reasons"]]
    assert all(
        r.startswith("source changed: ") or r == "stale_after passed" for r in reasons
    ), reasons
    assert "summary" not in {d["id"] for d in data["due"]}


@pytest.mark.parametrize("base", [None, "main"])
def test_deprecated_concept_is_due_like_any_other(
    tmp_path: Path, base: str | None
) -> None:
    """A deprecated concept is listed and noticed like a live one."""
    _repo(tmp_path)
    watched = "sources:\n  - {id: s, resource: 'src/app.py'}\n  - {id: g, resource: 'src/gone.py'}\n"
    _concept(
        tmp_path,
        "decisions/old.md",
        f"status: deprecated\nstale_after: 2026-02-01\n{watched}",
    )
    _concept(
        tmp_path,
        "decisions/live.md",
        f"status: stable\nstale_after: 2026-02-01\n{watched}",
    )
    _commit(tmp_path)
    _git(tmp_path, "checkout", "-q", "-b", "work")
    _write(tmp_path, "src/app.py", "x = 2\n")
    _write(
        tmp_path,
        ".okf/decisions/old.md",
        (tmp_path / ".okf/decisions/old.md").read_text() + "\nMore.\n",
    )
    _write(
        tmp_path,
        ".okf/decisions/live.md",
        (tmp_path / ".okf/decisions/live.md").read_text() + "\nMore.\n",
    )
    _commit(tmp_path)
    _write(tmp_path, "src/app.py", "x = 3\n")
    _commit(tmp_path, date=NEW)

    data = _data(tmp_path, base=base)

    ids = {d["id"] for d in data["due"]}
    assert "decisions/old" in ids
    assert "decisions/live" in ids
    assert any(n["id"] == "decisions/old" for n in data["notices"])
    assert any(n["id"] == "decisions/live" for n in data["notices"])
