"""Supersede one decision record with another, writing both sides of the link.

A record is never rewritten: the old one gets ``status: deprecated``, a
``> Superseded by`` line directly under its ``#`` title and a description that
starts with "Superseded by ADR N.", and every body line it had stays as it
was (``.claude/rules/okf-bundle.md``). Adding a line is not a rewrite. The new
one gets a bullet with the reason under its ``## Supersedes``. Only spec
fields are written (I4); any other key a person added to the front matter is
left alone. ``fix_superseded`` gives the same marks to a deprecated record
that names its replacement only at its end, for ``kmctl check --fix``.
"""

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from kmctl.checks import section_index
from kmctl.concepts import ConceptError
from kmctl.kinds import CORRECTIONS, DEPRECATED, SUPERSEDES
from kmctl.okf import BadFrontMatter, field, front_matter, split_front_matter

#: A mark supersede writes under a record's title: the whole record, or a part.
_MARK = re.compile(r"^> (?:Superseded by|The .+ is superseded by) \[ADR \d+\]\(")
#: The whole-record mark under the title.
_TOP = re.compile(r"^> Superseded by \[ADR \d+\]\(", re.MULTILINE)
#: A line at a record's end naming the record that replaced it all: supersede's
#: old dated line under ## Corrections, or an older record's Superseded by line.
_END = re.compile(
    r"^(?:- (?P<date>\d{4}-\d{2}-\d{2}): superseded by|Superseded by) "
    r"(?P<link>\[ADR (?P<number>\d+)\]\([^)\s]+\))",
    re.MULTILINE,
)
#: A dated Correction heading, as older records carry above their Superseded by line.
_DATED_HEADING = re.compile(r"^## Correction, (\d{4}-\d{2}-\d{2})\s*$", re.MULTILINE)
#: What a superseded record's description starts with.
PREFIX = "Superseded by ADR"


@dataclass(frozen=True)
class Superseded:
    """The two records ``supersede`` linked, as concept ids."""

    old: str
    new: str


def _number(value: str) -> str:
    if not re.fullmatch(r"[0-9]+", value):
        raise ConceptError(f"{value!r} is not a decision number; give it as 3 or 0003")
    return f"{int(value):04d}"


def _record(decisions: Path, number: str) -> Path:
    found = sorted(decisions.glob(f"{number}-*.md"))
    if not found:
        raise ConceptError(
            f"no decision {number} in {decisions}; kmctl's new tool creates one"
        )
    return found[0]


def _deprecate(text: str) -> str:
    """``text`` with its front matter ``status`` set to deprecated, body untouched."""
    end = text.index("\n---", 4)
    head, body = text[:end], text[end:]
    if re.search(r"^status:.*$", head, re.MULTILINE):
        head = re.sub(
            r"^status:.*$", f"status: {DEPRECATED}", head, count=1, flags=re.MULTILINE
        )
    else:
        head += f"\nstatus: {DEPRECATED}"
    return head + body


def _with_top_line(text: str, line: str, first: bool) -> str:
    """``text`` with ``line`` added under its ``#`` title, between blank lines.

    With ``first``, ``line`` goes directly under the title; otherwise below
    the marks already there, so a whole-record mark stays first. A record
    with no ``#`` title gets it at the start of its body. No line changes.
    """
    end = text.index("\n---", 4) + 4 if text.startswith("---\n") else 0
    head, lines = text[:end], text[end:].split("\n")
    title = next((i for i, x in enumerate(lines) if x.startswith("# ")), None)
    at = 0 if title is None else title + 1
    if not first:
        for i in range(at, len(lines)):
            if _MARK.match(lines[i]):
                at = i + 1
            elif lines[i].strip():
                break
    gap = [""] if at < len(lines) and lines[at].strip() else []
    return head + "\n".join(lines[:at] + ["", line] + gap + lines[at:])


def _with_prefix(text: str, number: str) -> str:
    """``text`` with its front matter ``description`` starting "Superseded by ADR ``number``.".

    Only the description's first line changes: the prefix goes in after its
    quote, or after the indent of a block scalar's first line, so the quoting
    stays as it was. A description that already starts with the prefix, or
    one this cannot edit and still parse, is left as it was.
    """
    try:
        meta, _ = split_front_matter(text)
    except BadFrontMatter:
        return text
    description = meta.get("description")
    if not isinstance(description, str) or description.startswith(PREFIX):
        return text
    prefix = f"{PREFIX} {number}." + (" " if description.strip() else "")
    end = text.index("\n---", 4)
    found = re.search(r"^description:[ \t]*(.*)$", text[:end], re.MULTILINE)
    if found is None:
        return text
    value = found.group(1)
    if value[:1] in ('"', "'"):
        at = found.start(1) + 1
    elif value[:1] in (">", "|"):
        block = re.search(r"\n([ \t]+)\S", text[found.end() : end])
        if block is None:
            return text
        at = found.end() + block.end() - 1
    else:
        at = found.start(1)
    changed = text[:at] + prefix + text[at:]
    try:
        after = split_front_matter(changed)[0].get("description")
    except BadFrontMatter:
        return text
    if after != prefix + description.strip() and after != prefix + description:
        return text
    return changed


def _with_bullet(
    text: str, heading: str, bullet: str, before: str | None = None
) -> str:
    """``text`` with ``bullet`` added as the last line of its ``## heading`` section.

    With no such section, one is added: before the ``## before`` section when
    there is one, otherwise at the end. Every other line stays as it was.
    """
    text = text.rstrip("\n") + "\n"
    found = re.search(rf"^## {heading}[ \t]*$", text, re.MULTILINE)
    if found:
        later = re.search(r"^## ", text[found.end() :], re.MULTILINE)
        end = found.end() + later.start() if later else len(text)
        section = text[:end].rstrip("\n")
        rest = text[end:]
        return section + f"\n{bullet}\n" + ("\n" + rest if rest else "")
    new = f"## {heading}\n\n{bullet}\n"
    after = re.search(rf"^## {before}[ \t]*$", text, re.MULTILINE) if before else None
    if after:
        return text[: after.start()] + new + "\n" + text[after.start() :]
    return text + "\n" + new


def _sentence(reason: str) -> str:
    """``reason`` on one line, ending in one full stop.

    Raises
    ------
    ConceptError
        When it is empty.
    """
    words = " ".join(reason.split()).rstrip(".")
    if not words:
        raise ConceptError(
            "the reason is empty; say in a short clause why the new record replaces the old one"
        )
    return words + "."


def supersede(
    root: Path,
    old: str,
    new: str,
    reason: str,
    part: str | None = None,
    now: datetime | None = None,
) -> Superseded:
    """Mark decision ``old`` superseded by decision ``new`` and link them both ways.

    ``new`` gets ``- [ADR OLD](file): <reason>.`` under its ``## Supersedes``
    section, made before any ``## Corrections`` when it has none. ``old`` gets
    status deprecated, ``> Superseded by [ADR NEW](file) on YYYY-MM-DD.``
    directly under its ``#`` title, and a description that starts with
    "Superseded by ADR NEW.". The decisions index is then written whole by
    ``section_index``, as ``kmctl check --fix`` writes it, so ``old``'s entry
    sits under ``## Superseded`` and ends in " (superseded by ADR NNNN)".

    With ``part``, only that part of ``old`` is replaced: ``new`` gets
    ``- The <part> of [ADR OLD](file): <reason>.``, and ``old`` keeps its
    status and description, deprecated or not, and gets ``> The <part> is
    superseded by [ADR NEW](file) on YYYY-MM-DD.`` under its title, below
    any mark already there, which adds no index marker.

    Parameters
    ----------
    root : Path
        The repository root, holding .okf/decisions/.
    old : str
        The number of the decision being replaced, such as ``3`` or ``0003``.
    new : str
        The number of the decision that replaces it.
    reason : str
        Why ``new`` replaces ``old``, as a short clause.
    part : str | None
        The part of ``old`` that ``new`` replaces, when not all of it; then
        ``old`` keeps its status and may already be deprecated.
    now : datetime | None
        The date written into the correction; now when omitted. Nothing is
        written to .okf/log.md (ADR 0066).

    Returns
    -------
    Superseded
        The ids of both records.

    Raises
    ------
    ConceptError
        When either record is missing, they are the same, ``old`` is
        already deprecated and no ``part`` is given, or the reason or part is
        empty. Nothing is
        written.
    """
    now = now or datetime.now(UTC)
    okf = root / ".okf"
    decisions = okf / "decisions"
    old_n, new_n = _number(old), _number(new)
    if old_n == new_n:
        raise ConceptError(
            f"a decision cannot supersede itself ({old_n}); give the new record's number as new"
        )
    because = _sentence(reason)
    if part is not None and not part.strip():
        raise ConceptError("the part is empty; name the part replaced, or leave it out")
    old_path, new_path = _record(decisions, old_n), _record(decisions, new_n)
    try:
        if part is None and field(front_matter(old_path), "status") == DEPRECATED:
            raise ConceptError(
                f"decision {old_n} is already deprecated; supersede the record that "
                "replaced it, or name the part this record replaces"
            )
    except BadFrontMatter as error:
        raise ConceptError(f"{error}; fix its front matter first") from error

    date = now.date().isoformat()
    link = f"[ADR {old_n}]({old_path.name})"
    by = f"[ADR {new_n}]({new_path.name})"
    old_text = old_path.read_text(encoding="utf-8")
    if part:
        # Only a part goes: the old record keeps its status, so it gets no
        # index marker, and its dated line names the part.
        named = " ".join(part.split())
        what = f"The {named} of {link}"
        old_text = _with_top_line(
            old_text, f"> The {named} is superseded by {by} on {date}.", first=False
        )
    else:
        what = link
        old_text = _deprecate(old_text)
        old_text = _with_top_line(
            old_text, f"> Superseded by {by} on {date}.", first=True
        )
        old_text = _with_prefix(old_text, new_n)
    new_text = _with_bullet(
        new_path.read_text(encoding="utf-8"),
        SUPERSEDES,
        f"- {what}: {because}",
        before=CORRECTIONS,
    )
    old_path.write_text(old_text, encoding="utf-8")
    new_path.write_text(new_text, encoding="utf-8")
    # The same writer as kmctl check --fix, so the two never disagree.
    (decisions / "index.md").write_text(section_index(decisions), encoding="utf-8")
    old_id = f"decisions/{old_path.stem}"
    new_id = f"decisions/{new_path.stem}"
    return Superseded(old=old_id, new=new_id)


def fix_superseded(root: Path) -> tuple[list[str], list[str]]:
    """Give each deprecated decision that names its replacement only at its end the marks supersede writes.

    A record with ``status: deprecated`` and a line at its end naming the
    record that replaced it (supersede's old dated line under
    ``## Corrections``, or an older ``Superseded by [ADR N](file)`` line)
    gets ``> Superseded by [ADR N](file) on YYYY-MM-DD.`` directly under its
    title, unless one is there, and its description starts with
    "Superseded by ADR N.". The date comes from the dated line, or the
    ``## Correction, YYYY-MM-DD`` heading above the old line; with neither,
    the top line has no date. The line at the end stays. When it has several,
    the last names the replacement. ``kmctl check --fix`` runs this before it
    writes the indexes.

    Parameters
    ----------
    root : Path
        The repository root, holding .okf/decisions/.

    Returns
    -------
    tuple[list[str], list[str]]
        No created files, and the records changed, relative to ``root``, in
        the shape ``fix_okf_indexes`` returns.
    """
    decisions = root / ".okf" / "decisions"
    changed: list[str] = []
    if not decisions.is_dir():
        return [], changed
    for path in sorted(decisions.glob("*.md")):
        try:
            text = path.read_text(encoding="utf-8")
            meta, body = split_front_matter(text)
        except (UnicodeDecodeError, BadFrontMatter):
            continue
        ends = list(_END.finditer(body))
        if field(meta, "status") != DEPRECATED or not ends:
            continue
        last = ends[-1]
        date = last["date"]
        if date is None:
            headings = _DATED_HEADING.findall(body[: last.start()])
            date = headings[-1] if headings else None
        new = text
        if not _TOP.search(body):
            when = f" on {date}" if date else ""
            new = _with_top_line(new, f"> Superseded by {last['link']}{when}.", True)
        new = _with_prefix(new, last["number"])
        if new != text:
            path.write_text(new, encoding="utf-8")
            changed.append(path.relative_to(root).as_posix())
    return [], changed
