"""Accept a decision record: a ``verified`` entry names the person, and a draft becomes stable.

A record needs accepting while it is a draft, or while no ``verified``
entry names a person (``needs_accept``): a record written stable by an
agent, or set stable by hand, is not accepted until a person is named.
Only a person accepts (ADR 0068). An agent runs this only when the person it
names has said yes to the record; CI never does. In the front matter one
``verified`` entry is added and a draft's ``status`` line becomes stable;
any other status, such as deprecated, stays. Every HTML comment in the body
outside code goes, such as the writing tips the ``new`` template leaves, so
a written record holds none; the rest of the body and every other key stay
as they were. Every way to accept a decision builds
its text with ``accepted_text``, so each one writes the same bytes, and
none accepts a record that ``unfilled`` says is not filled in.
"""

import re
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from kmctl.concepts import _STAMP, ConceptError
from kmctl.kinds import CONSEQUENCES, DRAFT, KINDS, STABLE, SUBSECTIONS
from kmctl.okf import BadFrontMatter, field, split_front_matter
from kmctl.supersede import _number, _record
from kmctl.verified import _PERSON, by_person, with_entry


@dataclass(frozen=True)
class Accepted:
    """What ``accept`` wrote: the record's id and path, who accepted it and when, and its status now."""

    id: str
    path: str
    by: str
    at: str
    status: str


#: The sections a record must fill when it has them: the decision kind's own,
#: and the ### subsections in ``SUBSECTIONS``.
SECTIONS = KINDS["decision"].sections
#: A placeholder word left for later; uppercase only, so the ``todo`` verb is not one.
_PLACEHOLDER = re.compile(r"\b(?:TODO|TBD|FIXME)\b")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
#: A code span: a run of backticks closed by a run of the same length, within one paragraph.
_CODE_SPAN = re.compile(
    r"(?<!`)(`+)(?!`)((?:(?!\n[ \t]*\n).)+?)(?<!`)\1(?!`)", re.DOTALL
)
_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
_HEADING = re.compile(r"^(#{1,3}) ")


def _blank(text: str) -> str:
    """``text`` with every character but a newline turned into a space."""
    return re.sub(r"[^\n]", " ", text)


def _without_code(lines: list[str]) -> list[str]:
    """``lines`` with fenced code blocks and code spans blanked; each line keeps its length."""
    out, fence = [], ""
    for line in lines:
        opener = _FENCE.match(line)
        if fence:
            out.append(_blank(line))
            closer = opener.group(1) if opener else ""
            if closer.startswith(fence) and not line[opener.end() :].strip():
                fence = ""
        elif opener:
            fence = opener.group(1)
            out.append(_blank(line))
        else:
            out.append(line)
    text = _CODE_SPAN.sub(lambda m: _blank(m.group(0)), "\n".join(out))
    return text.split("\n")


def unfilled(text: str) -> list[str]:
    """What the decision record ``text`` leaves unfilled, one line each; empty when it is filled in.

    A ``## Context``, ``## Decision``, ``## Consequences`` or ``## Revisit
    when`` section the record has is empty when it holds only blank lines
    and HTML comments, as the ``new`` template leaves it; a missing section
    is not empty. Each ``###`` subsection of the template it has (Who this
    affects under Context; What becomes easier, What becomes harder and
    Risks we accept under Consequences) must hold more than comments too, and
    a ``## Consequences`` with subsections is judged by them alone. Each
    line that holds ``TODO``, ``TBD`` or ``FIXME`` as an uppercase word
    outside the front matter, a code span and a fenced code block is named
    with its line number. Code spans are found over the whole body, so one
    that wraps across lines still counts as code.
    """
    lines = text.replace("\r\n", "\n").split("\n")
    start = 0
    if lines and lines[0] == "---":
        start = next((i + 1 for i, row in enumerate(lines[1:], 1) if row == "---"), 0)
    plain = [""] * start + _without_code(lines[start:])
    found = []
    # Each heading's level, name, its own lines, and the ### parts under a ##.
    heads: list[tuple[int, str, list[str], int]] = [(1, "", [], 0)]
    for row, raw in zip(plain, lines, strict=True):
        if heading := _HEADING.match(row):
            level = len(heading.group(1))
            heads.append((level, row.lstrip("#").strip(), [], 0))
            if level == 3:
                up = max(i for i, h in enumerate(heads) if h[0] <= 2)
                heads[up] = (*heads[up][:3], heads[up][3] + 1)
        else:
            heads[-1][2].append(raw)
    parent = ""
    for level, name, content, parts in heads:
        blank = not _COMMENT.sub("", "\n".join(content)).strip()
        if level <= 2:
            parent = name
            # Consequences holds only its subsections, so they are judged instead.
            if name in SECTIONS and blank and not (name == CONSEQUENCES and parts):
                found.append(f"## {name} is empty")
        elif name in SUBSECTIONS.get(parent, []) and blank:
            found.append(f"### {name} is empty")
    for number, row in enumerate(plain, 1):
        words = sorted(set(_PLACEHOLDER.findall(row)))
        if words:
            found.append(
                f"line {number} holds {', '.join(words)}: {lines[number - 1].strip()}"
            )
    return found


def _split_body(text: str) -> tuple[str, str]:
    """``text`` cut after its front matter's closing ``---`` line: the front matter, then the body.

    The front matter is empty when ``text`` has none.
    """
    if text.startswith("---\n"):
        end = text.find("\n---", 3)
        if end != -1:
            newline = text.find("\n", end + 1)
            cut = len(text) if newline == -1 else newline + 1
            return text[:cut], text[cut:]
    return "", text


def _code_mask(body: str) -> str:
    """``body`` with its code spans and fenced code blocks blanked, at the same offsets."""
    return "\n".join(_without_code(body.split("\n")))


def comment_lines(text: str) -> list[int]:
    """The line of the record ``text`` where each HTML comment outside code starts, from 1.

    The front matter, code spans and fenced code blocks are left out, so
    `` `<!-- kmctl:start -->` `` quoted in a sentence is not a comment.
    """
    head, body = _split_body(text.replace("\r\n", "\n"))
    mask = _code_mask(body)
    first = head.count("\n") + 1
    return [first + mask.count("\n", 0, m.start()) for m in _COMMENT.finditer(mask)]


def without_comments(text: str) -> str:
    """The record ``text`` with each HTML comment outside code removed.

    A comment alone on its lines goes with those lines, and the blank line
    it leaves doubled goes too, so the record reads as if it never held one.
    A comment inside a line is cut from it, with one of the spaces around
    it. The front matter, code spans and fenced code blocks stay, and so do
    line endings.
    """
    newline = "\r\n" if "\r\n" in text else "\n"
    head, body = _split_body(text.replace("\r\n", "\n"))
    while match := _COMMENT.search(_code_mask(body)):
        start, end = match.span()
        line_start = body.rfind("\n", 0, start) + 1
        line_end = body.find("\n", end)
        line_end = len(body) if line_end == -1 else line_end
        if body[line_start:start].strip() or body[end:line_end].strip():
            after = body[end : end + 1]
            if after == " " and (start == line_start or body[start - 1] == " "):
                end += 1
            elif body[start - 1 : start] == " " and after in ("\n", ""):
                start -= 1
            body = body[:start] + body[end:]
            continue
        before, after = body[:line_start], body[line_end + 1 :]
        if before == "\n" or before.endswith("\n\n"):
            if after.startswith("\n"):
                after = after[1:]
            elif not after:
                before = before[:-1]
        body = before + after
    return (head + body).replace("\n", newline)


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


def needs_accept(meta: dict[str, object]) -> bool:
    """Whether a decision record with front matter ``meta`` still needs a person to accept it.

    It does while its status is draft, or while no ``verified`` entry names
    a person (``human:<id>``), whatever its status says.
    """
    return field(meta, "status") == DRAFT or not by_person(field(meta, "verified"))


def accepted_text(text: str, by: str, now: datetime | None = None) -> str:
    """The decision record ``text`` as ``accept`` writes it, accepted by ``by``; nothing is written.

    One ``verified`` entry is added at the end of the front matter, a
    draft's ``status`` line becomes stable, and any other status stays. Each
    HTML comment outside code goes from the body (``without_comments``).
    Every other byte stays, line endings included. The CI action's Commit suggestion is built from this, so it
    writes the same bytes as ``kmctl accept``.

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
        the record does not ``needs_accept`` (a person is already named),
        ``unfilled`` names anything, or the
        ``verified`` field is in a form kmctl cannot extend.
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
    if not needs_accept(meta):
        raise ConceptError(
            f"it has status {status or 'none'} and a verified entry naming a person "
            "already, so it is accepted; nothing to do"
        )
    missing = unfilled(plain)
    if missing:
        raise ConceptError(
            f"it is not filled in: {'; '.join(missing)}. Fill it in, then accept it"
        )
    at = _stamp(now)
    end = plain.index("\n---", 4)
    head = plain[4:end]
    if status == DRAFT:
        head = re.sub(
            r"^status:.*$", f"status: {STABLE}", head, count=1, flags=re.MULTILINE
        )
    lines = with_entry(head.split("\n"), by, at)
    new = without_comments("---\n" + "\n".join(lines) + plain[end:])
    return new.replace("\n", newline)


def _stamp(now: datetime | None) -> str:
    """``now`` (or the current time) in UTC, to the second, as a ``verified`` entry's ``at``."""
    return (now or datetime.now(UTC)).astimezone(UTC).strftime(_STAMP)


def accept(root: Path, number: str, by: str, now: datetime | None = None) -> Accepted:
    """Accept decision ``number`` as ``by``: add a ``verified`` entry, and make a draft stable.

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
        The record's id, its repository-relative path, the person, the time,
        and its status after accepting.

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
    status = str(
        field(split_front_matter(new.replace("\r\n", "\n"))[0], "status") or ""
    )
    return Accepted(id=cid, path=f".okf/{cid}.md", by=by, at=_stamp(now), status=status)
