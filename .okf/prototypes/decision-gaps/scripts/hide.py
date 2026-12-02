"""Hide a unit's decision: drop decision files from its changes and decision sentences from its text.

``strip`` removes every sentence that names an ADR, a decision record or a
recorded choice; ``leaks`` says whether text still names one after that.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

LEAK = re.compile(
    r"\b(ADRs?|decisions?|decided|recorded|records? (that|why|the))\b"
    r"|\.okf/|summary\.md|log\.md|\bnext free\b|\bthe number\b",
    re.I,
)
_SENTENCE = re.compile(r"(?<=[.!?;])\s+|\n\s*[-*]\s+")
HIDDEN_PATHS = re.compile(r"^\.(okf|loop)/")


def strip(text: str) -> str:
    """``text`` without the sentences or bullets that name an ADR or a decision."""
    parts = _SENTENCE.split(text)
    return " ".join(" ".join(p.split()) for p in parts if p.strip() and not LEAK.search(p))


def leaks(text: str) -> bool:
    """Whether ``text`` still names an ADR or a decision."""
    return bool(LEAK.search(text))


def visible_files(files: list[list[str]]) -> list[list[str]]:
    """The unit's (status, path) changes outside the bookkeeping folders .okf/ and .loop/, for every unit alike."""
    return [f for f in files if not HIDDEN_PATHS.match(f[1])]


def _loop_snapshot(repo: Path) -> str | None:
    """The last commit that still tracked .loop/; .loop/ is local since it was untracked."""
    out = subprocess.run(
        ["git", "-C", str(repo), "log", "--diff-filter=D", "--format=%H", "-1", "--", ".loop/plans"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    return f"{out}^" if out else None


def _plan_texts(repo: Path, rels: tuple[str, ...]):
    """Each plan's text: first as git held it before .loop/ went local, then from the working tree."""
    snapshot = _loop_snapshot(repo)
    for rel in rels:
        if snapshot:
            shown = subprocess.run(
                ["git", "-C", str(repo), "show", f"{snapshot}:{rel}"],
                capture_output=True,
                text=True,
                check=False,
            )
            if shown.returncode == 0:
                yield shown.stdout
                continue
        if (repo / rel).exists():
            yield (repo / rel).read_text()


def intent(repo: Path, slug: str | None) -> str:
    """The Intent section of the ticket's plan, or '' when the unit has no plan."""
    if not slug:
        return ""
    rels = (f".loop/plans/{slug}/README.md", f".loop/archive/{slug}/plans/README.md")
    for body in _plan_texts(repo, rels):
        if "## Intent" in body:
            return body.split("## Intent", 1)[1].split("\n## ", 1)[0].strip()
    return ""
