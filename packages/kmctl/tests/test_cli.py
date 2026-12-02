from pathlib import Path

from helpers import plain
from typer.testing import CliRunner

from kmctl import app


def test_version_prints_the_package_version() -> None:
    result = CliRunner().invoke(app, ["--version"])

    assert result.exit_code == 0
    assert result.stdout.startswith("kmctl ")


def test_update_removed_exits_2_as_an_unknown_command() -> None:
    """kmctl update is gone: apm install then kmctl init does the job (ADR 0079)."""
    runner = CliRunner()
    result = runner.invoke(app, ["update"])

    assert result.exit_code == 2
    assert "No such command 'update'" in plain(result.output)
    assert " update " not in plain(runner.invoke(app, ["--help"]).stdout)


def test_update_removed_with_its_cleanup_helpers_and_old_check() -> None:
    """update's helpers, tidy and drop_apm_okf_stop, are gone, and doctor runs no antigravity.apm-hooks check."""
    from kmctl import antigravity, doctor, plugin

    assert not hasattr(plugin, "tidy")
    assert not hasattr(antigravity, "drop_apm_okf_stop")
    source = Path(doctor.__file__).read_text()
    assert "antigravity.apm-hooks" not in source
    assert '"antigravity.okf-stop"' in source or "okf-stop" in source
