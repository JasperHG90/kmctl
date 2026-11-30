"""Accept a draft decision record: its status becomes stable, and a ``verified`` entry names the person.

Only a person accepts (ADR 0068). An agent runs this only when the person it
names has said yes to the record; CI never does. In the front matter the
``status`` line changes and one ``verified`` entry is added; the body and
every other key stay as they were. Every way to accept a decision builds
its text with ``accepted_text``, so each one writes the same bytes.
"""

import re
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from kmctl.concepts import _STAMP, ConceptError
from kmctl.kinds import DRAFT, STABLE
from kmctl.okf import BadFrontMatter, field, split_front_matter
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
            stdin=subprocess.DEVNULL,
            text=True,
            check=False,
        )
    except OSError:
        return None
    login = done.stdout.strip()
    return f"human:{login}" if done.returncode == 0 and login else None


def accepted_text(text: str, by: str, now: datetime | None = None) -> str:
    """The draft decision record ``text`` as ``accept`` writes it, accepted by ``by``; nothing is written.

    The ``status`` line becomes stable and one ``verified`` entry is added
    at the end of the front matter; every other byte stays, line endings
    included. The CI action's Commit suggestion is built from this, so it
    writes the same bytes as ``kmctl decision accept``.

    Parameters
    ----------
    text : str
        The record's whole text, as read from its file.
    by : str
        The person who accepts it, as ``human:<id>``.
    now : datetime | None
        The time written as the entry's ``at``, to the UTC second; now when
        omitted.

    Returns
    -------
    str
        The accepted record's whole text.

    Raises
    ------
    ConceptError
        When ``by`` is not ``human:<id>``, the front matter is unreadable,
        the status is not draft, or the ``verified`` field is in a form
        kmctl cannot extend.
    """
    if not _PERSON.fullmatch(by):
        raise ConceptError(
            f"--by {by!r} is not a person; only a person accepts a decision, so give "
            "it as human:<id>, such as human:jasper"
        )
    newline = "\r\n" if "\r\n" in text else "\n"
    plain = text.replace("\r\n", "\n")
    try:
        meta, _ = split_front_matter(plain)
    except BadFrontMatter as error:
        raise ConceptError(f"{error}; fix its front matter first") from error
    status = field(meta, "status")
    if status != DRAFT:
        raise ConceptError(
            f"it has status {status or 'none'}, not {DRAFT}; only a draft is accepted"
        )
    at = _stamp(now)
    end = plain.index("\n---", 4)
    head = re.sub(
        r"^status:.*$", f"status: {STABLE}", plain[4:end], count=1, flags=re.MULTILINE
    )
    lines = with_entry(head.split("\n"), by, at)
    new = "---\n" + "\n".join(lines) + plain[end:]
    return new.replace("\n", newline)


def _stamp(now: datetime | None) -> str:
    """``now`` (or the current time) in UTC, to the second, as a ``verified`` entry's ``at``."""
    return (now or datetime.now(UTC)).astimezone(UTC).strftime(_STAMP)


def accept(root: Path, number: str, by: str, now: datetime | None = None) -> Accepted:
    """Set decision ``number``'s status from draft to stable and add a ``verified`` entry for ``by``.

    It writes ``accepted_text`` of the record, and nothing to .okf/log.md
    (ADR 0066); the record names the person.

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
        When the record is missing or not UTF-8, or ``accepted_text``
        refuses it. Nothing is written.
    """
    path = _record(root / ".okf" / "decisions", _number(number))
    cid = f"decisions/{path.stem}"
    now = now or datetime.now(UTC)
    try:
        raw = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as error:
        raise ConceptError(f"{cid} is not UTF-8 text; fix it first") from error
    try:
        new = accepted_text(raw, by, now)
    except ConceptError as error:
        raise ConceptError(f"{cid}: {error}") from error
    path.write_bytes(new.encode("utf-8"))
    return Accepted(id=cid, path=f".okf/{cid}.md", by=by, at=_stamp(now))
