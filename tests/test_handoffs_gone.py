"""kmctl v2.1.0 dropped handoffs: only an allow-listed set of tracked files still names them.

History stays as it was: the loop's records, the log, prototypes, decision
records and published release notes are left out of the search.
"""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

#: Paths whose history names handoffs and is never rewritten.
HISTORY = (
    ".loop",
    ".okf/log.md",
    ".okf/prototypes",
    ".okf/decisions",
    ".github/release-notes",
)

#: The tracked files that may still name handoffs, each with why.
ALLOWED = {
    # Upgrade guides: history, and the guide that says handoffs are gone.
    "docs/how-to/upgrade-from-v0-18-to-v1-0.md": "upgrade guide",
    "docs/how-to/upgrade-from-v1-0-to-v2-0.md": "upgrade guide",
    "docs/how-to/upgrade-from-v2-0-to-v2-1.md": "names the removal",
    "docs/how-to/README.md": "the generated index lists that guide's description",
    # Tests that assert the removal, or name removed verbs and skills.
    "tests/test_handoffs_gone.py": "this test",
    "tests/test_skills.py": "asserts the upgrade guides name the removal",
    "packages/kmctl/tests/test_handoffs_removed.py": "asserts the removal",
    "packages/kmctl/tests/test_help.py": "lists the CLI verbs v1.0 removed",
    "packages/kmctl/tests/test_apm_package.py": "lists the skills v2.0 removed",
    # pin.py's handoff_pin hands a command to the pinned kmctl; not this feature.
    "packages/kmctl/src/kmctl/pin.py": "another meaning",
    # okf's own files, pinned from okf; "handoff points" is plain English there.
    ".claude/agents/bundle-weaver.md": "okf's file",
    "packages/kmctl/apm/.apm/agents/bundle-weaver.md": "okf's file",
    ".claude/skills/backfill/SKILL.md": "okf's file",
    "tests/fixtures/agent-report-46024647635.json": "a recorded agent report",
    # A proposal not built; proposals are history once written.
    ".okf/proposals/kmctl-structure-only.md": "a proposal",
}


def test_only_allow_listed_files_name_handoffs() -> None:
    excluded = [f":(exclude){p}" for p in HISTORY]
    found = subprocess.run(
        ["git", "grep", "-il", "handoff", "--", ".", *excluded],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert found.returncode in (0, 1), found.stderr
    named = set(found.stdout.split())

    assert named - ALLOWED.keys() == set()
