"""Accept a draft decision record: its status becomes stable, and a ``verified`` entry names the person.

Only a person accepts (ADR 0068). An agent runs this only when the person it
names has said yes to the record; CI never does. In the front matter the
``status`` line changes and one ``verified`` entry is added; the body and
every other key stay as they were. Every way to accept a decision calls
``accept``, so each one writes the same entry.
"""

import re
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from kmctl.concepts import _STAMP, ConceptError
from kmctl.kinds import DRAFT, STABLE
from kmctl.okf import BadFrontMatter, field, front_matter
from kmctl.supersede import _number, _record
from kmctl.verified import _PERSON, with_entry


@dataclass(frozen=True)
class Accepted:
    """What ``accept`` wrote: the record's id and path, who accepted it and when."""

    id: str
    path: str
    by: str
    at: str


def gh_person() -> str | None:
    """``human:`` and the login ``gh api user`` gives, or None when gh gives none.

    None when gh is not installed, is not signed in, or fails.
    """
    try:
        done = subprocess.run(
            ["gh", "api", "user", "--jq", ".login"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None
    login = done.stdout.strip()
    return f"human:{login}" if done.returncode == 0 and login else None


def accept(root: Path, number: str, by: str, now: datetime | None = None) -> Accepted:
    """Set decision ``number``'s status from draft to stable and add a ``verified`` entry for ``by``.

    It writes nothing to .okf/log.md (ADR 0066); the record names the person.

    Parameters
    ----------
    root : Path
        The repository root, holding .okf/decisions/.
    number : str
        The record's number, such as ``3`` or ``0003``.
    by : str
        The person who accepted it, as ``human:<id>``.
    now : datetime | None
        The time written as the entry's ``at``, to the UTC second; now when
        omitted.

    Returns
    -------
    Accepted
        The record's id, its repository-relative path, the person and the time.

    Raises
    ------
    ConceptError
        When ``by`` is not ``human:<id>``, the record is missing, its front
        matter is unreadable, its status is not draft, or its ``verified``
        field is in a form kmctl cannot extend. Nothing is written.
    """
    if not _PERSON.fullmatch(by):
        raise ConceptError(
            f"--by {by!r} is not a person; only a person accepts a decision, so give "
            "it as human:<id>, such as human:jasper"
        )
    okf = root / ".okf"
    path = _record(okf / "decisions", _number(number))
    cid = f"decisions/{path.stem}"
    try:
        status = field(front_matter(path), "status")
    except BadFrontMatter as error:
        raise ConceptError(f"{error}; fix its front matter first") from error
    if status != DRAFT:
        raise ConceptError(
            f"{cid} has status {status or 'none'}, not {DRAFT}; only a draft is accepted"
        )
    at = (now or datetime.now(UTC)).astimezone(UTC).strftime(_STAMP)
    raw = path.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    text = raw.replace("\r\n", "\n")
    end = text.index("\n---", 4)
    head = re.sub(
        r"^status:.*$", f"status: {STABLE}", text[4:end], count=1, flags=re.MULTILINE
    )
    lines = with_entry(head.split("\n"), by, at)
    new = "---\n" + "\n".join(lines) + text[end:]
    path.write_bytes(new.replace("\n", newline).encode("utf-8"))
    return Accepted(id=cid, path=f".okf/{cid}.md", by=by, at=at)
