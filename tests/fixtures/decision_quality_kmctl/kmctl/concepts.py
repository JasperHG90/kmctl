"""The fake kmctl's ``new_concept``, with the real one's signature for the arguments run_arm.py passes."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import NamedTuple

from kmctl import VERSION


class NewConcept(NamedTuple):
    """What the real ``new_concept`` returns, as far as run_arm.py reads it."""

    id: str
    path: str


def new_concept(
    root: Path, kind: str, title: str, description: str, now: datetime | None = None
) -> NewConcept:
    """Write the next decision record's skeleton and its index entry."""
    now = now or datetime.now(UTC)
    section = root / ".okf" / "decisions"
    number = len(list(section.glob("[0-9]*.md"))) + 1
    slug = "-".join(title.lower().split())
    rel = f"{number:04d}-{slug}.md"
    (section / rel).write_text(
        f'---\ntype: {kind}\ntitle: "ADR {number:04d}: {title}"\ndescription: "{description}"\n'
        f"generated:\n  by: process:kmctl/{VERSION}\n  at: {now.strftime('%Y-%m-%dT%H:%M:%SZ')}\n---\n\n"
        f"# ADR {number:04d}: {title}\n\n## Context\n\n## Decision\n\n## Consequences\n",
        encoding="utf-8",
    )
    with (section / "index.md").open("a", encoding="utf-8") as index:
        index.write(f"- [ADR {number:04d}: {title}]({rel}): {description}\n")
    return NewConcept(id=f"decisions/{rel[:-3]}", path=f".okf/decisions/{rel}")
