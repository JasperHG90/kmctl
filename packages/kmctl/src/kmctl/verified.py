"""The ``verified`` front matter field: who may be named in it, and how to add an entry.

``kmctl decision accept`` writes the one entry kmctl writes (ADR 0068). The
summary's freshness rule reads a change to ``verified`` or ``stale_after``
alone as no change (ADR 0054).
"""

import json
import re

from kmctl.concepts import ConceptError
from kmctl.okf import BadFrontMatter, split_front_matter, without

#: The fields a person's check touches: ``verified``, and the ``stale_after``
#: that goes with it. A change to these alone is no change for the summary.
VERIFY_FIELDS = {"verified", "stale_after"}
#: A person's id as ``verified[].by`` holds it: ``human:`` and a name or address.
_PERSON = re.compile(r"human:[A-Za-z0-9._@+-]+")
#: A front matter line that starts a top-level key.
_KEY = re.compile(r"[^\s#-][^:]*:")
#: A trailing YAML comment and the space before it.
_COMMENT = re.compile(r"(?:^|\s+)#.*$")


def outside_verify(text: str | None) -> tuple[object, str] | None:
    """``text`` without ``verified`` and ``stale_after``, to compare two versions of a file by.

    None for a missing file. A file whose front matter does not parse is
    compared whole.
    """
    if text is None:
        return None
    try:
        parsed = split_front_matter(text)
    except BadFrontMatter:
        return None, text
    return without(parsed[0], VERIFY_FIELDS), parsed[1]


def _block(lines: list[str], start: int) -> int:
    """The index after the last line of the top-level value that starts at ``lines[start]``."""
    end = start + 1
    while end < len(lines) and not _KEY.match(lines[end]) and lines[end].strip():
        end += 1
    return end


def with_entry(head: list[str], by: str, at: str) -> list[str]:
    """``head`` (the front matter lines) with ``{by, at}`` appended to its ``verified`` list.

    A trailing comment on the ``verified:`` line stays on that line.

    Raises
    ------
    ConceptError
        When ``verified`` is in a form this cannot extend, such as a
        multi-line flow list.
    """
    item = [f"  - by: {by}", f"    at: {at}"]
    starts = [i for i, line in enumerate(head) if line.startswith("verified:")]
    if not starts:
        return [*head, "verified:", *item]
    k = starts[0]
    end = _block(head, k)
    value = head[k].split(":", 1)[1]
    found = _COMMENT.search(value)
    comment = found.group(0) if found else ""
    rest = value[: found.start()].strip() if found else value.strip()
    body = head[k + 1 : end]
    if rest in ("", "~", "null", "[]"):
        if not body:
            return [*head[:k], f"verified:{comment}", *item, *head[end:]]
        indent = len(body[0]) - len(body[0].lstrip())
        pad = " " * indent
        if body[0].lstrip().startswith("- "):
            item = [f"{pad}- by: {by}", f"{pad}  at: {at}"]
            return [*head[:end], *item, *head[end:]]
        # one mapping: make it the list's first item, then add ours
        mapped = [pad + "- " + body[0][indent:]] + [
            pad + "  " + line[indent:] for line in body[1:]
        ]
        item = [f"{pad}- by: {by}", f"{pad}  at: {at}"]
        return [*head[:k], f"verified:{comment}", *mapped, *item, *head[end:]]
    flow = f"{{by: {json.dumps(by)}, at: {json.dumps(at)}}}"
    if not body and rest.startswith("[") and rest.endswith("]"):
        line = f"verified: {rest[:-1].rstrip()}, {flow}]{comment}"
        return [*head[:k], line, *head[end:]]
    if not body and rest.startswith("{") and rest.endswith("}"):
        return [*head[:k], f"verified: [{rest}, {flow}]{comment}", *head[end:]]
    raise ConceptError(
        "its verified field is in a form kmctl cannot extend; rewrite it as a "
        "block list (verified:, then '  - by: human:<id>' and '    at: <time>')"
    )
