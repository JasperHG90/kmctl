"""Supersede one decision record with another, writing both sides of the link.

A record is never rewritten: the old one gets ``status: deprecated`` and an
appended dated Correction section, and its body above that stays as it was
(``.claude/rules/okf-bundle.md``). Only spec fields are written (I4); any
other key a person added to the front matter is left alone.
"""

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from kmctl.checks import section_index
from kmctl.concepts import ConceptError, append_log
from kmctl.kinds import CORRECTION, DEPRECATED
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


def supersede(
    root: Path, old: str, new: str, now: datetime | None = None
) -> Superseded:
    """Mark decision ``old`` superseded by decision ``new`` and link them both ways.

    The decisions index is then written whole by ``section_index``, as
    ``kmctl check --fix`` writes it, so ``old``'s entry ends in
    " (superseded by ADR NNNN)".

    Parameters
    ----------
    root : Path
        The repository root, holding .okf/decisions/.
    old : str
        The number of the decision being replaced, such as ``3`` or ``0003``.
    new : str
        The number of the decision that replaces it.
    now : datetime | None
        The date written into the correction and the log; now when omitted.

    Returns
    -------
    Superseded
        The ids of both records.

    Raises
    ------
    ConceptError
        When either record is missing, they are the same, or ``old`` is
        already deprecated. Nothing is written.
    """
    now = now or datetime.now(UTC)
    okf = root / ".okf"
    decisions = okf / "decisions"
    old_n, new_n = _number(old), _number(new)
    if old_n == new_n:
        raise ConceptError(
            f"a decision cannot supersede itself ({old_n}); give the new record's number to --by"
        )
    old_path, new_path = _record(decisions, old_n), _record(decisions, new_n)
    try:
        if field(front_matter(old_path), "status") == DEPRECATED:
            raise ConceptError(
                f"decision {old_n} is already deprecated; supersede the record that replaced it"
            )
    except BadFrontMatter as error:
        raise ConceptError(f"{error}; fix its front matter first") from error

    date = now.date().isoformat()
    old_text = _deprecate(old_path.read_text(encoding="utf-8")).rstrip("\n")
    old_path.write_text(
        old_text
        + f"\n\n## {CORRECTION}, {date}\n\nSuperseded by [ADR {new_n}]({new_path.name}).\n",
        encoding="utf-8",
    )
    new_text = new_path.read_text(encoding="utf-8").rstrip("\n")
    new_path.write_text(
        new_text + f"\n\nSupersedes [ADR {old_n}]({old_path.name}).\n", encoding="utf-8"
    )
    # The same writer as kmctl check --fix, so the two never disagree.
    (decisions / "index.md").write_text(section_index(decisions), encoding="utf-8")
    old_id = f"decisions/{old_path.stem}"
    new_id = f"decisions/{new_path.stem}"
    append_log(okf / "log.md", f"- Superseded `{old_id}` with `{new_id}`.", now)
    return Superseded(old=old_id, new=new_id)
