"""The Hermes plugin in packages/kmctl/apm (ADR 0091), loaded as Hermes loads it, with a stub ctx and a fake kmctl."""

from __future__ import annotations

import importlib.util
import os
import time
from collections.abc import Callable, Mapping
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
import yaml

PACKAGE = Path(__file__).resolve().parents[1] / "packages" / "kmctl" / "apm"
BRIEFING = "kmctl briefing (kmctl 0.0.0)"
#: Like the real kmctl, it does not look for .okf/ above its --path.
PRINT_BRIEFING = f"""if [ -d "$3/.okf" ]; then echo '{BRIEFING}'; else echo 'kmctl is not initialized'; fi"""


class Ctx:
    """Records what the plugin registers, in place of Hermes' PluginContext."""

    def __init__(self) -> None:
        self.sections: dict[str, Callable[[Mapping[str, Any]], str]] = {}
        self.skills: list[tuple[str, Path]] = []

    def register_system_prompt_section(
        self, id: str, content: Callable[[Mapping[str, Any]], str]
    ) -> None:
        self.sections[id] = content

    def register_skill(self, name: str, path: Path) -> None:
        self.skills.append((name, path))


@pytest.fixture
def module() -> ModuleType:
    """The plugin's __init__.py, loaded by path."""
    spec = importlib.util.spec_from_file_location(
        "hermes_kmctl", PACKAGE / "__init__.py"
    )
    assert spec and spec.loader
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


@pytest.fixture
def section(module: ModuleType) -> Callable[[Mapping[str, Any]], str]:
    """The one prompt section ``register`` adds."""
    ctx = Ctx()
    module.register(ctx)
    [content] = ctx.sections.values()
    return content


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A folder with an .okf/ bundle."""
    root = tmp_path / "repo"
    (root / ".okf").mkdir(parents=True)
    return root


@pytest.fixture
def fake_kmctl(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[..., Path]:
    """Put a shell script named kmctl first on PATH; it logs its arguments, then runs ``body``."""

    def put(body: str = PRINT_BRIEFING) -> Path:
        log = tmp_path / "calls.log"
        script = tmp_path / "bin" / "kmctl"
        script.parent.mkdir(exist_ok=True)
        script.write_text(f'#!/bin/sh\necho "$*" >> "{log}"\n{body}\n')
        script.chmod(0o755)
        monkeypatch.setenv("PATH", f"{script.parent}{os.pathsep}/usr/bin:/bin")
        return log

    return put


@pytest.mark.parametrize("below", [".", "src/app"])
def test_briefing_joins_the_prompt_in_an_okf_repository(
    section: Callable[..., str], repo: Path, fake_kmctl: Callable[..., Path], below: str
) -> None:
    """The section holds the repository's briefing, from its root and from a subfolder."""
    log = fake_kmctl()
    folder = repo / below
    folder.mkdir(parents=True, exist_ok=True)

    text = section({"cwd": str(folder)})

    assert BRIEFING in text
    assert log.read_text() == f"briefing --path {repo}\n"


@pytest.mark.parametrize("below", [".", "src/app"])
def test_section_ends_with_the_absolute_path_for_the_mcp_tools(
    section: Callable[..., str], repo: Path, fake_kmctl: Callable[..., Path], below: str
) -> None:
    """Hermes starts MCP servers outside the session's folder, so the last line names the repository."""
    fake_kmctl()
    folder = repo / below
    folder.mkdir(parents=True, exist_ok=True)

    lines = section({"cwd": str(folder)}).splitlines()

    assert lines[0] == BRIEFING
    assert f"path={repo} " in lines[-1]
    assert "kmctl's MCP tools" in lines[-1]


def test_no_okf_folder_adds_nothing(
    section: Callable[..., str], tmp_path: Path, fake_kmctl: Callable[..., Path]
) -> None:
    """A chat outside a repository with .okf/ gets no section, and kmctl does not run."""
    log = fake_kmctl()
    folder = tmp_path / "plain"
    folder.mkdir()

    for info in ({"cwd": str(folder)}, {"cwd": ""}, {"cwd": None}, {}):
        assert section(info) == "", info
    assert not log.exists()

    (folder / ".okf").mkdir()
    assert section({"cwd": str(folder)}) != ""


@pytest.mark.parametrize("case", ["missing", "failing", "slow", "silent"])
def test_kmctl_missing_failing_or_slow_adds_nothing(
    module: ModuleType,
    section: Callable[..., str],
    repo: Path,
    fake_kmctl: Callable[..., Path],
    monkeypatch: pytest.MonkeyPatch,
    case: str,
) -> None:
    """No kmctl, a failing, slow or silent one: an empty section and no exception (I1)."""
    if case == "missing":
        monkeypatch.setenv("PATH", str(repo))
    else:
        fake_kmctl(
            {
                "failing": "echo partial; exit 1",
                "slow": "exec sleep 20",
                "silent": "exit 0",
            }[case]
        )
    if case == "slow":
        monkeypatch.setattr(module, "TIMEOUT", 0.5)
    start = time.monotonic()

    assert section({"cwd": str(repo)}) == ""
    assert time.monotonic() - start < 10


def test_kmctl_runs_without_pythonpath(
    section: Callable[..., str],
    repo: Path,
    fake_kmctl: Callable[..., Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Hermes' PYTHONPATH holds its own packages, which crash kmctl; the rest of the environment stays."""
    fake_kmctl('echo "pythonpath=${PYTHONPATH-unset} marker=$MARKER"')
    monkeypatch.setenv("PYTHONPATH", "/hermes/site-packages")
    monkeypatch.setenv("MARKER", "kept")

    text = section({"cwd": str(repo)})

    assert "pythonpath=unset marker=kept" in text
    assert os.environ["PYTHONPATH"] == "/hermes/site-packages"


def test_registers_the_apm_package_s_skills(module: ModuleType) -> None:
    """Hermes gets the skill folders APM installs, in place."""
    ctx = Ctx()
    module.register(ctx)

    skills = PACKAGE / ".apm" / "skills"
    assert ctx.skills == [
        (name, skills / name / "SKILL.md") for name in ("decision-gaps", "write-docs")
    ]
    assert {name for name, _ in ctx.skills} == {
        p.name for p in skills.iterdir() if p.is_dir()
    }
    assert all(path.is_file() for _, path in ctx.skills)


def test_manifest_names_kmctl_at_the_package_version() -> None:
    """The name prefixes the skills (kmctl:write-docs); the version is the release's."""
    manifest = yaml.safe_load((PACKAGE / "plugin.yaml").read_text())
    package = yaml.safe_load((PACKAGE / "apm.yml").read_text())

    assert manifest["name"] == "kmctl"
    assert manifest["version"] == str(package["version"])
