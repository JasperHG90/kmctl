"""List the decision records in .okf/decisions/, and the ways a person accepts a draft.

The ``decisions`` tool of ``kmctl mcp`` reads this; no CLI verb does. For
each draft it names every route to accepting it, so an agent can tell the
person how, since only a person accepts a decision (ADR 0068).
"""

import re
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from pathlib import Path

from kmctl.kinds import DRAFT
from kmctl.okf import BadFrontMatter, field, split_front_matter

#: A decision record's file name: its number, then its kebab-case name.
_RECORD = re.compile(r"(\d{4,})-.+\.md")
_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
_DECISION = re.compile(
    r"^## Decision[ \t]*\n(.*?)(?=^## |\Z)", re.MULTILINE | re.DOTALL
)


@dataclass(frozen=True)
class Decision:
    """One decision record, and for a draft the ways a person accepts it."""

    number: str
    id: str
    path: str
    title: str
    status: str
    description: str
    accept: list[str] = dataclass_field(default_factory=list)


def accept_routes(number: str) -> list[str]:
    """The three ways a person accepts draft decision ``number``, as an agent should name them.

    ``number`` is written as in ``kmctl accept``, without leading zeros.
    """
    return [
        (
            f"the accept tool of kmctl's MCP server with number {number}, which asks "
            "the person in a dialog where the client shows one (Claude Code in VS "
            "Code and Antigravity do not)"
        ),
        (
            f"kmctl accept {number}: the person runs it, or, where no dialog shows, "
            "the agent runs it once the person says accept in chat"
        ),
        (
            "the person clicks Commit suggestion on the comment kmctl's CI action "
            "posts on the pull request that adds the draft"
        ),
    ]


def short_number(number: str) -> str:
    """``number`` without leading zeros, as ``kmctl accept`` takes it; anything not a number as given."""
    return str(int(number)) if number.isdigit() else number


def decision_sentence(body: str) -> str:
    """The first paragraph of the record's ``## Decision`` section, without comments, on one line; empty when there is none."""
    match = _DECISION.search(_COMMENT.sub("", body))
    if not match:
        return ""
    paragraphs = [p for p in re.split(r"\n\s*\n", match.group(1)) if p.strip()]
    return " ".join(paragraphs[0].split()) if paragraphs else ""


def list_decisions(root: Path, status: str | None = None) -> list[Decision]:
    """Every decision record in ``root``'s .okf/decisions/, by number.

    Parameters
    ----------
    root : Path
        The repository root, holding .okf/decisions/.
    status : str | None
        Only records with this status, such as ``draft`` for the open ones;
        every record when omitted.

    Returns
    -------
    list[Decision]
        One entry per record. A record whose front matter cannot be read is
        listed with its file name as title and an empty status, so it is
        never hidden; ``kmctl check`` reports it.
    """
    folder = root / ".okf" / "decisions"
    if not folder.is_dir():
        return []
    found = []
    for path in sorted(folder.glob("*.md")):
        match = _RECORD.fullmatch(path.name)
        if not match:
            continue
        try:
            meta, _ = split_front_matter(path.read_text(encoding="utf-8"))
        except (BadFrontMatter, UnicodeDecodeError):
            meta = {}
        record_status = str(field(meta, "status", "") or "")
        if status is not None and record_status != status:
            continue
        number = short_number(match.group(1))
        found.append(
            Decision(
                number=match.group(1),
                id=f"decisions/{path.stem}",
                path=path.relative_to(root).as_posix(),
                title=str(field(meta, "title", path.stem) or path.stem),
                status=record_status,
                description=str(field(meta, "description", "") or ""),
                accept=accept_routes(number) if record_status == DRAFT else [],
            )
        )
    return found
