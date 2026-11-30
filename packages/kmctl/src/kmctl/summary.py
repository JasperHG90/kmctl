"""The bundle summary, ``.okf/summary.md``: its path and word limit (ADR 0027, ADR 0069).

The summary is the bundle's first page: what the knowledge says as a whole,
citing its concepts. It is best-effort: the agent updates it when a change
makes it wrong, and nothing checks that it is current (ADR 0069). Only its
length is checked: a body over ``WORD_LIMIT`` words is a warning.
"""

import subprocess
from pathlib import Path

#: The summary's path from the repository root.
SUMMARY = ".okf/summary.md"
#: The most words the summary's body may hold, outside its front matter.
WORD_LIMIT = 500


def _git(root: Path, *args: str) -> str | None:
    """The output of ``git -C root ARGS``, or None when it fails."""
    proc = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        stdin=subprocess.DEVNULL,
        text=True,
        check=False,
    )
    return proc.stdout if proc.returncode == 0 else None


def body_words(text: str) -> int:
    """How many words ``text``, a page, holds outside its front matter."""
    text = text.replace("\r\n", "\n")
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            text = text[end + 4 :]
    return len(text.split())
