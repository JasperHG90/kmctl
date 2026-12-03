"""Scans of the whole tree, kmaudit's code included, so the repo test job runs them on every change.

kmctl's test job skips a change that touches only kmaudit's code (ci.yml's
changes job), so a scan that reads kmaudit's files cannot live there.
"""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# The audit left kmctl for its own package, kmaudit (ADR 0043). ---------------

#: Where `kmctl audit` may still be written: loop history, the bundle's log and
#: prototypes, decision records (accepted ones keep their history notes,
#: superseded ones their text), and the Action's own audit-mode refusal, which
#: is kmctl's CI audit, not the audit that moved.
ALLOWED = (
    ":(exclude).loop",
    ":(exclude).okf/log.md",
    ":(exclude).okf/prototypes",
    ":(exclude).okf/decisions",
    ":(exclude)action.yml",
    ":(exclude)docs/how-to/install-the-plugin-and-the-ci-action.md",
    ":(exclude)tests/test_repo_scans.py",
)


def test_no_file_mentions_kmctl_audit_outside_history() -> None:
    found = subprocess.run(
        [
            "git",
            "grep",
            "-n",
            "-e",
            "kmctl audit",
            "-e",
            "kmctl\\[audit\\]",
            "--",
            ".",
            *ALLOWED,
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    ).stdout

    assert found == ""


# The repository's old name. ---------------------------------------------------

#: The repository's name until it was renamed; now nothing names it.
OLD_REPO = "JasperHG90/Knowledge-management"


def _tracked() -> list[str]:
    """Tracked files outside the records: .okf/decisions/, .loop/ and prototypes' raw results.

    A prototype's ``results/`` folder holds what a run read and wrote, quoting
    past commits word for word, so it keeps the old name as history does.
    """
    out = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.split()
    return [
        f
        for f in out
        if not f.startswith((".okf/decisions/", ".loop/"))
        and not (f.startswith(".okf/prototypes/") and "/results/" in f)
    ]


def test_old_name_nowhere_outside_the_records() -> None:
    old = OLD_REPO.lower()
    naming = {
        f
        for f in _tracked()
        if (ROOT / f).is_file() and old in (ROOT / f).read_text(errors="ignore").lower()
    }

    assert {f for f in naming if "/tests/" not in f"/{f}"} == set()


# The decision bar's old exemption. --------------------------------------------

#: Where test_no_old_bar_exemption looks for the old exemption.
LIVE_SURFACES = ("packages", "docs", ".claude", ".okf/decisions", "tests")
#: Files that keep the old bar on purpose: the frozen decision-quality
#: prototype's test.
OLD_BAR_FROZEN = (ROOT / "tests" / "test_decision_quality_prototype.py",)


def test_no_old_bar_exemption() -> None:
    """No live surface exempts a choice that "code or (a) lint" enforces, split across lines or not; only a check does."""
    old = re.compile(r"code\s+or\s+(a\s+)?lint", re.IGNORECASE)
    hits = [
        path.relative_to(ROOT).as_posix()
        for top in LIVE_SURFACES
        for path in sorted((ROOT / top).rglob("*"))
        if path.suffix in {".md", ".py"}
        and path.is_file()
        and path.resolve() not in OLD_BAR_FROZEN
        and old.search(" ".join(path.read_text().split()))
    ]

    assert hits == [], hits
