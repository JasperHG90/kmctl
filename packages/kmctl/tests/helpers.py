"""Plain helpers kmctl's tests import: constants and functions, not fixtures.

Fixtures and the network-retry hook stay in conftest.py beside this file.
"""

import os
import re
import shutil
import socket
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

from kmctl.accept import unfilled, without_comments

ROOT = Path(__file__).resolve().parents[3]
VALIDATOR = ROOT / "tests" / "vendor" / "okf" / "okf_validate.py"

# typer forces a colour terminal on GitHub Actions, so help carries ANSI codes.
ANSI = re.compile(r"\x1b\[[0-9;]*m")
#: A log people keep by hand, with no final newline, so any write kmctl makes to
#: it shows. kmctl never writes to .okf/log.md (ADR 0066).
HAND_LOG = b"# Log\n\n## 2026-01-01\n\n- Wrote this line by hand."
#: The decision bar, word for word as the rules, the CLAUDE.md block, the
#: how-to and the decision-gaps judge state it. The decision-quality gold set
#: was labelled against the first bar, which
#: .okf/prototypes/decision-quality/scripts/common.py keeps unchanged.
DECISION_BAR = (
    "A decision record is written when a choice changes how the team builds "
    "software (process, architecture, conventions, the toolchain), even when a "
    "file in the change holds it, unless a check (a test or a lint that fails "
    "when someone breaks the choice) already enforces it. A product feature is "
    "not a decision by itself, and neither is a detail inside a choice already "
    'recorded: "we use prek" needs a record; "we add a pytest hook to prek" '
    "does not."
)
#: The sentence that leads the decision duty in the CLAUDE.md block and the
#: Decisions section of every okf-bundle rule copy, right before DECISION_BAR.
DECISION_LEAD = (
    "When a choice meets this bar, write its draft record in the same change, "
    "without being asked:"
)
#: The fix for a stale fact in an accepted record, as every surface words it.
CORRECTION_FIX = "dated line under `## Corrections`"


def plain(text: str) -> str:
    """``text`` without ANSI colour codes: what a reader sees."""
    return ANSI.sub("", text)


#: A line for each section and subsection of the decision template, so a test's draft is filled in.
FILLER = {
    "## Context": "Jobs pile up when the worker restarts.",
    "### Who this affects": "The team that runs the workers.",
    "## Decision": "We chose a queue over direct calls because jobs must survive a restart.",
    "## Consequences": "- Workers read from the queue.",
    "### What becomes easier": "- Workers read from the queue.",
    "### What becomes harder": "- The queue is one more service to run.",
    "### Risks we accept": "- A full queue drops jobs.",
    "## Revisit when": "- Jobs no longer need to survive a restart.",
}


def fill(path: Path) -> None:
    """Write a line into each empty section of the decision record at ``path``, so it can be accepted.

    A record that is not a draft is written, so its author deletes the
    template's comments too, as kmctl check asks (check decision-comment).
    """
    text = path.read_text()
    for heading, line in FILLER.items():
        if f"{heading} is empty" in unfilled(text):
            text = text.replace(f"{heading}\n", f"{heading}\n\n{line}\n", 1)
    if "\nstatus: draft\n" not in text.split("\n---\n", 1)[0] + "\n":
        text = without_comments(text)
    path.write_text(text)


def okf_validate(bundle: Path) -> subprocess.CompletedProcess[str]:
    """Run the pinned okf validator in strict mode on ``bundle``."""
    return subprocess.run(
        [sys.executable, str(VALIDATOR), str(bundle), "--strict"],
        capture_output=True,
        text=True,
        check=False,
    )


# A real install: this tree on a local git server, and a scratch consumer ----


def _free_port() -> int:
    """A TCP port on 127.0.0.1 that nothing listens on now."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _git(*args: str, cwd: Path) -> None:
    """Run git in ``cwd``, failing the test with its stderr."""
    res = subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=False
    )
    assert res.returncode == 0, res.stderr


def bumped_version() -> str:
    """A test-only release one minor past this kmctl's version: newer than v0.12.2, and not the running CLI's."""
    major, minor, *_ = version("kmctl").split(".")
    return f"{major}.{int(minor) + 1}.0"


def tree_repo(dest: Path, *, bump: bool = False) -> Path:
    """Copy this tree's files (not git-ignored ones) into a new git repository at ``dest``, tagged v<version>.

    With ``bump``, ``scripts/release.py set`` first moves the copy to
    ``bumped_version()``, and the tag names that version. A copy installed
    from git then builds from packages/kmctl, as releases after v0.12.2 do
    (ADR 0044), and its tag, apm.yml files, copier default and CLI agree.
    """
    dest.mkdir(parents=True, exist_ok=True)
    files = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        capture_output=True,
        check=True,
    ).stdout.split(b"\0")
    for name in filter(None, files):
        src = ROOT / os.fsdecode(name)
        if src.is_file():
            (dest / os.fsdecode(name)).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest / os.fsdecode(name))
    release = version("kmctl")
    if bump:
        release = bumped_version()
        subprocess.run(
            [sys.executable, str(dest / "scripts" / "release.py"), "set", release],
            cwd=dest,
            capture_output=True,
            check=True,
        )
    _git("init", "-q", "-b", "main", cwd=dest)
    # No background gc: it repacks objects while a test clones the repository.
    _git("config", "gc.auto", "0", cwd=dest)
    _git("add", "-A", cwd=dest)
    _git(
        *("-c", "user.email=t@e.invalid", "-c", "user.name=t"),
        *("commit", "-qm", "tree"),
        cwd=dest,
    )
    _git("tag", f"v{release}", cwd=dest)
    return dest


def apm_install(consumer: Path, served: str, targets: str) -> str:
    """Install kmctl's package as a user does: the apm.yml entry, apm install, kmctl init.

    The entry names ``served`` at this kmctl's tag, under the folder this tree
    keeps the package in (``plugin.PACKAGE_PATH``); APM at ``plugin.APM_CLI``
    runs through uvx. Returns kmctl init's output; fails the test when a step
    fails.
    """
    import yaml
    from typer.testing import CliRunner

    from kmctl import app, plugin

    entry = {
        "git": served,
        "path": plugin.PACKAGE_PATH,
        "ref": f"v{version('kmctl')}",
        "allow_insecure": True,
    }
    manifest = {
        "name": "consumer",
        "version": "0.1.0",
        "dependencies": {"apm": [entry]},
        "targets": targets.split(","),
    }
    (consumer / "apm.yml").write_text(yaml.safe_dump(manifest))
    proc = subprocess.run(
        ["uvx", "--from", plugin.APM_CLI, "apm", "install", "--allow-insecure"],
        cwd=consumer,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    result = CliRunner().invoke(app, ["init"])
    assert result.exit_code == 0, result.output
    return result.stdout
