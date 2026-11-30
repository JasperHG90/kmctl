"""Supersede one decision record with another, writing both sides of the link.

A record is never rewritten: the old one gets ``status: deprecated`` and a
dated ``superseded by`` line under its ``## Corrections``, and its body above
that stays as it was (``.claude/rules/okf-bundle.md``). The new one gets a
bullet with the reason under its ``## Supersedes``. Only spec fields are
written (I4); any other key a person added to the front matter is left alone.
"""

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from kmctl.checks import section_index
from kmctl.concepts import ConceptError
from kmctl.kinds import CORRECTIONS, DEPRECATED, SUPERSEDES
from kmctl.okf import BadFrontMatter, field, front_matter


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
            f"no decision {number} in {decisions}; kmctl new decision creates one"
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


#: The reason ``kmctl decision supersede`` writes, which takes none.
CLI_REASON = "the new record replaces it"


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
    status deprecated and ``- YYYY-MM-DD: superseded by [ADR NEW](file).``
    under its ``## Corrections``, its last section. The decisions index is
    then written whole by ``section_index``, as ``kmctl check --fix`` writes
    it, so ``old``'s entry ends in " (superseded by ADR NNNN)".

    With ``part``, only that part of ``old`` is replaced: ``new`` gets
    ``- The <part> of [ADR OLD](file): <reason>.``, and ``old`` keeps its
    status, deprecated or not, and gets ``- YYYY-MM-DD: the <part> is
    superseded by [ADR NEW](file).``, which adds no index marker.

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
            f"a decision cannot supersede itself ({old_n}); give the new record's number to --by"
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
        line = f"- {date}: the {named} is superseded by {by}."
    else:
        what = link
        old_text = _deprecate(old_text)
        line = f"- {date}: superseded by {by}."
    old_text = _with_bullet(old_text, CORRECTIONS, line)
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
