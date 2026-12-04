"""Rename one concept in .okf/ and rewrite the links to it in .okf/ and docs/.

A rename stays in the concept's folder, so the concept's own relative links
still resolve. Links are found as ``kmctl check`` finds them (``kmctl.checks``):
outside code fences and code spans, inline or reference-style, with the
anchor kept. ``.okf/log.md`` is history and is never rewritten or
added to (ADR 0066). A decision keeps its number in its file
name, its ``title`` and its ``#`` heading, so a renumbering changes all three,
and the text ``ADR NNNN`` of each link to it.

Lines kmctl does not rewrite, such as a path in ``AGENTS.md``, a skill or a
script, are listed instead, for the person or agent to fix by hand.
"""

import os
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from kmctl.checks import (
    _REF_DEF,
    _TARGET,
    _prose_lines,
    _target,
    _visible,
    decision_renumbers,
)
from kmctl.concepts import ConceptError, slug
from kmctl.kinds import RELATED
from kmctl.summary import SUMMARY, _git

#: A decision's file name: its four-digit number, a dash, then its name.
_NUMBERED = re.compile(r"([0-9]{4})-")
#: An inline link, with the text (group 2) and the target (group 4) apart.
_LINK = re.compile(r"(!?\[)([^\]]*)(\]\()" + _TARGET + r"\)")
#: A code span, kept whole so nothing inside it is rewritten.
_CODE_SPAN = re.compile(r"(`[^`]*`)")
_RESERVED = ("index", "log")
#: The most characters of a line a mention shows; a longer line is cut around the match.
EXCERPT = 160


@dataclass(frozen=True)
class Mention:
    """A line that still names the old concept after the move, which kmctl did not rewrite.

    Attributes
    ----------
    file : str
        The file, from the repository root.
    line : int
        The line number in ``file``, from 1.
    text : str
        The line, without its leading and trailing whitespace; a line longer
        than ``EXCERPT`` characters is cut to that many around the match,
        with ``...`` where it was cut.
    """

    file: str
    line: int
    text: str


@dataclass(frozen=True)
class Moved:
    """What ``mv`` did.

    Attributes
    ----------
    old : str
        The concept's id before the move.
    new : str
        Its id after it.
    path : str
        Its new file (a prototype's folder) from the repository root.
    updated : list[str]
        Each file whose links, title, ``checked.against`` or ``related`` it rewrote, from
        the repository root, sorted; ``.okf/log.md`` is left out.
    mentions : list[Mention]
        The lines, anywhere in the repository but ``.okf/log.md``, that
        still hold the old id or file name (a prototype's ``folder/``) or,
        for a renumbered decision, its old ``ADR NNNN``.
    """

    old: str
    new: str
    path: str
    updated: list[str]
    mentions: list[Mention]


def _clean(cid: str) -> str:
    """``cid`` without a trailing ``.md``."""
    return cid.removesuffix(".md")


def _locate(okf: Path, cid: str) -> Path:
    """The file or prototype folder concept ``cid`` names in ``okf``.

    Raises
    ------
    ConceptError
        When ``cid`` is at the bundle root, names a reserved file, holds an
        empty, ``.`` or ``..`` part, or names no concept.
    """
    parts = cid.split("/")
    if len(parts) == 1:
        raise ConceptError(
            f"{cid!r} is not in a section; the mv tool renames a concept in a "
            "section, such as decisions/0007-use-a-queue, and the summary and "
            "manifesto keep their names"
        )
    if parts[-1] in _RESERVED:
        raise ConceptError(
            f"{cid!r} is a reserved file, not a concept; give a concept's id"
        )
    path = okf / f"{cid}.md"
    if parts[0] == "prototypes" and len(parts) == 2:
        path = okf / cid
    found = (path.is_dir() and (path / "README.md").is_file()) or path.is_file()
    if any(p in ("", ".", "..") or p.startswith(".") for p in parts) or not found:
        raise ConceptError(
            f"no concept {cid!r} in .okf/; give an id as the review_due tool returns "
            "it, such as decisions/0007-use-a-queue"
        )
    return path


def _check_new(okf: Path, old_id: str, new_id: str, old: Path) -> Path:
    """The path concept ``old_id`` moves to as ``new_id``, checked to be free.

    Raises
    ------
    ConceptError
        When ``new_id`` is ``old_id``, leaves its folder, is not kebab-case,
        exists, or, in decisions/, has no number or one another record holds.
    """
    if new_id == old_id:
        raise ConceptError(f"{new_id!r} is the same id as {old_id!r}; give a new one")
    folder = PurePosixPath(old_id).parent.as_posix()
    if PurePosixPath(new_id).parent.as_posix() != folder:
        raise ConceptError(
            f"{new_id!r} is not in {folder}/: a concept must stay in its folder, "
            f"so give {folder}/NAME"
        )
    name = PurePosixPath(new_id).name
    try:
        fixed = slug(name)
    except ConceptError:
        fixed = None
    if fixed != name:
        raise ConceptError(
            f"{name!r} is not kebab-case (lowercase letters, digits and dashes)"
            + (f"; give {fixed!r}" if fixed else "")
        )
    new = old.with_name(name if old.is_dir() else f"{name}.md")
    if new.exists():
        raise ConceptError(
            f"{new.relative_to(okf.parent).as_posix()} already exists; pick another "
            "name, or move that concept first"
        )
    if folder == "decisions":
        number = _NUMBERED.match(name)
        if number is None:
            raise ConceptError(
                f"{name!r} does not start with a four-digit number; a decision's "
                "file name is NNNN-name, such as 0007-use-a-queue"
            )
        taken = [p for p in old.parent.glob(f"{number.group(1)}-*.md") if p != old]
        if taken:
            raise ConceptError(
                f"decision {number.group(1)} is taken by {taken[0].name}; renumber a "
                "run from the lowest free number upward, one mv call at a time"
            )
    return new


def _new_target(
    raw: str, page: Path, base: Path, old: Path, new: Path
) -> tuple[str, bool] | None:
    """``raw``, a link target on ``page``, pointing at ``new``, or None when it does not point at ``old``.

    A ``/`` target resolves from ``base`` and stays a ``/`` target; any
    other resolves from the page's folder. The anchor or query stays, and so
    do angle brackets. The flag is True when the target is ``old`` itself
    rather than a file inside a moved folder.
    """
    target = _target(raw)
    if not target or "://" in target or target.startswith("mailto:"):
        return None
    if target.startswith("/"):
        resolved = (base / target.lstrip("/")).resolve()
    else:
        resolved = (page.parent / target).resolve()
    if resolved == old:
        moved, exact = new, True
    elif old.suffix != ".md" and resolved.is_relative_to(old):
        moved, exact = new / resolved.relative_to(old), False
    else:
        return None
    if target.startswith("/"):
        written = "/" + moved.relative_to(base.resolve()).as_posix()
    else:
        written = Path(os.path.relpath(moved, page.parent.resolve())).as_posix()
    wrapped = raw.startswith("<") and raw.endswith(">")
    inner = raw[1:-1] if wrapped else raw
    cut = min((i for i in (inner.find("#"), inner.find("?")) if i != -1), default=-1)
    written += inner[cut:] if cut != -1 else ""
    return (f"<{written}>" if wrapped else written), exact


def _rewrite(
    text: str,
    page: Path,
    base: Path,
    old: Path,
    new: Path,
    numbers: tuple[str, str] | None,
) -> str:
    """``text``, the page at ``page``, with each link to ``old`` pointing at ``new``.

    With ``numbers`` (old, new), a link to the record itself also has
    ``ADR OLD`` in its text changed to ``ADR NEW``.
    """
    prose = {number for number, _ in _prose_lines(text)}

    def link(match: re.Match[str]) -> str:
        found = _new_target(match.group(4), page, base, old, new)
        if found is None:
            return match.group(0)
        written, exact = found
        label = match.group(2)
        if numbers is not None and exact:
            label = re.sub(rf"\bADR {numbers[0]}\b", f"ADR {numbers[1]}", label)
        start = match.start()
        whole = match.group(0)
        return (
            match.group(1)
            + label
            + whole[match.end(2) - start : match.start(4) - start]
            + written
            + whole[match.end(4) - start :]
        )

    lines = text.splitlines(keepends=True)
    for number, line in enumerate(lines, start=1):
        if number not in prose:
            continue
        parts = _CODE_SPAN.split(line)
        parts[::2] = [_LINK.sub(link, part) for part in parts[::2]]
        if definition := _REF_DEF.match(parts[0]):
            found = _new_target(definition.group(1), page, base, old, new)
            if found is not None:
                start, end = definition.span(1)
                parts[0] = parts[0][:start] + found[0] + parts[0][end:]
        lines[number - 1] = "".join(parts)
    return "".join(lines)


def _renumber(text: str, old_n: str, new_n: str) -> str:
    """``text``, a decision record, with ``ADR OLD`` changed to ``ADR NEW`` in its title and ``#`` heading."""
    pattern = re.compile(rf"\bADR {old_n}\b")
    lines = text.splitlines(keepends=True)
    in_head = bool(lines) and lines[0].rstrip("\n") == "---"
    for i, line in enumerate(lines):
        if in_head and i > 0 and line.rstrip("\n") == "---":
            in_head = False
        elif in_head and line.startswith("title:"):
            lines[i] = pattern.sub(f"ADR {new_n}", line)
        elif not in_head and line.startswith("# "):
            lines[i] = pattern.sub(f"ADR {new_n}", line)
            break
    return "".join(lines)


def _checked(text: str, old_id: str, new_id: str) -> str:
    """``text``, the summary, with ``old_id`` in its front matter list items changed to ``new_id``."""
    end = text.find("\n---", 4)
    if not text.startswith("---\n") or end == -1:
        return text
    head = re.sub(
        rf"^([ \t]*-[ \t]*){re.escape(old_id)}([ \t]*)$",
        rf"\g<1>{new_id}\g<2>",
        text[:end],
        flags=re.MULTILINE,
    )
    return head + text[end:]


#: A path in a ``related`` value: after a space, ``[``, ``,`` or quote, up to the next.
_RELATED_PATH = re.compile(r"(?<=[\s\[,\"'])(/[^\s,\]\"']+)")


def _related(text: str, okf: Path, old: Path, new: Path) -> str:
    """``text``, a decision, with each path in its front matter's ``related`` that points at ``old`` pointing at ``new``."""
    end = text.find("\n---", 4)
    if not text.startswith("---\n") or end == -1:
        return text

    def moved(match: re.Match[str]) -> str:
        # A / path resolves from the bundle root, whatever page holds it.
        found = _new_target(match.group(1), okf / "index.md", okf, old, new)
        return found[0] if found else match.group(1)

    lines = text[:end].split("\n")
    inside = False
    for i, line in enumerate(lines):
        if line.startswith(f"{RELATED}:"):
            inside = True
        elif line[:1] not in (" ", "\t", "-"):
            inside = False
        if inside:
            lines[i] = _RELATED_PATH.sub(moved, " " + line)[1:]
    return "\n".join(lines) + text[end:]


def _pages(root: Path) -> list[Path]:
    """The pages whose links ``mv`` rewrites: every visible .md file in .okf/ and docs/ but .okf/log.md."""
    pages = []
    for folder in (root / ".okf", root / "docs"):
        if folder.is_dir():
            pages += sorted(
                p for p in folder.rglob("*.md") if p.is_file() and _visible(folder, p)
            )
    return [p for p in pages if p != root / ".okf" / "log.md"]


def _repository_files(root: Path) -> list[Path]:
    """Every file in the repository that git does not ignore, or every file outside .git/ without git."""
    listed = _git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if listed is None:
        found = (p for p in root.rglob("*") if ".git" not in p.relative_to(root).parts)
    else:
        found = (root / p for p in listed.split("\0") if p)
    return sorted({p for p in found if p.is_file()})


def _mentions(root: Path, terms: tuple[str, ...], old_n: str | None) -> list[Mention]:
    """The lines in ``root``, but in .okf/log.md and .loop/, that hold one of ``terms`` or, with ``old_n``, ``ADR OLD_N``.

    Both are history, which a move never rewrites.
    """
    adr = re.compile(rf"\bADR {old_n}\b") if old_n is not None else None
    found = []
    for path in _repository_files(root):
        rel = path.relative_to(root).as_posix()
        if rel == ".okf/log.md" or rel.startswith(".loop/"):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            hits = [line.find(t) for t in terms if t in line]
            if adr is not None and (match := adr.search(line)):
                hits.append(match.start())
            if hits:
                found.append(
                    Mention(file=rel, line=number, text=_excerpt(line, min(hits)))
                )
    return found


def _excerpt(line: str, at: int) -> str:
    """``line`` stripped, or, when longer than ``EXCERPT`` characters, the part around position ``at``."""
    if len(line.strip()) <= EXCERPT:
        return line.strip()
    start = max(0, at - EXCERPT // 4)
    part = line[start : start + EXCERPT].strip()
    return (
        ("..." if start else "") + part + ("..." if start + EXCERPT < len(line) else "")
    )


def mv(root: Path, old: str, new: str) -> Moved:
    """Rename concept ``old`` to ``new`` in its folder and rewrite the links to it.

    Parameters
    ----------
    root : Path
        The repository root, holding .okf/ and docs/.
    old : str
        The concept's id, as the ``review_due`` tool returns it, such as
        ``decisions/0008-use-a-queue`` or ``prototypes/parser-speed``.
    new : str
        Its new id, in the same folder. For a decision it starts with a
        four-digit number no other record holds.

    Returns
    -------
    Moved
        The two ids, the new path, the files rewritten and the mentions left.

    Raises
    ------
    ConceptError
        When ``old`` names no concept in a section, or ``new`` is the same,
        leaves the folder, is not kebab-case, exists, or, for a decision, has
        no number or one another record holds. Nothing is written.
    """
    okf = root / ".okf"
    old_id, new_id = _clean(old), _clean(new)
    old_path = _locate(okf, old_id)
    new_path = _check_new(okf, old_id, new_id, old_path)
    numbers = None
    if old_id.startswith("decisions/"):
        old_number = _NUMBERED.match(old_path.name)
        new_number = _NUMBERED.match(new_path.name)
        if old_number and new_number and old_number.group(1) != new_number.group(1):
            numbers = (old_number.group(1), new_number.group(1))

    terms = (old_id, old_path.name + ("/" if old_path.is_dir() else ""))
    old_resolved = old_path.resolve()
    # git mv stages the rename, so a later commit -a keeps the record.
    if _git(root, "mv", "--", str(old_path), str(new_path)) is None:
        old_path.rename(new_path)
    new_resolved = new_path.resolve()
    updated = []
    for page in _pages(root):
        base = okf if page.is_relative_to(okf) else root
        text = page.read_text(encoding="utf-8", errors="surrogateescape")
        result = _rewrite(text, page, base, old_resolved, new_resolved, numbers)
        if numbers is not None and page == new_path:
            result = _renumber(result, *numbers)
        if page == root / SUMMARY:
            result = _checked(result, old_id, new_id)
        if page.parent == okf / "decisions":
            result = _related(result, okf, old_resolved, new_resolved)
        if result != text:
            page.write_text(result, encoding="utf-8", errors="surrogateescape")
            updated.append(page)

    return Moved(
        old=old_id,
        new=new_id,
        path=new_path.relative_to(root).as_posix(),
        updated=sorted(p.relative_to(root).as_posix() for p in updated),
        mentions=_mentions(root, terms, numbers[0] if numbers else None),
    )


@dataclass(frozen=True)
class Renumbered:
    """What ``fix_decision_numbers`` did.

    Attributes
    ----------
    changed : list[str]
        Each moved record's new file and each file a move rewrote, from the
        repository root, sorted.
    mentions : list[Mention]
        The lines that still say a moved record's old ``ADR NNNN``, id or
        file name, which ``mv`` does not rewrite (such as a code comment),
        without any line the base holds as it is.
    """

    changed: list[str]
    mentions: list[Mention]


class PartialRenumber(ConceptError):
    """``mv`` refused a renumber after earlier ones were made.

    Attributes
    ----------
    changed : list[str]
        Each file the earlier moves made or rewrote, from the repository root, sorted.
    mentions : list[Mention]
        The earlier moves' leftover lines, as in ``Renumbered``.
    """

    def __init__(
        self, error: ConceptError, changed: list[str], mentions: list[Mention]
    ) -> None:
        super().__init__(
            f"{error}; the moves before it were made, changing {', '.join(changed)}"
        )
        self.changed = changed
        self.mentions = mentions


def _on_base(root: Path, base: str, mentions: list[Mention]) -> list[Mention]:
    """``mentions`` without the lines whose whole text is also in ``base``'s version of their file.

    After the base is merged in, those lines are the base's own: the record
    that keeps the old number, its index entry, and every page that cites
    it. A file the base lacks keeps all its lines.
    """
    kept, held = [], {}
    for mention in mentions:
        if mention.file not in held:
            shown = _git(root, "show", f"{base}:{mention.file}")
            held[mention.file] = set((shown or "").splitlines())
        line = (
            (root / mention.file)
            .read_text(encoding="utf-8")
            .splitlines()[mention.line - 1]
        )
        if line not in held[mention.file]:
            kept.append(mention)
    return kept


def fix_decision_numbers(root: Path, base: str) -> Renumbered:
    """Move each of the branch's decision records whose number ``base`` took, as ``kmctl check --fix --base`` does.

    Each move is the one ``kmctl check --base`` names (see
    ``decision_renumbers``), made with ``mv``. Of the lines ``mv`` lists as
    still holding a moved record's old number, id or file name, those the
    base holds as they are drop out (see ``_on_base``): after a merge they
    are about the base's record, which keeps that number.

    Returns
    -------
    Renumbered
        The files changed and the leftover lines to check by hand.

    Raises
    ------
    ValueError
        When git finds no commit ``base``.
    ConceptError
        When ``mv`` refuses the first move; nothing is written.
    PartialRenumber
        When ``mv`` refuses a later move; the moves before it stay made, and
        its ``changed`` lists their files.
    """
    changed: set[str] = set()
    done: list[str] = []
    for old, new in decision_renumbers(root, base):
        try:
            moved = mv(root, old, new)
        except ConceptError as error:
            if changed:
                raise PartialRenumber(
                    error, sorted(changed), _left(root, base, done)
                ) from error
            raise
        changed.update([moved.path, *moved.updated])
        done.append(old)
    return Renumbered(sorted(changed), _left(root, base, done))


def _left(root: Path, base: str, moved: list[str]) -> list[Mention]:
    """The lines that still say a moved record's old id, file name or ``ADR NNNN``, read after the last move.

    Reading once, after every move, keeps each line's file current when a
    later move renamed the record that holds it.
    """
    found: list[Mention] = []
    for old in moved:
        name = old.removeprefix("decisions/")
        number = name.split("-", 1)[0]
        for mention in _mentions(root, (old, f"{name}.md"), number):
            if mention not in found:
                found.append(mention)
    return _on_base(root, base, found)
