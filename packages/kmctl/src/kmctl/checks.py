"""Deterministic knowledge checks: indexes, prototype READMEs, and links that must resolve.

The index format, which every kmctl verb that writes an index follows:

- Each Diataxis folder under docs/ (tutorials, how-to, reference,
  explanation) has a README.md index that kmctl generates (see
  ``kmctl.docs_index``); a missing or out-of-date one fails, and
  ``kmctl check --fix`` writes it. A hand-written one, without the marker,
  is left alone with a warning and checked like any index.
  docs/README.md links each of those folders (a warning when it does not)
  and indexes every other page under docs/. Each .okf/ section's index.md
  indexes the concepts in that section, and ``kmctl check --fix`` writes it
  from their front matter (``section_index``); .okf/index.md indexes the
  sections and any concept at the bundle root.
- When .okf/ holds a concept beyond what kmctl init writes and no Diataxis
  folder holds a page, check warns, never fails, that docs/ has no page for
  people who use the project (check name ``docs-empty``; ``docs_unstarted``).
- A docs/ page may carry front matter: ``description``, ``stale_after``,
  ``verified`` and ``sources``, the OKF v0.2 fields of those names (check
  name ``front-matter``). Each one present must have its OKF shape.
- An entry is a markdown list item, outside a code fence, whose first link is
  a relative link to a page in that folder or below. In .okf/prototypes/ the
  concept is each prototype's README.md. External links, anchors and links
  that leave the folder are not entries.
- A target is read without <angle brackets>, #anchor or ?query, and
  percent-decoded, as GitHub renders it. Reference-style definitions
  (``[ref]: path``) are links, but never index entries.
- Hidden files and folders (a name starting with ".") are not pages.
- A decision record, ``.okf/decisions/NNNN-slug.md``, whose ``title`` or
  ``#`` heading starts with ``ADR`` and a number must carry its file's
  number (check name ``decision``). The decisions index's entry for a record
  reads the record's title, or just ``ADR NNNN`` (check name ``index``).
  Two records with one number fail, and the finding names the call to
  kmctl's ``mv`` MCP tool that renumbers one; with ``--base REF`` (``run_checks(base=REF)``) it is
  the record REF lacks, also before REF is merged in, when the branch added
  the number since it split from REF. ``kmctl check --fix --base REF`` makes
  that move (``decision_renumbers`` lists it, ``kmctl.mv.fix_decision_numbers``
  makes it).
- Every folder directly under .okf/prototypes/ is a prototype and needs a
  README.md (check name ``prototype``).
- Every link in docs/ and .okf/ must resolve (check name ``link``), links
  inside the bundle included, although the okf validator only warns about
  those. A ``log.md`` in .okf/ is left out: it is append-only, so a link
  there to a concept renamed later could never be fixed.
- Each entry of a decision's ``related`` front matter is a path from .okf/
  with a leading ``/`` to a file or folder that exists (check name
  ``related``, ``check_related``); each one that is not is an error.
- The body of .okf/summary.md, outside its front matter, holds at most
  ``WORD_LIMIT`` words (check name ``summary``); a longer one is a warning.
  Nothing checks that it is current: it is best-effort (ADR 0069).
- With ``--no-drafts`` (``run_checks(no_drafts=True)``), a decision record
  whose ``status`` is draft fails (check name ``draft``). With ``--base REF``
  too, only a draft the branch adds fails: one whose file was not in
  .okf/decisions/ where the branch split from REF. A record the change adds
  that is not a draft but has no ``verified`` entry naming a person fails
  too (check name ``unaccepted``): it was written stable, or set stable by
  hand, and no person accepted it. Added means added since the fork with
  ``--base`` and since HEAD without, or untracked; a rename is not an add.
- With ``--base REF``, a decision that was stable where the branch split
  from REF and whose existing lines the branch changed is a warning (check
  name ``rewrite``, ``check_rewrites``): an accepted record keeps its text.
- A decision record a change adds holds at most ``BODY_CAPS`` words in its
  body and ``DESCRIPTION_CAPS`` in its ``description`` (check name
  ``decision-length``): over either number is a warning, never an error,
  and the message names the cap passed. The body counts outside the front matter, up to the first
  ``## Supersedes``, ``## Corrections`` or old-form ``## Correction``
  heading, without HTML comments. A record is new when its file was added
  since the branch split from ``--base``; without ``--base``, when it is
  untracked or added since HEAD; outside git, always. An edit to a record
  that already existed never brings it in.
- A decision record that is a draft, or that a change adds (new as for
  ``decision-length``), must be filled in (check name
  ``decision-unfilled``): ``kmctl.accept.unfilled`` names each empty
  ``## Context``, ``## Decision``, ``## Consequences`` or ``## Revisit
  when`` section, each empty ``###`` subsection of Context or Consequences,
  and each
  line with an uppercase ``TODO``, ``TBD`` or ``FIXME`` outside code, and
  each is an error. An accepted record a change does not add is never
  checked.
- A decision record a change adds (new as for ``decision-length``) that is
  not a draft holds no HTML comment outside its front matter, code spans
  and fenced code (check name ``decision-comment``): each one is an error
  at its line. ``kmctl accept`` removes them, so only a record written
  stable, or edited after accepting, can fail.
- Each bullet under a decision's ``## Supersedes`` links the record it
  replaces, which exists and, unless the bullet names only a part of it
  (``- The <part> of [ADR N](file): ...``), has status deprecated (check
  name ``supersedes``); otherwise it fails.
- No concept counts are written or checked.
"""

import re
import subprocess
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Literal
from urllib.parse import unquote

from kmctl.concepts import index_entry, link_text
from kmctl.docs_index import (
    FOLDER_TITLES,
    diataxis_folders,
    docs_unstarted,
    folder_index,
    folder_pages,
    is_generated,
    loose_pages,
)
from kmctl.kinds import (
    BODY_CAPS,
    CORRECTION,
    CORRECTIONS,
    DEPRECATED,
    DESCRIPTION_CAPS,
    DRAFT,
    RELATED,
    STABLE,
    SUPERSEDES,
)
from kmctl.okf import (
    BadFrontMatter,
    as_datetime,
    field,
    front_matter,
    split_front_matter,
)
from kmctl.review_due import added_files
from kmctl.summary import SUMMARY, WORD_LIMIT, body_words
from kmctl.verified import by_person

RESERVED = {"index.md", "log.md"}
_TARGET = r"(<[^<>\n]*>|[^<)\s][^)\s]*)(?:\s+(?:\"[^\"]*\"|'[^']*'))?"
_ENTRY = re.compile(r"^\s*[-*+]\s+.*?\[([^\]]*)\]\(" + _TARGET + r"\)")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_LINK = re.compile(r"!?\[[^\]]*\]\(" + _TARGET + r"\)")
# A footnote definition ([^1]: text) is not a link.
_REF_DEF = re.compile(r"^ {0,3}\[(?!\^)[^\]]+\]:\s*(<[^<>\n]*>(?=\s|$)|[^<\s]\S*)")
_CODE_SPAN = re.compile(r"`[^`]*`")
_RECORD = re.compile(r"(\d{4,})-.+\.md")
_ADR = re.compile(r"ADR (\d+)\b")
#: A line git writes around a merge conflict.
_CONFLICT = re.compile(r"^(<{7}|={7}|>{7}|\|{7})(\s|$)")
_ITEM = re.compile(r"^\s*[-*+]\s")
#: A line naming the record that replaced a deprecated one: the top line
#: supersede writes under its title, its older dated line under
#: ## Corrections, or the "Superseded by" line older records carry.
_SUPERSEDED = re.compile(
    r"^(?:> Superseded by|Superseded by|- \d{4}-\d{2}-\d{2}: superseded by) "
    r"\[ADR (\d+)\]\(",
    re.MULTILINE,
)
#: The heading above the deprecated records in a decisions index.
SUPERSEDED_HEADING = "## Superseded"
#: An inline link, its text in group 1, as a rewrite check reads it (``_comparable``).
_LINK_PARTS = re.compile(r"!?\[([^\]]*)\]\(" + _TARGET + r"\)")
#: ``ADR`` and a number in a link's text, which the ``mv`` tool renumbers.
_ADR_NUMBER = re.compile(r"\bADR \d+\b")
#: The first heading of a decision's later sections, which its length leaves out.
_LATER = re.compile(rf"^## (?:{SUPERSEDES}|{CORRECTIONS}|{CORRECTION})\b", re.MULTILINE)
_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
#: How to cut a decision that is too long, as each length finding says it.
_CUT = (
    "cut it toward the shape: about 100 words of Context, 150 of Decision, "
    "200 across the three Consequences subsections and 50 of Revisit when; "
    "move detail to a prototype or the pull request"
)


@dataclass(frozen=True)
class Finding:
    """One result of a check, as the CLI and the CI action report it.

    Attributes
    ----------
    check : str
        The check that produced it, such as ``index``.
    file : str
        The file or folder it is about, relative to the repository root.
    line : int | None
        The line in ``file``, when the finding is about one line.
    message : str
        What is wrong, in one line.
    level : Literal["error", "warning", "skipped"]
        ``error`` for a failure; ``warning`` for something to fix that does
        not fail the check; ``skipped`` for a part of the repository a check
        had nothing to look at.
    """

    check: str
    file: str
    line: int | None
    message: str
    level: Literal["error", "warning", "skipped"] = "error"


class _Unreadable(Exception):
    """An index that is not UTF-8 text."""


def _read(path: Path) -> str:
    """The UTF-8 text of ``path``.

    Raises
    ------
    _Unreadable
        When ``path`` is not UTF-8 text.
    """
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise _Unreadable(str(path)) from error


def _prose_lines(text: str) -> list[tuple[int, str]]:
    """The (line number, text) of each line outside a code fence.

    A fence opens on 0-3 spaces then 3+ backticks or tildes, and closes only on
    a line of the same character at least as long, with nothing after it.
    """
    lines = []
    fence = ""  # the opening fence while inside a code block, else ""
    for number, line in enumerate(text.splitlines(), start=1):
        opener = _FENCE.match(line)
        if opener:
            mark = opener.group(1)
            if not fence:
                fence = mark
            elif (
                mark[0] == fence[0]
                and len(mark) >= len(fence)
                and not line.strip()[len(mark) :]
            ):
                fence = ""
            continue
        if not fence:
            lines.append((number, line))
    return lines


def _target(raw: str) -> str:
    """A link target as a file path: brackets, anchor and query dropped, percent-decoded."""
    target = raw[1:-1] if raw.startswith("<") and raw.endswith(">") else raw
    target = target.split("#", 1)[0].split("?", 1)[0]
    return unquote(target)


def _entries(index: Path) -> list[tuple[int, str, str]]:
    """The (line, target, link text) of each entry in ``index``, by the format in the module docstring.

    Raises
    ------
    _Unreadable
        When ``index`` is not UTF-8 text.
    """
    found = []
    folder = index.parent.resolve()
    for number, text in _prose_lines(_read(index)):
        match = _ENTRY.match(text)
        if not match:
            continue
        target = _target(match.group(2))
        if not target or target.startswith(("/", "mailto:")) or "://" in target:
            continue
        if not (index.parent / target).resolve().is_relative_to(folder):
            continue
        found.append((number, target, match.group(1)))
    return found


def _rel(root: Path, path: Path) -> str:
    """``path`` relative to ``root``, with forward slashes, as findings name files."""
    return path.relative_to(root).as_posix()


def _visible(folder: Path, path: Path) -> bool:
    """True when no part of ``path`` below ``folder`` is hidden."""
    return not any(part.startswith(".") for part in path.relative_to(folder).parts)


def _check_index(
    root: Path,
    index: Path,
    members: list[Path],
    missing_ok: frozenset[Path] = frozenset(),
) -> list[Finding]:
    """Findings for one index: members it does not list, and entries with no file.

    An entry linking a path in ``missing_ok`` (a folder index already reported
    missing) is not reported again.
    """
    try:
        entries = _entries(index)
    except _Unreadable:
        return [Finding("index", _rel(root, index), None, "index is not UTF-8 text")]
    findings = []
    listed = set()
    for line, target, _ in entries:
        path = (index.parent / target).resolve()
        listed.add(path)
        if not path.exists() and path not in missing_ok:
            findings.append(
                Finding(
                    "index",
                    _rel(root, index),
                    line,
                    f"entry links {target}, which does not exist",
                )
            )
    for member in members:
        if member.resolve() not in listed:
            findings.append(
                Finding(
                    "index",
                    _rel(root, member),
                    None,
                    f"not listed in {_rel(root, index)}",
                )
            )
    return findings


def _section_concepts(section: Path) -> list[Path]:
    """The concepts a section's index must list: every visible page, or each prototype's README.md."""
    if section.name == "prototypes":
        return sorted(
            p / "README.md"
            for p in section.iterdir()
            if not p.name.startswith(".") and (p / "README.md").is_file()
        )
    return sorted(
        p
        for p in section.rglob("*.md")
        if p.name not in RESERVED and _visible(section, p)
    )


def _concept_entry(section: Path, page: Path) -> str:
    """``page``'s entry in its section index: title and description from its front matter.

    A page without a ``title`` is named by its file (a prototype by its
    folder). A deprecated decision whose body holds the
    "> Superseded by [ADR N](...)" line supersede writes under its title, its
    older "- YYYY-MM-DD: superseded by [ADR N](...)." line under
    ## Corrections, or an older record's "Superseded by [ADR N](...)" line,
    gets " (superseded by ADR N)" after its description, unless the
    description already opens with "Superseded by ADR N.", as supersede and
    ``kmctl check --fix`` write it.
    """
    rel = page.relative_to(section).as_posix()
    try:
        meta, body = split_front_matter(_read(page))
    except (_Unreadable, BadFrontMatter):
        meta, body = (
            {},
            "",
        )  # the okf validator reports front matter that does not parse
    title = field(meta, "title")
    if not isinstance(title, str) or not title.strip():
        title = page.parent.name if page.name == "README.md" else page.stem
    description = field(meta, "description")
    entry = index_entry(title, rel, description if isinstance(description, str) else "")
    superseded = _SUPERSEDED.findall(body)
    if (
        section.name == "decisions"
        and field(meta, "status") == DEPRECATED
        and superseded
        and not str(description or "").startswith(
            f"Superseded by ADR {superseded[-1]}."
        )
    ):
        entry += f" (superseded by ADR {superseded[-1]})"
    return entry


def section_index(section: Path) -> str:
    """The text ``kmctl check --fix`` writes to ``section``'s index.md.

    It keeps the index's lines above its first list item, such as the
    heading, without git's conflict lines, then lists one entry per concept
    in path order (see ``_concept_entry``). In decisions/, the deprecated
    records come last, after a blank line and ``## Superseded``, so a reader
    sees the live decisions apart. Anything below the first list item is
    rebuilt, so a merge conflict or a union merge's leftovers there are gone.
    A missing or unreadable index gets the heading the ``new`` tool writes.
    ``kmctl check`` judges only which entries an index lists, so an index in
    the old flat order still passes.
    """
    header = [f"# {section.name.capitalize()}"]
    index = section / "index.md"
    try:
        text = _read(index) if index.is_file() else ""
    except _Unreadable:
        text = ""
    if text.strip():
        prose = dict(_prose_lines(text))
        kept = []
        for number, line in enumerate(text.splitlines(), start=1):
            if number in prose and _ITEM.match(line):
                break
            if not _CONFLICT.match(line):
                kept.append(line)
        if SUPERSEDED_HEADING in kept:
            # Every entry sat under the heading: it is rebuilt below.
            kept = kept[: kept.index(SUPERSEDED_HEADING)]
        if any(line.strip() for line in kept):
            header = kept
    live: list[str] = []
    old: list[str] = []
    for page in _section_concepts(section):
        replaced = section.name == "decisions" and _deprecated(page)
        (old if replaced else live).append(_concept_entry(section, page))
    lines = header + live
    if old:
        lines += ([""] if lines[-1].strip() else []) + [SUPERSEDED_HEADING, ""] + old
    return "\n".join(lines) + "\n"


def _deprecated(page: Path) -> bool:
    """True when ``page``'s front matter says ``status: deprecated``."""
    try:
        meta, _ = split_front_matter(_read(page))
    except (_Unreadable, BadFrontMatter):
        return False
    return field(meta, "status") == DEPRECATED


def fix_okf_indexes(root: Path) -> tuple[list[str], list[str]]:
    """Write each .okf/ section's index.md that is missing or differs from ``section_index``.

    The bundle's own .okf/index.md is left alone.

    Returns
    -------
    tuple[list[str], list[str]]
        The indexes created and the indexes rewritten, relative to ``root``.
    """
    okf = root / ".okf"
    created: list[str] = []
    updated: list[str] = []
    if not okf.is_dir():
        return created, updated
    for section in sorted(okf.iterdir()):
        if not section.is_dir() or section.name.startswith("."):
            continue
        index = section / "index.md"
        text = section_index(section)
        if not index.is_file():
            created.append(_rel(root, index))
        elif index.read_bytes() != text.encode("utf-8"):
            updated.append(_rel(root, index))
        else:
            continue
        index.write_text(text, encoding="utf-8")
    return created, updated


def _decision_names(root: Path, commit: str) -> list[str]:
    """The file names in .okf/decisions/ at ``commit``; none when it has no such folder.

    ``--full-tree`` matters when ``root`` is a subfolder of the git
    repository: without it ls-tree keeps only entries under that subfolder's
    path, which the decisions tree never holds, and lists nothing.
    """
    listed = subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "ls-tree",
            "--full-tree",
            "--name-only",
            f"{commit}:./.okf/decisions",
        ],
        capture_output=True,
        stdin=subprocess.DEVNULL,
        text=True,
        check=False,
    )
    return listed.stdout.splitlines() if listed.returncode == 0 else []


def base_records(root: Path, base: str) -> tuple[list[str], list[str] | None]:
    """The decision file names at ``base`` and where HEAD split from it, for ``kmctl check --base``.

    Returns
    -------
    tuple[list[str], list[str] | None]
        The file names in .okf/decisions/ at ``base``, and at
        ``git merge-base HEAD base``; the second is None when the two share
        no history.

    Raises
    ------
    ValueError
        When git finds no commit ``base`` in the repository at ``root``.
    """
    found = subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "rev-parse",
            "--verify",
            "--quiet",
            f"{base}^{{commit}}",
        ],
        capture_output=True,
        stdin=subprocess.DEVNULL,
        text=True,
        check=False,
    )
    if found.returncode != 0:
        raise ValueError(
            f"git finds no branch or commit {base!r} in {root}; fetch it (for "
            "origin/main, git fetch origin main) or pass one that exists"
        )
    fork = _fork(root, base)
    at_fork = _decision_names(root, fork) if fork is not None else None
    return _decision_names(root, base), at_fork


def _fork(root: Path, base: str) -> str | None:
    """``git merge-base HEAD base``: where this branch split from ``base``; None when they share no history."""
    found = subprocess.run(
        ["git", "-C", str(root), "merge-base", "HEAD", base],
        capture_output=True,
        stdin=subprocess.DEVNULL,
        text=True,
        check=False,
    )
    return found.stdout.strip() if found.returncode == 0 else None


def entry_targets(index: Path) -> list[str]:
    """The target of each entry in ``index``, or none when it is not UTF-8 text."""
    try:
        return [target for _, target, _ in _entries(index)]
    except _Unreadable:
        return []


def links_folder(root_index: Path, folder: Path) -> bool:
    """True when docs/README.md has an entry linking ``folder`` or its README.md."""
    targets = {folder.resolve(), (folder / "README.md").resolve()}
    return any(
        (root_index.parent / t).resolve() in targets for t in entry_targets(root_index)
    )


def _check_folder(root: Path, root_index: Path, folder: Path) -> list[Finding]:
    """Findings for one Diataxis folder: its index, and its link from docs/README.md."""
    index = folder / "README.md"
    findings = []
    if not links_folder(root_index, folder):
        findings.append(
            Finding(
                "index",
                _rel(root, root_index),
                None,
                f"does not link {folder.name}/; add "
                f"'- [{FOLDER_TITLES[folder.name]}]({folder.name}/README.md)'",
                "warning",
            )
        )
    if not index.is_file():
        findings.append(
            Finding(
                "index",
                _rel(root, folder),
                None,
                "folder has no README.md index; run kmctl check --fix",
            )
        )
    elif is_generated(index):
        if _read(index) != folder_index(folder):
            findings.append(
                Finding(
                    "index",
                    _rel(root, index),
                    None,
                    "index does not match the pages in its folder; run kmctl check --fix",
                )
            )
    else:
        findings.append(
            Finding(
                "index",
                _rel(root, index),
                None,
                "hand-written index: kmctl does not manage it, so kmctl check --fix "
                "leaves it alone; delete it to have kmctl generate it",
                "warning",
            )
        )
        findings += _check_index(root, index, folder_pages(folder))
    return findings


def _bad_date(value: object) -> bool:
    return as_datetime(value) is None


def _field_problems(
    description: object, stale_after: object, verified: object, sources: object
) -> list[str]:
    """What is wrong with each docs page front matter field present (not None), by its OKF shape."""
    problems = []
    if description is not None and not isinstance(description, str):
        problems.append("description must be a string")
    if stale_after is not None and _bad_date(stale_after):
        problems.append("stale_after must be a date or a UTC timestamp")
    if verified is not None:
        items = [verified] if isinstance(verified, dict) else verified
        if not isinstance(items, list) or not all(
            isinstance(i, dict)
            and isinstance(i.get("by"), str)
            and not _bad_date(i.get("at"))
            for i in items
        ):
            problems.append("verified must be a list of {by, at} with a date at")
    if sources is not None and (
        not isinstance(sources, list)
        or not all(
            isinstance(i, str)
            or (isinstance(i, dict) and isinstance(i.get("resource"), str))
            for i in sources
        )
    ):
        problems.append("sources must be a list of paths, or of {resource} mappings")
    return problems


def _check_front_matter(root: Path, page: Path) -> list[Finding]:
    """Findings for the front matter of one docs page; a page without any passes."""
    try:
        meta = front_matter(page)
    except BadFrontMatter:
        return [
            Finding(
                "front-matter", _rel(root, page), None, "front matter does not parse"
            )
        ]
    problems = _field_problems(
        field(meta, "description"),
        field(meta, "stale_after"),
        field(meta, "verified"),
        field(meta, "sources"),
    )
    return [Finding("front-matter", _rel(root, page), None, p) for p in problems]


def check_docs(root: Path) -> list[Finding]:
    """Check docs/: each Diataxis folder's index, docs/README.md, and each page's front matter."""
    docs = root / "docs"
    if not docs.is_dir():
        return [
            Finding("index", "docs/", None, "skipped docs/: no docs/ folder", "skipped")
        ]
    index = docs / "README.md"
    if not index.is_file():
        return [
            Finding("index", "docs/README.md", None, "docs/ has no README.md index")
        ]
    folders = diataxis_folders(root)
    findings = []
    for folder in folders:
        findings += _check_folder(root, index, folder)
    pages = sorted(p for p in docs.rglob("*.md") if p != index and _visible(docs, p))
    others = [p for p in pages if not any(p.is_relative_to(f) for f in folders)]
    missing = frozenset(
        (f / "README.md").resolve() for f in folders if not (f / "README.md").is_file()
    )
    findings += _check_index(root, index, others, missing)
    for page in pages:
        if page.name != "README.md":
            findings += _check_front_matter(root, page)
    return findings


def check_docs_started(root: Path) -> list[Finding]:
    """Warn when the bundle has grown past what kmctl init writes and docs/ has no page in a Diataxis folder (#135).

    A warning, never an error: not every project has something a user runs,
    and ``--strict`` turns it into a failure as it does every warning.
    """
    if not docs_unstarted(root):
        return []
    loose = len(loose_pages(root))
    outside = f" ({loose} pages outside the Diataxis folders)" if loose else ""
    return [
        Finding(
            "docs-empty",
            "docs/",
            None,
            f"docs/ has no page for people who use the project{outside}; when "
            "the project has something a user can run, call or configure, write "
            "a page with kmctl's new tool, kind doc, in tutorials, how-to, "
            "reference or explanation",
            "warning",
        )
    ]


def check_okf(root: Path, base: str | None = None) -> list[Finding]:
    """Check the root index lists every section and root concept, each section its concepts, and decision numbers.

    With ``base``, a decision whose number the branch added since it split
    from that commit also fails when the commit gives the number to another
    file (see ``_check_decisions``).

    Raises
    ------
    ValueError
        When ``base`` is given and git finds no such commit.
    """
    base_names, fork_names = (
        base_records(root, base) if base is not None else (None, None)
    )
    okf = root / ".okf"
    if not okf.is_dir():
        return [
            Finding("index", ".okf/", None, "skipped .okf/: no .okf/ folder", "skipped")
        ]
    root_index = okf / "index.md"
    if not root_index.is_file():
        return [Finding("index", ".okf/index.md", None, ".okf/ has no index.md")]
    sections = sorted(
        p for p in okf.iterdir() if p.is_dir() and not p.name.startswith(".")
    )
    root_concepts = sorted(p for p in okf.glob("*.md") if p.name not in RESERVED)
    findings = _check_index(root, root_index, root_concepts)
    try:
        linked: set[Path] | None = {
            (okf / t).resolve() for _, t, _ in _entries(root_index)
        }
    except _Unreadable:
        linked = None  # already reported once; do not report every section as unlinked
    for section in sections:
        targets = {section.resolve(), (section / "index.md").resolve()}
        if linked is not None and not targets & linked:
            findings.append(
                Finding(
                    "index",
                    _rel(root, section),
                    None,
                    "section is not linked from .okf/index.md",
                )
            )
        index = section / "index.md"
        if not index.is_file():
            findings.append(
                Finding("index", _rel(root, section), None, "section has no index.md")
            )
            continue
        findings += _check_index(root, index, _section_concepts(section))
        if section.name == "decisions":
            findings += _check_decisions(root, section, base, base_names, fork_names)
    return findings


def _move(record: Path, number: str, to: int) -> str:
    """The call to kmctl's ``mv`` MCP tool that gives decision ``record`` the number ``to``."""
    stem = record.stem
    return (
        f"kmctl's mv tool (old decisions/{stem}, "
        f"new decisions/{to:04d}{stem[len(number) :]})"
    )


def _on_base(base_names: list[str] | None) -> dict[str, list[str]]:
    """The decision file names in ``base_names``, by number."""
    on_base: dict[str, list[str]] = {}
    for name in base_names or []:
        if match := _RECORD.fullmatch(name):
            on_base.setdefault(match.group(1), []).append(name)
    return on_base


def _renumbers(
    numbered: dict[str, list[Path]],
    base_names: list[str] | None,
    fork_names: list[str] | None,
) -> tuple[dict[Path, int], int]:
    """The branch's records that must move, each with its new number, and the next number free after them.

    A record moves when the branch added it and the base gives its number to
    another file (see ``_check_decisions``); each takes the next number free
    in both the working tree and the base. A clash that names no side, such
    as two records new on the branch, moves nothing.
    """
    on_base = _on_base(base_names)
    free = max((int(number) for number in [*numbered, *on_base]), default=0) + 1
    targets: dict[Path, int] = {}
    at_fork = {
        match.group(1)
        for name in fork_names or []
        if (match := _RECORD.fullmatch(name))
    }
    for number, same in sorted(numbered.items()):
        for record in same:
            taken = [n for n in on_base.get(number, []) if n != record.name]
            if len(same) == 1:
                # Before the merge: the branch added this number and the base took it.
                added = fork_names is not None and number not in at_fork
            else:
                # After the merge: the record the base lacks is the branch's.
                added = base_names is not None and record.name not in base_names
            if added and taken:
                targets[record] = free
                free += 1
    return targets, free


def decision_renumbers(root: Path, base: str) -> list[tuple[str, str]]:
    """The decision moves that end each number clash with ``base``, as (old id, new id) for kmctl's ``mv``.

    These are the moves ``kmctl check --base`` names: the branch's record
    whose number ``base`` gave to another file, before or after ``base`` is
    merged in, to the next number free on both sides.

    Raises
    ------
    ValueError
        When git finds no commit ``base``.
    """
    section = root / ".okf" / "decisions"
    base_names, fork_names = base_records(root, base)
    numbered: dict[str, list[Path]] = {}
    for record in sorted(section.glob("*.md")):
        if match := _RECORD.fullmatch(record.name):
            numbered.setdefault(match.group(1), []).append(record)
    targets, _ = _renumbers(numbered, base_names, fork_names)
    moves = []
    for record, to in targets.items():
        number = _RECORD.fullmatch(record.name).group(1)
        stem = record.stem
        moves.append((f"decisions/{stem}", f"decisions/{to:04d}{stem[len(number) :]}"))
    return moves


def _check_decisions(
    root: Path,
    section: Path,
    base: str | None = None,
    base_names: list[str] | None = None,
    fork_names: list[str] | None = None,
) -> list[Finding]:
    """Findings for decision records whose ADR number is not their file's or is another record's, and index entries that misname them.

    A record's ``title`` or ``#`` heading that starts with ``ADR NNNN`` must
    carry the number its file name starts with. No two records may start
    with the same number: two branches that both wrote a decision with the ``new`` tool
    take the same one, and git merges them without a conflict because the
    file names differ. Each such finding names the exact ``mv`` tool call that
    moves a record to the next free number. With ``base`` (its records in
    ``base_names``), the record to move is the one ``base`` lacks, and the
    number is the next one free in both the working tree and ``base``.
    Before the merge, a record fails when the branch added its number (no
    record held it in ``fork_names``, at ``git merge-base HEAD base``) and
    ``base`` gives that number to a file; a rename that keeps the number,
    on either side, is no clash. The section index's entry
    for a record must read the record's title, or just ``ADR NNNN``; a title
    that starts with the wrong ``ADR NNNN`` counts, and is suggested, with
    the file's number in its place. A record
    whose front matter does not parse is the okf validator's to report.
    """
    findings = []
    records: dict[Path, tuple[str, str | None]] = {}
    numbered: dict[str, list[Path]] = {}
    for record in sorted(section.glob("*.md")):
        match = _RECORD.fullmatch(record.name)
        if not match:
            continue
        number = match.group(1)
        numbered.setdefault(number, []).append(record)
        try:
            text = _read(record)
            meta, body = split_front_matter(text)
        except (_Unreadable, BadFrontMatter):
            continue
        title = field(meta, "title")
        title = title if isinstance(title, str) else None
        adr = _ADR.match(title or "")
        wanted = f"ADR {number}{title[adr.end() :]}" if title and adr else title
        records[record.resolve()] = (number, wanted)
        offset = text[: len(text) - len(body)].count("\n")
        heading = next(
            (
                (offset + n, line[2:].strip())
                for n, line in _prose_lines(body)
                if line.startswith("# ")
            ),
            (None, None),
        )
        for name, line, value in (("title", None, title), ("# heading", *heading)):
            adr = _ADR.match(value or "")
            if adr and adr.group(1) != number:
                findings.append(
                    Finding(
                        "decision",
                        _rel(root, record),
                        line,
                        f"{name} says ADR {adr.group(1)}, but the file is number "
                        f"{number}; make it ADR {number}",
                    )
                )
    on_base = _on_base(base_names)
    targets, free = _renumbers(numbered, base_names, fork_names)
    moves = {
        record: _move(record, _RECORD.fullmatch(record.name).group(1), to)
        for record, to in targets.items()
    }
    on_base_names = set(base_names or [])
    for number, same in sorted(numbered.items()):
        for record in same:
            others = ", ".join(r.name for r in same if r != record)
            movers = [r for r in same if r in moves]
            if len(same) == 1 and record in moves:
                message = (
                    f"number {number} is taken on {base} by "
                    f"{', '.join(on_base[number])}; move this branch's record to the "
                    f"next number free on both sides with {moves[record]}"
                )
            elif len(same) == 1:
                continue
            elif record in moves:
                message = (
                    f"number {number} is also the number of {others}; {base} lacks "
                    "this record, so move it to the next number free on both sides "
                    f"with {moves[record]}"
                )
            elif movers:
                message = (
                    f"number {number} is also the number of {others}; {base} lacks "
                    f"{movers[0].name}, so move that one to the next number free on "
                    f"both sides with {moves[movers[0]]}"
                )
            elif base is not None and not any(r.name in on_base_names for r in same):
                message = (
                    f"number {number} is also the number of {others}; both records "
                    "are new on this branch, so either one may move to the next "
                    f"number free on both sides, this one with {_move(record, number, free)}"
                )
            else:
                message = (
                    f"number {number} is also the number of {others}; if this branch "
                    "added this record, move it to the next free number with "
                    f"{_move(record, number, free)}; kmctl check --base origin/main "
                    "says which record the branch added"
                )
            findings.append(Finding("decision", _rel(root, record), None, message))
    index = section / "index.md"
    try:
        entries = _entries(index)
    except _Unreadable:
        return findings  # _check_index already reported it
    for line, target, text in entries:
        found = records.get((section / target).resolve())
        if found is None:
            continue
        number, title = found
        short = f"ADR {number}"
        if text == short or (title and text == link_text(title)):
            continue
        fix = (
            f"the record's title, '{link_text(title)}', or '{short}'"
            if title
            else f"'{short}'"
        )
        findings.append(
            Finding(
                "index",
                _rel(root, index),
                line,
                f"entry for {target} reads '{text}'; make it {fix}",
            )
        )
    return findings


def _comparable(body: str) -> list[tuple[int, str]]:
    """The non-blank lines of a decision's ``body``, each from 1, as a rewrite check compares them.

    Whitespace runs read as one space, and a link's target and the ``ADR
    NNNN`` in its text are left out, so the link rewrites the ``mv`` tool makes
    compare equal.
    """
    lines = []
    for number, line in enumerate(body.split("\n"), start=1):
        flat = " ".join(line.split())
        if not flat:
            continue
        flat = _LINK_PARTS.sub(lambda m: f"[{_ADR_NUMBER.sub('ADR', m[1])}]()", flat)
        lines.append(
            (number, _REF_DEF.sub(lambda m: m[0][: m.start(1) - m.start()], flat))
        )
    return lines


def check_rewrites(root: Path, base: str) -> list[Finding]:
    """One warning for each accepted decision whose existing text this branch changed since it split from ``base``.

    An accepted record keeps its text as written (ADR 0071): a stale fact
    gets a dated line under ``## Corrections``, one line per fact, and a
    changed decision gets a superseding record. So a record that was
    ``status: stable`` at ``git merge-base HEAD base``, and whose body has a
    line there that the working tree changed or removed, gets a warning at
    the first such line. Lines added anywhere, front matter, a record that
    was a draft or is gone, and link targets (the ``mv`` tool) are not compared.
    The finding is a warning, so ``kmctl check`` still passes.
    """
    section = root / ".okf" / "decisions"
    fork = _fork(root, base)
    if fork is None or not section.is_dir():
        return []
    findings = []
    for name in _decision_names(root, fork):
        record = section / name
        if not _RECORD.fullmatch(name) or not record.is_file():
            continue
        old = subprocess.run(
            ["git", "-C", str(root), "show", f"{fork}:./.okf/decisions/{name}"],
            capture_output=True,
            stdin=subprocess.DEVNULL,
            text=True,
            check=False,
        )
        try:
            old_meta, old_body = split_front_matter(old.stdout)
            text = _read(record)
            _, body = split_front_matter(text)
        except (_Unreadable, BadFrontMatter):
            continue
        if old.returncode != 0 or field(old_meta, "status") != STABLE:
            continue
        before, after = _comparable(old_body), _comparable(body)
        matcher = SequenceMatcher(
            None, [t for _, t in before], [t for _, t in after], autojunk=False
        )
        changed = [
            (j1, i2 - i1)
            for op, i1, i2, j1, _ in matcher.get_opcodes()
            if op in ("replace", "delete")
        ]
        if not changed:
            continue
        offset = text[: len(text) - len(body)].count("\n")
        first = after[min(changed[0][0], len(after) - 1)][0] if after else 1
        count = sum(n for _, n in changed)
        findings.append(
            Finding(
                "rewrite",
                _rel(root, record),
                offset + first,
                f"changes {count} line{'s' if count > 1 else ''} this accepted "
                f"decision had where this branch split from {base}; keep its text "
                "as written: give each stale fact a dated line under "
                "`## Corrections` (`- YYYY-MM-DD: <fact>.`), one line per stale "
                "fact, and for a changed decision write a "
                "superseding record (kmctl's new tool, then its supersede tool)",
                "warning",
            )
        )
    return findings


def check_prototypes(root: Path) -> list[Finding]:
    """Check that every folder directly under .okf/prototypes/ has a README.md concept.

    Folders below a prototype (its scripts or results) are not prototypes.
    """
    prototypes = root / ".okf" / "prototypes"
    if not prototypes.is_dir():
        return []
    return [
        Finding(
            "prototype", _rel(root, folder), None, "prototype folder has no README.md"
        )
        for folder in sorted(prototypes.iterdir())
        if folder.is_dir()
        and not folder.name.startswith(".")
        and not (folder / "README.md").is_file()
    ]


def _links(page: Path, skip_entries: bool = False) -> list[tuple[int, str]]:
    """The (line, target) of each markdown link outside code, with URLs and bare anchors left out.

    With ``skip_entries``, the one link per index entry that the index check
    already reports (see ``_entries``) is left out; every other link is kept.
    """
    found = []
    entries = (
        {number: target for number, target, _ in _entries(page)} if skip_entries else {}
    )
    for number, text in _prose_lines(_read(page)):
        skip = entries.get(number)
        prose = _CODE_SPAN.sub("", text)
        definition = _REF_DEF.match(prose)
        raws = _LINK.findall(prose) + ([definition.group(1)] if definition else [])
        for raw in raws:
            target = _target(raw)
            if skip is not None and target == skip:
                skip = None  # only the entry's own link belongs to the index check
                continue
            if target and "://" not in target and not target.startswith("mailto:"):
                found.append((number, target))
    return found


def check_links(root: Path) -> list[Finding]:
    """Check that every link in docs/ and .okf/ resolves to a file or folder that exists.

    A relative link resolves from the page's folder. A ``/`` link resolves
    from the repository root in docs/, as GitHub renders it, and from the
    bundle root in .okf/ (OKF section 6.1). OKF tolerates a missing target
    so a bundle can travel without every concept; in a repository the target
    is in the same tree, so a missing one fails here. An index entry's own
    link is left to the index check, which already reports it. A ``log.md``
    in .okf/ is not checked: it is append-only, so a broken link there
    cannot be fixed.
    """
    findings = []
    for folder in (root / "docs", root / ".okf"):
        if not folder.is_dir():
            continue
        bundle = folder.name == ".okf"
        base = folder if bundle else root
        indexes = (
            {folder / "index.md", *(p / "index.md" for p in folder.iterdir())}
            if bundle
            else {folder / "README.md"}
        )
        for page in sorted(p for p in folder.rglob("*.md") if _visible(folder, p)):
            if bundle and page.name == "log.md":
                continue
            try:
                links = _links(page, skip_entries=page in indexes)
            except _Unreadable:
                continue  # the index check reports unreadable files
            for line, target in links:
                if target.startswith("/"):
                    resolved = (base / target.lstrip("/")).resolve()
                else:
                    resolved = (page.parent / target).resolve()
                if not resolved.exists():
                    findings.append(
                        Finding(
                            "link",
                            _rel(root, page),
                            line,
                            f"link to {target} does not exist",
                        )
                    )
    return findings


def check_summary(root: Path) -> list[Finding]:
    """Check that the bundle summary's body fits ``WORD_LIMIT``.

    A body over the limit is a warning: a summary a few words long is a
    reason to cut, not to fail CI. Nothing checks that the summary is
    current: the agent updates it when a change makes it wrong (ADR 0069).
    """
    path = root / SUMMARY
    if not path.is_file():
        return []
    try:
        words = body_words(_read(path))
    except _Unreadable:
        return [Finding("summary", SUMMARY, None, "summary is not UTF-8 text")]
    if words <= WORD_LIMIT:
        return []
    return [
        Finding(
            "summary",
            SUMMARY,
            None,
            f"body has {words} words, over the limit of {WORD_LIMIT}; "
            "cut it, and link down to the concepts for the detail",
            "warning",
        )
    ]


def _fork_of(root: Path, base: str, why: str) -> str:
    """``git merge-base HEAD base``, refusing when there is none.

    Raises
    ------
    ValueError
        When git finds no commit where HEAD split from ``base``, as in a
        shallow clone; ``why`` says what kmctl then cannot tell.
    """
    fork = _fork(root, base)
    if fork is None:
        raise ValueError(
            f"git finds no commit where HEAD split from {base!r}, so it cannot "
            f"tell {why}; fetch the base and full history "
            "(git fetch --unshallow origin, or git fetch origin main for "
            "origin/main) or pass a base HEAD shares history with"
        )
    return fork


def decision_words(text: str) -> int:
    """How many words count toward a decision's length in ``text``, the record.

    Words outside the front matter count, up to the first ``## Supersedes``,
    ``## Corrections`` or ``## Correction`` heading, without HTML comments.

    Raises
    ------
    BadFrontMatter
        When the front matter does not parse.
    """
    _, body = split_front_matter(text.replace("\r\n", "\n"))
    body = body.removeprefix("\n---")
    later = _LATER.search(body)
    if later is not None:
        body = body[: later.start()]
    return len(_COMMENT.sub(" ", body).split())


def _length_finding(
    rel: str, line: int | None, what: str, count: int, caps: tuple[int, int], fix: str
) -> list[Finding]:
    """A ``decision-length`` warning for ``count`` words of ``what``, or none within the caps."""
    if count <= caps[0]:
        return []
    # Over either cap is a warning, never an error: length alone must not
    # fail a pull request (the operator, 2026-12-01: "that just creates
    # additional drag").
    level: Literal["error", "warning"] = "warning"
    cap = caps[1] if count > caps[1] else caps[0]
    return [
        Finding(
            "decision-length",
            rel,
            line,
            f"{what} has {count} words, over the {cap}-word cap for a new "
            f"decision record; {fix}",
            level,
        )
    ]


def check_decision_lengths(root: Path, base: str | None = None) -> list[Finding]:
    """A warning for each decision record a change adds whose body or ``description`` is too long.

    The body may hold ``BODY_CAPS[0]`` words before a warning, and one over
    ``BODY_CAPS[1]`` names that cap instead; the ``description`` likewise
    ``DESCRIPTION_CAPS`` (see ``decision_words``). Length is never an error. Only a new record is
    checked, so an existing one never fails, however it is edited: with
    ``base``, one whose file was added since ``git merge-base HEAD base``;
    without, one untracked or added since HEAD; outside git, every record.

    Raises
    ------
    ValueError
        When ``base`` is given and git finds no commit where HEAD split from it.
    """
    section = root / ".okf" / "decisions"
    if not section.is_dir():
        return []
    since = (
        _fork_of(root, base, "which decision records this branch adds")
        if base is not None
        else None
    )
    added = added_files(root, since)
    findings = []
    for record in sorted(section.glob("*.md")):
        rel = _rel(root, record)
        if not _RECORD.fullmatch(record.name) or (
            added is not None and rel not in added
        ):
            continue
        try:
            text = _read(record)
            meta, _ = split_front_matter(text)
            words = decision_words(text)
        except (_Unreadable, BadFrontMatter):
            continue  # the index check and the okf validator report these
        findings += _length_finding(rel, None, "body", words, BODY_CAPS, _CUT)
        description = field(meta, "description")
        line = next(
            (
                i
                for i, row in enumerate(text.splitlines(), 1)
                if row.startswith("description:")
            ),
            None,
        )
        findings += _length_finding(
            rel,
            line,
            "description",
            len(str(description or "").split()),
            DESCRIPTION_CAPS,
            "cut it to one short sentence that states the decision",
        )
    return findings


def check_unfilled_decisions(root: Path, base: str | None = None) -> list[Finding]:
    """One error for each decision record, a draft or one a change adds, that is not filled in.

    ``kmctl.accept.unfilled`` says what is missing: an empty section or a
    ``TODO``, ``TBD`` or ``FIXME`` line. A record is new as for
    ``check_decision_lengths``; an accepted record that is not new is never
    checked, so its old text never fails.

    Raises
    ------
    ValueError
        When ``base`` is given and git finds no commit where HEAD split from it.
    """
    # Imported here: kmctl.accept imports kmctl.supersede, which imports this module.
    from kmctl.accept import unfilled

    section = root / ".okf" / "decisions"
    if not section.is_dir():
        return []
    since = (
        _fork_of(root, base, "which decision records this branch adds")
        if base is not None
        else None
    )
    added = added_files(root, since)
    findings = []
    for record in sorted(section.glob("*.md")):
        rel = _rel(root, record)
        if not _RECORD.fullmatch(record.name):
            continue
        try:
            text = _read(record)
            meta, _ = split_front_matter(text)
        except (_Unreadable, BadFrontMatter):
            continue  # the index check and the okf validator report these
        if field(meta, "status") != DRAFT and added is not None and rel not in added:
            continue
        findings += [
            Finding(
                "decision-unfilled",
                rel,
                None,
                f"{missing}; fill the record in before it is accepted",
            )
            for missing in unfilled(text)
        ]
    return findings


def check_decision_comments(root: Path, base: str | None = None) -> list[Finding]:
    """One error for each HTML comment outside code in a written decision record a change adds.

    A written record is one that is not a draft. The comments ``new`` writes
    are tips for writing a draft, and ``kmctl accept`` removes every one, so
    a record that is accepted, or written stable, should hold none. A record
    is new as for ``check_decision_lengths``; a record already merged keeps
    its old text and never fails, and a draft still needs the tips.

    Raises
    ------
    ValueError
        When ``base`` is given and git finds no commit where HEAD split from it.
    """
    # Imported here: kmctl.accept imports kmctl.supersede, which imports this module.
    from kmctl.accept import comment_lines

    section = root / ".okf" / "decisions"
    if not section.is_dir():
        return []
    since = (
        _fork_of(root, base, "which decision records this branch adds")
        if base is not None
        else None
    )
    added = added_files(root, since)
    findings = []
    for record in sorted(section.glob("*.md")):
        rel = _rel(root, record)
        if not _RECORD.fullmatch(record.name) or (
            added is not None and rel not in added
        ):
            continue
        try:
            text = _read(record)
            meta, _ = split_front_matter(text)
        except (_Unreadable, BadFrontMatter):
            continue  # the index check and the okf validator report these
        if field(meta, "status") == DRAFT:
            continue
        findings += [
            Finding(
                "decision-comment",
                rel,
                line,
                "a written decision record holds no HTML comments; delete this "
                "one (kmctl accept removes them when it accepts a draft)",
            )
            for line in comment_lines(text)
        ]
    return findings


def check_drafts(root: Path, base: str | None = None) -> list[Finding]:
    """One error for each decision record that no person has accepted yet.

    A draft is a choice written down but not yet accepted (ADR 0031). Before
    a pull request is reviewed, its author accepts each draft with
    ``kmctl accept`` or deletes it (ADR 0050). A record whose front
    matter does not parse is the okf validator's to report.

    With ``base``, only a draft the branch adds fails: one whose file is not
    in .okf/decisions/ at ``git merge-base HEAD base``. A draft already
    there never fails, even when the branch edits it (ADR 0072).

    A record the change adds whose status is not draft and that has no
    ``verified`` entry naming a person fails too (check name
    ``unaccepted``): its status was written stable, by an agent or by hand,
    but nobody accepted it. Added means added since the fork with ``base``
    and since HEAD without, or untracked; a rename, as ``mv`` makes, is not
    an add, and nothing outside git is, so the records a repository already
    holds are never judged.

    Raises
    ------
    ValueError
        When ``base`` is given and git finds no commit where HEAD split from
        it, as in a shallow clone; it never falls back to every draft.
    """
    on_base: set[str] = set()
    fork: str | None = None
    if base is not None:
        fork = _fork_of(root, base, "which drafts this branch adds")
        on_base = set(_decision_names(root, fork))
    added = added_files(root, fork) or set()
    section = root / ".okf" / "decisions"
    findings = []
    for record in sorted(section.glob("*.md")) if section.is_dir() else []:
        match = _RECORD.fullmatch(record.name)
        if not match or record.name in on_base:
            continue
        try:
            text = _read(record)
            meta, _ = split_front_matter(text)
        except (_Unreadable, BadFrontMatter):
            continue
        number = int(match.group(1))
        status = field(meta, "status")
        if status != DRAFT and (
            _rel(root, record) not in added or by_person(field(meta, "verified"))
        ):
            continue
        line = next(
            (
                i
                for i, row in enumerate(text.splitlines(), 1)
                if row.startswith("status:")
            ),
            None,
        )
        if status == DRAFT:
            name, problem = DRAFT, "decision is still a draft"
        else:
            name = "unaccepted"
            problem = (
                f"decision has status {status or 'none'} but no verified entry "
                "naming a person, so nobody accepted it; never set status by hand"
            )
        findings.append(
            Finding(
                name,
                record.relative_to(root).as_posix(),
                line,
                f"{problem}. Its author accepts it by committing the suggestion "
                f"kmctl's CI action posts on the pull request, or with kmctl accept "
                f"{number} (an agent runs it only once they say yes); or delete it "
                "and its index entry",
            )
        )
    return findings


def check_related(root: Path) -> list[Finding]:
    """An error for each ``related`` entry of a decision that is not a path from .okf/ with a leading ``/`` to a file or folder that exists inside .okf/ (ADR 0083)."""
    okf = (root / ".okf").resolve()
    section = root / ".okf" / "decisions"
    findings = []
    for record in sorted(section.glob("*.md")) if section.is_dir() else []:
        try:
            text = _read(record)
            meta, _ = split_front_matter(text)
        except (_Unreadable, BadFrontMatter):
            continue  # the index check reports these
        entries = field(meta, "related")
        if entries is None:
            continue
        rel = record.relative_to(root).as_posix()
        if not isinstance(entries, list):
            findings.append(
                Finding(RELATED, rel, None, f"{RELATED} is not a list of paths")
            )
            continue
        rows = text.splitlines()
        for entry in entries:
            line = next((i for i, row in enumerate(rows, 1) if str(entry) in row), None)
            if not isinstance(entry, str) or not entry.startswith("/"):
                why = "is not a path from .okf/ with a leading /"
            elif not (target := (okf / entry.lstrip("/")).resolve()).exists():
                why = "does not exist"
            elif target == okf or not target.is_relative_to(okf):
                why = "is not a concept inside .okf/"
            else:
                continue
            findings.append(
                Finding(
                    RELATED,
                    rel,
                    line,
                    f"{RELATED} entry {entry} {why}; write it as "
                    "/decisions/NNNN-slug.md, or drop it",
                )
            )
    return findings


#: A link to a decision record in a ``## Supersedes`` bullet: its target in group 1.
_ADR_LINK = re.compile(r"\[ADR \d+\]\(([^)\s]+)\)")
#: A ``## Supersedes`` bullet that replaces only a part of a record.
_PART = re.compile(r"^\s*[-*+]\s+The .+? of \[ADR \d+\]\(")


def check_supersedes(root: Path) -> list[Finding]:
    """An error for each ``## Supersedes`` bullet whose link does not resolve, or whose whole record is not deprecated.

    supersede writes one bullet per record a decision replaces,
    ``- [ADR N](file): <reason>.``, and sets that record's status to
    deprecated; a bullet written by hand, or a record restored by hand,
    can break either half. A part bullet, ``- The <part> of [ADR N](file):
    <reason>.``, needs only a link that resolves, since the rest of that
    record may still hold.
    """
    section = root / ".okf" / "decisions"
    if not section.is_dir():
        return []
    fix = (
        "call the supersede tool of kmctl's MCP server with old, new and a "
        "reason, which deprecates the old record and writes the bullet"
    )
    findings = []
    for record in sorted(section.glob("*.md")):
        if not _RECORD.fullmatch(record.name):
            continue
        try:
            lines = _read(record).splitlines()
        except _Unreadable:
            continue
        inside, fence = False, False
        for number, line in enumerate(lines, start=1):
            if _FENCE.match(line):
                fence = not fence
            if fence:
                continue
            if line.startswith("## "):
                inside = line.rstrip() == f"## {SUPERSEDES}"
                continue
            if not inside or not _ITEM.match(line):
                continue
            rel = _rel(root, record)
            links = _ADR_LINK.findall(line)
            if not links:
                findings.append(
                    Finding(
                        "supersedes",
                        rel,
                        number,
                        "this ## Supersedes bullet links no record; write it as "
                        "- [ADR N](file): <reason>., or " + fix,
                    )
                )
                continue
            # The first link is the record replaced; the reason may link others.
            for href in links[:1]:
                target = (record.parent / unquote(href.split("#")[0])).resolve()
                if not target.is_file():
                    findings.append(
                        Finding(
                            "supersedes",
                            rel,
                            number,
                            f"this ## Supersedes bullet links {href}, which does "
                            "not exist; link the record this one replaces",
                        )
                    )
                    continue
                try:
                    status = field(front_matter(target), "status")
                except BadFrontMatter:
                    continue  # the okf validator reports front matter that does not parse
                # A part bullet replaces only part of the record, which may still hold.
                if status != DEPRECATED and not _PART.match(line):
                    findings.append(
                        Finding(
                            "supersedes",
                            rel,
                            number,
                            f"this ## Supersedes bullet links {href}, whose status "
                            f"is {status or 'none'}, not {DEPRECATED}; {fix}",
                        )
                    )
    return findings


def run_checks(
    root: Path,
    no_drafts: bool = False,
    base: str | None = None,
) -> list[Finding]:
    """Run every knowledge check on the repository at ``root``.

    Parameters
    ----------
    root : Path
        The repository root, holding docs/ and .okf/.
    no_drafts : bool
        Also fail on each decision record that is still a draft; with
        ``base``, only on each draft the branch adds (see ``check_drafts``).
    base : str | None
        A branch or commit, such as ``origin/main``, whose decision numbers a
        record it lacks may not take (see ``_check_decisions``), and since
        whose fork a decision record is new (see ``check_decision_lengths``,
        ``check_unfilled_decisions`` and ``check_decision_comments``).

    Returns
    -------
    list[Finding]
        Every finding, errors, warnings and skipped parts alike, in check order.

    Raises
    ------
    ValueError
        When ``base`` is given and git finds no such commit, or no commit
        where HEAD split from it.
    """
    return (
        check_docs(root)
        + check_docs_started(root)
        + check_okf(root, base)
        + check_prototypes(root)
        + check_summary(root)
        + check_decision_lengths(root, base)
        + check_unfilled_decisions(root, base)
        + check_decision_comments(root, base)
        + check_supersedes(root)
        + check_related(root)
        + check_links(root)
        + (check_drafts(root, base) if no_drafts else [])
        + (check_rewrites(root, base) if base is not None else [])
    )
