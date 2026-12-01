"""Which concepts in .okf/ and pages in docs/ are due for review, and why (ADR 0067).

A page, a concept or a docs/ page, is due when its ``stale_after`` has
passed, or when a tracked file in its ``sources`` changed in a commit after
the page's own last commit (``source changed``). Commit order, not dates,
decides (ADR 0032). An edit to the page, once committed, clears its source
changed reasons. A ``verified`` entry plays no part: a page without one is not
due for that, and a page with one is still compared with its own last commit.
Handoffs are short-lived notes, so they are left out of those checks and
listed only once expired. The bundle summary, ``.okf/summary.md``, is a page
like any other here; ``kmctl check`` says when it is behind its concepts.

A docs/ page's id is its path without ``.md``, such as
``docs/how-to/install``, so it cannot clash with a concept id. README.md
files in docs/ are indexes and are left out.

With a base (the ``review_due`` tool with ``base="origin/main"``) the list keeps only
what the branch made due, by the files it changed since it split from the
base (``git diff BASE...HEAD``): a source changed reason for a source the
branch changed, and another reason for a page the branch added or edited.
"""

import dataclasses
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from kmctl.okf import (
    BadFrontMatter,
    field,
    front_matter,
    has_passed,
    source_candidates,
)
from kmctl.pages import concept_files, docs_pages


@dataclass(frozen=True)
class Due:
    """A concept due for review, with every reason that applies."""

    id: str
    path: str
    reasons: list[str]


@dataclass(frozen=True)
class Notice:
    """Something kmctl could not check, which is not by itself a reason to review."""

    id: str
    path: str
    resource: str
    message: str


@dataclass(frozen=True)
class ExpiredHandoff:
    """A handoff whose stale_after has passed."""

    id: str
    path: str
    title: str


@dataclass
class ReviewDue:
    """The result of ``review_due``: what is due, what could not be checked, expired handoffs.

    ``history_skipped`` says why the reason that needs git history, source
    changed, was not checked (a shallow clone, or no git repository), or is
    None when it was.
    """

    due: list[Due] = dataclasses.field(default_factory=list)
    notices: list[Notice] = dataclasses.field(default_factory=list)
    expired_handoffs: list[ExpiredHandoff] = dataclasses.field(default_factory=list)
    history_skipped: str | None = None


def _git(root: Path, *args: str) -> str | None:
    """The stripped output of ``git -C root ARGS``, or None when it fails."""
    proc = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        stdin=subprocess.DEVNULL,
        text=True,
        check=False,
    )
    return proc.stdout.strip() if proc.returncode == 0 else None


def _history_skipped(root: Path) -> str | None:
    """Why ``root`` has no history to check sources against, or None when it has."""
    shallow = _git(root, "rev-parse", "--is-shallow-repository")
    if shallow is None:
        return "not a git repository, so source history was not checked"
    if shallow == "true":
        return "shallow clone, so source history was not checked; fetch full history"
    return None


def _resolve(
    root: Path, okf: Path, concept: Path, resource: str, tracked: set[str]
) -> str | None:
    """The tracked file or folder a source names, by OKF §6.2, or None.

    A folder counts when git tracks a file under it; ``git diff -- folder``
    then sees a change to any file under it.
    """
    for rel in source_candidates(root, okf, concept, resource):
        if rel in tracked or any(t.startswith(rel + "/") for t in tracked):
            return rel
    return None


def _sources(resources: list[object]) -> list[str]:
    """The non-empty string resources in ``resources``, stripped."""
    return [r.strip() for r in resources if isinstance(r, str) and r.strip()]


@dataclass
class _Check:
    """A page whose sources are compared with its own last commit.

    ``sources`` pairs each source as written with the tracked path it names.
    Reasons are added to ``reasons``, the list its ``Due`` entry holds.
    """

    rel: str
    sources: list[tuple[str, str]]
    reasons: list[str]


def _changed(root: Path, base: str, source: str) -> bool:
    """True when ``source`` differs between commit ``base`` and HEAD."""
    proc = subprocess.run(
        ["git", "-C", str(root), "diff", "--quiet", base, "HEAD", "--", source],
        capture_output=True,
        stdin=subprocess.DEVNULL,
        check=False,
    )
    return proc.returncode == 1


def _touches(source: str, changed: set[str] | None) -> bool:
    """True when ``changed`` is None, or holds ``source`` or a file under it."""
    if changed is None:
        return True
    return any(p == source or p.startswith(source.rstrip("/") + "/") for p in changed)


def _check_history(
    root: Path, checks: list[_Check], changed: set[str] | None = None
) -> None:
    """Add a ``source changed`` reason for each source that differs between the page's last commit and HEAD.

    A page with no commit yet gets none. With ``changed``, only a source
    the branch changed counts.
    """
    for c in checks:
        base = _git(root, "log", "-1", "--format=%H", "--", c.rel)
        if not base:
            continue
        for resource, source in c.sources:
            if _touches(source, changed) and _changed(root, base, source):
                c.reasons.append(f"source changed: {resource}")


def _page(
    root: Path,
    base: Path,
    path: Path,
    pid: str,
    now: datetime,
    tracked: set[str],
    result: ReviewDue,
    checks: list[_Check],
) -> Due | None:
    """The ``Due`` entry for the page at ``path``, id ``pid``, with its stale_after reason.

    A page with sources is added to ``checks``. A source resolves by OKF
    §6.2, with ``base`` as the folder a leading ``/`` starts from. None, with
    a notice, when its front matter does not parse.
    """
    rel = path.relative_to(root).as_posix()
    try:
        meta = front_matter(path)
    except BadFrontMatter as error:
        result.notices.append(Notice(pid, rel, "", f"front matter unreadable: {error}"))
        return None
    entry = Due(pid, rel, [])
    if has_passed(field(meta, "stale_after"), now):
        entry.reasons.append("stale_after passed")
    if result.history_skipped is not None:
        return entry
    sources = []
    for resource in _sources(field(meta, "sources[].resource")):
        if "://" in resource:
            continue
        source = _resolve(root, base, path, resource, tracked)
        if source is None:
            result.notices.append(Notice(pid, rel, resource, "source not resolved"))
            continue
        sources.append((resource, source))
    if sources:
        checks.append(_Check(rel, sources, entry.reasons))
    return entry


def branch_changes(root: Path, base: str) -> set[str]:
    """The files the branch at ``HEAD`` changed since it split from ``base``, from ``root``.

    Raises
    ------
    ValueError
        When git cannot compare the two: ``base`` names no commit, or the
        clone is shallow and lacks the commit where they split.
    """
    proc = subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "diff",
            "--name-only",
            "-z",
            "--relative",
            f"{base}...HEAD",
            "--",
        ],
        capture_output=True,
        stdin=subprocess.DEVNULL,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise ValueError(
            f"git cannot compare HEAD with {base!r}: {proc.stderr.strip() or 'no output'}; "
            "give a branch or commit that HEAD shares history with, and fetch full history"
        )
    return set(filter(None, proc.stdout.split("\0")))


def added_files(root: Path, since: str | None = None) -> set[str] | None:
    """The files from ``root`` that are new since commit ``since``, or None outside a git repository.

    A file is new when ``git diff --diff-filter=A`` from ``since`` to the
    working tree lists it (added in a later commit, or staged; a rename is
    not an add) or when it is untracked. With ``since`` None it is HEAD, and
    in a repository with no commit yet every file is new.
    """
    if _git(root, "rev-parse", "--is-inside-work-tree") != "true":
        return None
    untracked = _git(root, "ls-files", "-z", "--others", "--exclude-standard")
    if since is None and _git(root, "rev-parse", "--verify", "--quiet", "HEAD") is None:
        added = _git(root, "ls-files", "-z")
    else:
        added = _git(
            root,
            *("diff", "--name-only", "-z", "--relative", "-M", "--diff-filter=A"),
            *(since or "HEAD", "--"),
        )
    return set(filter(None, f"{untracked or ''}\0{added or ''}".split("\0")))


def review_due(
    root: Path, now: datetime | None = None, base: str | None = None
) -> ReviewDue:
    """List what in ``root``'s .okf/ bundle and docs/ pages is due for review.

    Parameters
    ----------
    root : Path
        The repository root, holding .okf/.
    now : datetime | None
        The time to compare stale_after with; the current UTC time when omitted.
    base : str | None
        A branch or commit; when given, only what the branch made due since
        it split from ``base`` is kept, by the rules in the module docstring.

    Returns
    -------
    ReviewDue
        Due concepts with their reasons, notices, expired handoffs, and why
        the history check was skipped, if it was.

    Raises
    ------
    ValueError
        When ``base`` is given and git cannot compare it with ``HEAD``.
    """
    branch = branch_changes(root, base) if base is not None else None
    result = ReviewDue()
    okf = root / ".okf"
    docs = root / "docs"
    if not okf.is_dir() and not docs.is_dir():
        return result
    now = now or datetime.now(UTC)
    result.history_skipped = _history_skipped(root)
    # -z keeps paths unquoted, so non-ASCII names match.
    listed = _git(root, "ls-files", "-z") if result.history_skipped is None else None
    tracked = set(filter(None, listed.split("\0"))) if listed else set()
    checks: list[_Check] = []
    entries = []
    for path in docs_pages(docs) if docs.is_dir() else []:
        pid = path.relative_to(root).with_suffix("").as_posix()
        entries.append(_page(root, root, path, pid, now, tracked, result, checks))
    for path in concept_files(okf) if okf.is_dir() else []:
        cid = path.relative_to(okf).with_suffix("").as_posix()
        if cid.startswith("handoffs/"):
            _handoff(root, path, cid, now, result)
            continue
        entries.append(_page(root, okf, path, cid, now, tracked, result, checks))
    _check_history(root, checks, branch)
    found = [e for e in entries if e is not None]
    if branch is not None:
        _keep_branch(found, result, branch)
    result.due = [d for d in found if d.reasons]
    return result


def _handoff(
    root: Path, path: Path, cid: str, now: datetime, result: ReviewDue
) -> None:
    """Add the handoff at ``path`` to ``result``'s expired handoffs when its stale_after has passed."""
    rel = path.relative_to(root).as_posix()
    try:
        meta = front_matter(path)
    except BadFrontMatter as error:
        result.notices.append(Notice(cid, rel, "", f"front matter unreadable: {error}"))
        return
    if has_passed(field(meta, "stale_after"), now):
        result.expired_handoffs.append(
            ExpiredHandoff(cid, rel, str(field(meta, "title", cid)))
        )


def _keep_branch(entries: list[Due], result: ReviewDue, changed: set[str]) -> None:
    """Keep the reasons, notices and expired handoffs that the files in ``changed`` caused.

    Source changed was kept by ``_check_history`` already. Any other reason
    is kept for a page in ``changed``.
    """
    for entry in entries:
        if entry.path not in changed:
            entry.reasons[:] = [
                r for r in entry.reasons if r.startswith("source changed: ")
            ]
    result.notices = [n for n in result.notices if n.path in changed]
    result.expired_handoffs = [h for h in result.expired_handoffs if h.path in changed]
