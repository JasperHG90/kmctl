"""The SessionStart hook scripts kmctl's package ships, run as APM 0.39 deploys them (invariant I1).

Each harness's sub-package holds ``kmctl-briefing.sh``, and its hooks.json
runs it with ``sh "${CLAUDE_PLUGIN_ROOT}/kmctl-briefing.sh"``, a placeholder
APM rewrites to where it deploys the script. These tests run that command
with the placeholder set to the sub-package, with kmctl missing, failing and
working, and check each run exits 0. Antigravity fails a hook whose stdout
is not JSON, so its script must print JSON every time.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from kmctl import plugin

ROOT = Path(__file__).resolve().parents[3]
PACKAGE = ROOT / "packages" / "kmctl" / "apm"
#: What the fake kmctl prints for a working briefing, per harness.
BRIEFING = {
    "claude": "kmctl briefing (kmctl test)",
    "antigravity": json.dumps(
        {"injectSteps": [{"systemMessage": {"systemMessage": "briefing"}}]}
    ),
}


def _bin(tmp_path: Path, body: str | None) -> str:
    """A PATH with a fake kmctl running ``body``, or with no kmctl when ``body`` is None."""
    folder = tmp_path / "bin"
    folder.mkdir()
    if body is not None:
        fake = folder / "kmctl"
        fake.write_text(f"#!/bin/sh\n{body}\n")
        fake.chmod(0o755)
    return f"{folder}:/usr/bin:/bin"


def _run(
    harness: str, tmp_path: Path, path: str, stdin: str = ""
) -> subprocess.CompletedProcess[str]:
    """Run ``harness``'s shipped hook command as APM deploys it, with only ``path`` on PATH and ``stdin`` as input."""
    [group] = json.loads((PACKAGE / harness / ".apm/hooks/hooks.json").read_text())[
        "hooks"
    ]["SessionStart"]
    [hook] = group["hooks"]
    return subprocess.run(
        ["/bin/sh", "-c", hook["command"]],
        env={
            "PATH": path,
            "HOME": str(tmp_path),
            "CLAUDE_PLUGIN_ROOT": str(PACKAGE / harness),
        },
        cwd=tmp_path,
        input=stdin,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize("harness", plugin.HARNESSES)
def test_hook_script_is_shipped_beside_its_hooks_json(harness: str) -> None:
    """Each sub-package's root holds kmctl-briefing.sh, the file its hooks.json runs."""
    assert (PACKAGE / harness / plugin.HOOK_SCRIPT).is_file()


def test_claude_hook_without_kmctl_exits_zero_with_an_install_hint(
    tmp_path: Path,
) -> None:
    result = _run("claude", tmp_path, _bin(tmp_path, None))

    assert result.returncode == 0
    assert "kmctl is not installed" in result.stdout
    assert f"uv tool install {plugin.HOOK_INSTALL}" in result.stdout


def test_claude_hook_exits_zero_with_an_upgrade_hint_when_kmctl_fails(
    tmp_path: Path,
) -> None:
    result = _run("claude", tmp_path, _bin(tmp_path, "exit 3"))

    assert result.returncode == 0
    assert "kmctl briefing failed" in result.stdout
    assert f"uv tool install --force {plugin.HOOK_INSTALL}" in result.stdout


def test_claude_hook_relays_the_briefing(tmp_path: Path) -> None:
    body = f'[ "$1" = briefing ] && [ $# -eq 1 ] && echo "{BRIEFING["claude"]}"'
    result = _run("claude", tmp_path, _bin(tmp_path, body))

    assert result.returncode == 0
    assert result.stdout == BRIEFING["claude"] + "\n"


def test_antigravity_hook_without_kmctl_prints_empty_json(tmp_path: Path) -> None:
    result = _run("antigravity", tmp_path, _bin(tmp_path, None))

    assert result.returncode == 0
    assert json.loads(result.stdout) == {}


def test_antigravity_hook_prints_empty_json_when_kmctl_fails(tmp_path: Path) -> None:
    result = _run("antigravity", tmp_path, _bin(tmp_path, "echo noise; exit 3"))

    assert result.returncode == 0
    assert json.loads(result.stdout) == {}


def test_antigravity_hook_relays_the_briefing_json(tmp_path: Path) -> None:
    body = (
        '[ "$1 $2 $3" = "briefing --format antigravity" ] && '
        f"echo '{BRIEFING['antigravity']}' && echo warning >&2"
    )
    result = _run("antigravity", tmp_path, _bin(tmp_path, body))

    assert result.returncode == 0
    assert json.loads(result.stdout) == json.loads(BRIEFING["antigravity"])


def test_antigravity_hook_passes_its_stdin_to_kmctl(tmp_path: Path) -> None:
    """Antigravity sends the workspace on stdin; kmctl briefing reads it from there."""
    sent = json.dumps({"workspacePaths": [str(tmp_path)]})
    body = 'read -r line; printf \'{"got": %s}\\n\' "$line"'
    result = _run("antigravity", tmp_path, _bin(tmp_path, body), stdin=sent + "\n")

    assert result.returncode == 0
    assert json.loads(result.stdout) == {"got": json.loads(sent)}
