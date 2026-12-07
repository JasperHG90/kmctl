"""One upgrade guide takes a v0.18 repository to kmctl v1.0.0.

kmctl v1.0.0 is the 2.2.0 release re-released after 1.0.0 to 2.2.0 were
withdrawn, so the steps once spread over three guides live in one.
"""

import re
import subprocess
from pathlib import Path

from typer.testing import CliRunner

from kmctl import app

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "docs/how-to/upgrade-from-v0-18-to-v1-0.md"
GONE = ("upgrade-from-v1-0-to-v2-0", "upgrade-from-v2-0-to-v2-1")
NOTES = ROOT / ".github/release-notes"


def _flat(text: str) -> str:
    return " ".join(text.split())


def _cli_verbs() -> set[str]:
    out = re.sub(r"\x1b\[[0-9;]*m", "", CliRunner().invoke(app, ["--help"]).output)
    return set(re.findall(r"^│ (\w+)\s{2,}", out, re.MULTILINE))


def test_guide_steps_switch_apm_and_run_kmctl_init() -> None:
    """The guide installs v1.0.0, uninstalls with APM 0.33.0, installs with 0.39.3 and runs kmctl init, never kmctl update."""
    text = GUIDE.read_text()

    assert "kmctl@v1.0.0#subdirectory=packages/kmctl" in text
    assert "uvx --from apm-cli==0.33.0 apm uninstall" in text
    assert "uvx --from apm-cli==0.39.3 apm install" in text
    assert "apm-cli==0.33.0 apm install" not in text
    assert "\nkmctl init\n" in text
    assert "\nkmctl update\n" not in text
    assert "just upgrade v1.0.0\njust init\n" in text, (
        "v0.18's upgrade recipe runs no kmctl init"
    )


def test_guide_steps_list_exactly_the_cli_verbs() -> None:
    """The verbs the guide says kmctl --help lists are the verbs it does list."""
    flat = _flat(GUIDE.read_text())
    listed = re.search(r"`kmctl --help` lists what the CLI keeps: (.*?)\.", flat)

    assert listed, "the guide names the verbs kmctl --help lists"
    assert set(re.findall(r"`(\w+)`", listed.group(1))) == _cli_verbs()


def test_guide_steps_name_the_dropped_skills_and_handoffs() -> None:
    """The guide names each skill and the agent the package dropped, and says to delete .okf/handoffs/."""
    text = GUIDE.read_text()
    flat = _flat(text)

    for name in (
        "continue",
        "handoff",
        "audit",
        "architecture-review",
        "decision-log-review",
        "practices-review",
        "kmctl-auditor",
    ):
        assert f"`{name}`" in text, name
    assert "`handoffs`" in text
    assert re.search(r"\b[Dd]elete (the )?`\.okf/handoffs/`", flat), flat
    assert "practice" in flat and "proposal" in flat


def test_one_guide_and_nothing_live_names_the_others() -> None:
    """One guide covers v0.18 to v1.0, and no live file names the two it replaced."""
    guides = sorted(p.name for p in (ROOT / "docs/how-to").glob("upgrade-from-*.md"))

    assert GUIDE.name in guides
    assert [g for g in guides if g.removesuffix(".md") in GONE] == []
    assert [g for g in guides if "-to-v1-0" in g] == [GUIDE.name]
    found = subprocess.run(
        ["git", "grep", "-n", "-e", GONE[0], "-e", GONE[1], "--", "."]
        + [
            ":(exclude).loop",
            ":(exclude).okf/decisions",
            ":(exclude)tests/test_upgrade_guide.py",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    assert found == ""


def test_release_notes_link_the_one_guide_on_main() -> None:
    """The v1.0.0 notes link only the one guide, on main, and no notes file exists for the withdrawn 2.x releases."""
    notes = (NOTES / "v1.0.0.md").read_text()
    links = re.findall(r"blob/([^/]+)/docs/how-to/(upgrade-from-[\w-]+\.md)", notes)

    assert links == [("main", GUIDE.name)]
    assert sorted(p.name for p in NOTES.glob("v2.*.md")) == []
