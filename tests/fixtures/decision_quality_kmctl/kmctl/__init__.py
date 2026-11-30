"""A fake kmctl for the decision-quality arm runner's tests.

It has the surface run_arm.py uses at any ref: ``kmctl init``, ``kmctl
briefing`` and ``kmctl check --json``, plus ``kmctl new``, which the runner
must never call. Its check has a body cap of 50 words on decision records,
the way the after ref's check will have one, and always reports one finding
on ``.okf/log.md``, bookkeeping the runner must not pass back to the writer,
and a link finding for a link to ``missing.md``, which it must not pass back
either.
Every call appends its arguments to the file named by ``FAKE_KMCTL_LOG``.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

VERSION = "9.9.9"
CAP = 50


def _log(argv: list[str]) -> None:
    """Append ``argv`` to the call log, when the test set one."""
    log = os.environ.get("FAKE_KMCTL_LOG")
    if log:
        with open(log, "a", encoding="utf-8") as out:
            out.write(" ".join(argv) + "\n")


def _body_words(text: str) -> int:
    """Words after the front matter."""
    return (
        len(text.split("\n---", 1)[1].split())
        if text.startswith("---")
        else len(text.split())
    )


def main() -> None:
    """Run one fake kmctl verb from ``sys.argv``."""
    argv = sys.argv[1:]
    _log(argv)
    root = Path.cwd()
    verb = argv[0] if argv else ""
    if verb == "init":
        (root / ".okf" / "decisions").mkdir(parents=True, exist_ok=True)
        (root / ".okf" / "index.md").write_text("# Index\n", encoding="utf-8")
        (root / ".okf" / "log.md").write_text(
            f"# Log\n\n{datetime.now(UTC).isoformat()}\n", encoding="utf-8"
        )
        (root / ".okf" / "decisions" / "index.md").write_text(
            "# Decisions\n", encoding="utf-8"
        )
        (root / "CLAUDE.md").write_text(
            "<!-- kmctl:start -->\nRecord each choice.\n<!-- kmctl:end -->\n",
            encoding="utf-8",
        )
    elif verb == "briefing":
        print(f"kmctl briefing (kmctl {VERSION})\nRecord each choice as a decision.")
    elif verb == "check":
        findings = [
            {
                "check": "log",
                "file": ".okf/log.md",
                "line": 1,
                "message": "log is behind",
                "level": "warning",
            }
        ]
        for path in sorted((root / ".okf" / "decisions").glob("[0-9]*.md")):
            text = path.read_text(encoding="utf-8")
            words = _body_words(text)
            if "](missing.md)" in text:
                findings.append(
                    {
                        "check": "link",
                        "file": path.relative_to(root).as_posix(),
                        "line": 1,
                        "message": "link to missing.md does not exist",
                        "level": "error",
                    }
                )
            if words > CAP:
                findings.append(
                    {
                        "check": "decision-length",
                        "file": path.relative_to(root).as_posix(),
                        "line": 1,
                        "message": f"body has {words} words; the cap is {CAP}",
                        "level": "error",
                    }
                )
        print(json.dumps(findings))
        sys.exit(1 if any(f["level"] == "error" for f in findings) else 0)
    else:
        print(f"fake kmctl: {verb} is not supported", file=sys.stderr)
        sys.exit(2)
