"""The audit left kmctl for its own package, kmaudit (ADR 0043): kmctl holds and advertises none of it."""

from importlib.metadata import metadata
from pathlib import Path

from typer.testing import CliRunner

from kmctl import app

ROOT = Path(__file__).resolve().parents[3]


def test_kmctl_has_no_audit_group() -> None:
    result = CliRunner().invoke(app, ["audit", "--help"])

    assert result.exit_code == 2
    assert "No such command 'audit'" in result.output


def test_kmctl_has_no_audit_extra() -> None:
    extras = metadata("kmctl").get_all("Provides-Extra") or []

    assert "audit" not in extras


def test_readme_mentions_both_packages_and_links_kmaudit() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    assert "packages/kmaudit/README.md" in readme
