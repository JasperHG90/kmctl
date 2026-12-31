"""kmctl doctor: one ok, warn or fail line per check, a fix on every warning and failure, read only and offline.

No test without a marker runs the real APM, claude or agy. ``FakeTools``
stands in for uvx (whose ``apm install`` writes the files and the lock as APM
0.39.3 would), uv (whose offline ``apm --version`` doctor runs),
claude, git and agy. PATH holds only those fakes, so a test removes one to
make a tool missing. HOME, CLAUDE_CONFIG_DIR and XDG_DATA_HOME point at
scratch folders. The ``integration`` test runs the real APM 0.39.3 against
this tree served from a local git server.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import pytest
import respx
import yaml
from fixtures.fake_tools import FakeTools
from helpers import apm_install, plain
from typer.main import get_command
from typer.testing import CliRunner, Result

from kmctl import antigravity, app, doctor, plugin

ROOT = Path(__file__).resolve().parents[3]
SKILLS = ROOT / "packages" / "kmctl" / "apm" / ".apm" / "skills"
SKILL_NAMES = sorted(p.name for p in SKILLS.iterdir() if p.is_dir())
COMMANDS = ROOT / "docs" / "reference" / "commands.md"
INSTALL_HOW_TO = ROOT / "docs" / "how-to" / "install-the-plugin-and-the-ci-action.md"
REF = f"v{version('kmctl')}"
FOLDERS = {"claude": ".claude", "antigravity": ".agents"}
AGENT = "---\nname: {name}\ndescription: d\ntools: Read, Bash\n---\n\nYou {name}.\n"
AG_FIX = "run apm install --target antigravity (kmctl's package must be in apm.yml)"
CLAUDE_FIX = "run apm install --target claude (kmctl's package must be in apm.yml)"
SWITCH_FIX = plugin.SWITCH_FIX
#: kmctl's SessionStart hook command as APM 0.39.3 deploys it (spike:apm-039-compat/5).
DEPLOYED_HOOK = {
    "claude": 'sh "${CLAUDE_PROJECT_DIR}/.claude/hooks/claude/kmctl-briefing.sh"',
    "antigravity": 'sh "./hooks/antigravity/kmctl-briefing.sh"',
}
#: The inline hook APM 0.33.0 installed from kmctl up to v1.0.0.
INLINE_HOOK = "command -v kmctl >/dev/null 2>&1 || exit 0; kmctl briefing; exit 0"


KMCTL_GIT = "https://github.com/JasperHG90/kmctl.git"
#: The last release whose package sat in apm/ (kmctl.plugin.LAST_ROOT_RELEASE).
ROOT_RELEASE = "v0.12.2"


def _update_fix(harness: str, entry: dict[str, str] | None = None) -> str:
    """Doctor's update fix: the whole entry for this CLI (``entry``, by default ``new_entry()``)."""
    return (
        f"set kmctl's entry in apm.yml to {json.dumps(entry or plugin.new_entry())}, "
        f"run apm install --target {harness}"
    )


#: Every id a complete install for both harnesses reports, in order.
ALL_IDS = [
    "kmctl.version",
    "dep.uv",
    "dep.git",
    "dep.apm",
    "dep.claude",
    "dep.agy",
    "init.okf",
    "init.docs",
    "kmctl.harness",
    "claude.lock",
    "claude.files",
    "claude.okf-skills",
    "claude.hook",
    "claude.okf-agents",
    "claude.okf-mcp",
    "claude.kmctl-mcp",
    "antigravity.lock",
    "antigravity.files",
    "antigravity.okf-skills",
    "antigravity.hook",
    "antigravity.okf-stop",
    "antigravity.okf-mcp",
    "antigravity.kmctl-mcp",
    "antigravity.trust",
    "opencode.install",
]
#: Ids that appear only in some states: no install here, or with --online.
OTHER_IDS = ["claude.scope", "antigravity.okf-mcp-url"]


# Building an installed repository ----------------------------------------------


def _sha(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode()).hexdigest()


def _package(harnesses: tuple[str, ...]) -> tuple[dict[str, str], list[str]]:
    """kmctl's files as APM deploys them for ``harnesses``, and the folders the lock also lists."""
    files, folders = {}, []
    for harness in harnesses:
        top = FOLDERS[harness]
        for skill in SKILL_NAMES:
            folders.append(f"{top}/skills/{skill}")
            files[f"{top}/skills/{skill}/SKILL.md"] = (
                SKILLS / skill / "SKILL.md"
            ).read_text()
        files[f"{top}/rules/okf-bundle.md"] = "a rule\n"
        files[f"{top}/hooks/{harness}/kmctl-briefing.sh"] = "a hook script\n"
        if harness == "claude":
            files[f"{top}/agents/kmctl-auditor.md"] = "an agent\n"
            for name in plugin.OKF_AGENTS:
                files[f"{top}/agents/{name}.md"] = AGENT.format(name=name)
    return files, folders


def _okf(harnesses: tuple[str, ...], skill: str) -> tuple[dict[str, str], list[str]]:
    """okf's ``skill`` folder as APM deploys it for ``harnesses``."""
    files = {f"{FOLDERS[h]}/skills/{skill}/SKILL.md": f"{skill}\n" for h in harnesses}
    return files, [f"{FOLDERS[h]}/skills/{skill}" for h in harnesses]


def _lock(harnesses: tuple[str, ...], ref: str = REF, path: str | None = None) -> str:
    """An apm.lock.yaml as APM 0.39.3 writes it for kmctl's package and okf's four skill folders.

    ``path`` is the package's folder, by default the one ``ref`` keeps it in.
    """
    path = path or plugin.package_path(ref)
    kmctl = {
        "repo_url": "JasperHG90/kmctl",
        "name": "kmctl",
        "resolved_ref": ref,
        "virtual_path": path,
    }
    files, folders = _package(harnesses)
    # APM lists each sub-package's rules under its own entry (spike in review
    # round 1 of apm-hands-back): kmctl-claude at PATH/claude, and so on.
    shared = {
        p: t for p, t in files.items() if "/rules/" not in p and "/hooks/" not in p
    }
    parts = [(kmctl, (shared, folders))]
    for harness in harnesses:
        sub = {
            **kmctl,
            "name": f"kmctl-{harness}",
            "virtual_path": f"{path}/{harness}",
            "resolved_by": kmctl["repo_url"],
        }
        rules = {
            p: t
            for p, t in files.items()
            if p.startswith(
                (f"{FOLDERS[harness]}/rules/", f"{FOLDERS[harness]}/hooks/")
            )
        }
        parts.append((sub, (rules, [])))
    for skill in plugin.OKF_SKILLS:
        okf = {
            "repo_url": plugin.OKF_REPO,
            "name": skill,
            "resolved_ref": plugin.OKF_COMMIT,
            "virtual_path": f"skills/{skill}",
            "resolved_by": kmctl["repo_url"],
        }
        parts.append((okf, _okf(harnesses, skill)))
    deps = []
    for entry, (files, folders) in parts:
        deps.append(
            {
                **entry,
                "deployed_files": sorted([*files, *folders]),
                "deployed_file_hashes": {p: _sha(t) for p, t in files.items()},
            }
        )
    return yaml.safe_dump({"lockfile_version": "1", "dependencies": deps})


def _handler(command: str) -> dict[str, object]:
    """One hooks.json handler as APM writes it for Antigravity."""
    return {"type": "command", "command": command, "timeout": 10}


def _apm_writes(harnesses: tuple[str, ...], scope: str) -> dict[str, str]:
    """What the fake ``apm install`` writes, relative to where APM runs."""
    lock = ".apm/apm.lock.yaml" if scope == "user" else "apm.lock.yaml"
    out = {
        **_package(harnesses)[0],
        **{p: t for n in plugin.OKF_SKILLS for p, t in _okf(harnesses, n)[0].items()},
        lock: _lock(harnesses),
    }
    server = {"type": "stdio", **plugin.okf_mcp_server()}
    kmctl_server = {"type": "stdio", **plugin.kmctl_mcp_server()}
    servers = {plugin.MCP_NAME: server, plugin.KMCTL_MCP_NAME: kmctl_server}
    if "claude" in harnesses:
        # As APM 0.39.3 writes kmctl's package (spike:apm-039-compat/5).
        deployed = {**plugin.hook_entry(), "command": DEPLOYED_HOOK["claude"]}
        group = {"matcher": "*", "hooks": [deployed]}
        out[".claude/settings.json"] = json.dumps({"hooks": {"SessionStart": [group]}})
        out[".claude/apm-hooks.json"] = json.dumps(
            {"SessionStart": [{**group, "_apm_source": "kmctl/claude"}]}
        )
        mcp = ".claude/.claude.json" if scope == "user" else ".mcp.json"
        out[mcp] = json.dumps({"mcpServers": servers})
    if "antigravity" in harnesses:
        # APM 0.39.3 writes kmctl's SessionStart hook, and no okf Stop
        # handler: okf's skill folders bring no hooks.
        hook = {"SessionStart": [_handler(DEPLOYED_HOOK["antigravity"])]}
        out[".agents/hooks.json"] = json.dumps({"kmctl-antigravity": hook})
        out[".agents/mcp_config.json"] = json.dumps({"mcpServers": servers})
    return out


@dataclass(frozen=True)
class Setup:
    """A scratch repository, HOME and fake tools.

    Attributes
    ----------
    repo : Path
        The repository, also the working folder.
    home : Path
        HOME; CLAUDE_CONFIG_DIR is its .claude folder.
    fakes : FakeTools
        uvx, uv, claude, git and agy, alone on PATH.
    """

    repo: Path
    home: Path
    fakes: FakeTools

    def remove(self, tool: str) -> None:
        """Take ``tool`` off PATH."""
        (self.fakes.bin / tool).unlink()


@pytest.fixture
def setup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Setup:
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home / ".claude"))
    monkeypatch.setenv("XDG_DATA_HOME", str(home / ".local" / "share"))
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.chdir(repo)
    fakes = FakeTools(tmp_path, tools=("uvx", "uv", "claude", "git", "agy"))
    monkeypatch.setenv("PATH", str(fakes.bin))
    return Setup(repo, home, fakes)


def _kmctl(*args: str) -> Result:
    return CliRunner().invoke(app, list(args))


def _install(
    s: Setup, harnesses: tuple[str, ...] = ("claude", "antigravity"), *flags: str
) -> None:
    """Write what ``apm install`` leaves for ``harnesses``.

    ``_complete`` also runs ``kmctl init``, so a test of an install without
    init files can use this alone.
    """
    scope = "user" if "user" in flags else "project"
    root = s.home if scope == "user" else s.repo
    manifest = root / ".apm" / "apm.yml" if scope == "user" else root / "apm.yml"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(
        yaml.safe_dump(
            {
                "name": "repo",
                "version": "0.1.0",
                "dependencies": {"apm": [plugin.new_entry()]},
                "targets": list(harnesses),
            }
        )
    )
    for rel, text in _apm_writes(harnesses, scope).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)


def _trust(s: Setup, *folders: Path) -> None:
    """Write agy's settings, trusting ``folders`` (by default the repository)."""
    path = s.home / ".gemini" / "antigravity-cli" / "settings.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    trusted = [str(f) for f in (folders or (s.repo.resolve(),))]
    path.write_text(json.dumps({"trustedWorkspaces": trusted}))


def _complete(s: Setup, harnesses: tuple[str, ...] = ("claude", "antigravity")) -> None:
    """Install ``harnesses``, run kmctl init and trust the folder."""
    _install(s, harnesses)
    assert _kmctl("init").exit_code == 0
    _trust(s)


@pytest.fixture
def complete(setup: Setup) -> Setup:
    """A repository with a complete install for both harnesses."""
    _complete(setup)
    return setup


def _doctor(*args: str) -> tuple[Result, dict]:
    """Run ``kmctl doctor --json`` and return the result and the parsed object."""
    result = _kmctl("doctor", "--json", *args)
    assert result.exit_code in (0, 1), result.output
    return result, json.loads(result.stdout)


def _by_id(data: dict) -> dict[str, dict]:
    return {c["id"]: c for c in data["checks"]}


def _fail_line(text: str, cid: str) -> str:
    """The fail line of check ``cid`` in doctor's text output."""
    lines = [line for line in text.splitlines() if line.startswith(f"fail {cid}: ")]
    assert lines, text
    return lines[0]


def _warn_line(text: str, cid: str) -> str:
    """The warn line of check ``cid`` in doctor's text output."""
    lines = [line for line in text.splitlines() if line.startswith(f"warn {cid}: ")]
    assert lines, text
    return lines[0]


# r1: a complete install is all ok ------------------------------------------------


def test_all_ok_for_claude_and_antigravity(complete: Setup) -> None:
    result = _kmctl("doctor")

    assert result.exit_code == 0, result.output
    lines = result.stdout.splitlines()
    assert [line.split(":")[0].split()[-1] for line in lines] == ALL_IDS
    assert all(line.startswith("ok   ") for line in lines), result.stdout
    assert result.stderr == ""


def test_all_ok_for_claude_alone(setup: Setup) -> None:
    _complete(setup, ("claude",))

    result = _kmctl("doctor")

    assert result.exit_code == 0, result.output
    assert not re.search(
        r"^\S+\s+(antigravity\.|dep\.agy)", result.stdout, re.MULTILINE
    )


def test_all_ok_function_returns_results_without_the_cli(complete: Setup) -> None:
    result = doctor.run_doctor(complete.repo)

    assert result.ok
    assert [c.id for c in result.checks] == ALL_IDS
    assert all(c.fix is None for c in result.checks)


def test_all_ok_with_another_okf_mcp_server(complete: Setup) -> None:
    """An okf server under another name is kept by install, so doctor accepts it too."""
    path = complete.repo / ".mcp.json"
    path.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "okf": {"command": "uv", "args": ["okf_mcp.py"]},
                    plugin.KMCTL_MCP_NAME: plugin.kmctl_mcp_server(),
                }
            }
        )
    )

    result, data = _doctor()

    assert result.exit_code == 0, result.output
    assert "'okf'" in _by_id(data)["claude.okf-mcp"]["detail"]


def test_all_ok_with_okf_own_bundle_server(complete: Setup) -> None:
    """A bundle server that runs okf's script, as okf itself declares it, passes without kmctl's launcher."""
    path = complete.repo / ".mcp.json"
    own = {"command": "uv", "args": ["run", "${CLAUDE_PLUGIN_ROOT}/servers/okf_mcp.py"]}
    kmctl = plugin.kmctl_mcp_server()
    path.write_text(json.dumps({"mcpServers": {"bundle": own, "kmctl": kmctl}}))

    result, data = _doctor()

    assert result.exit_code == 0, result.output
    assert _by_id(data)["claude.okf-mcp"]["detail"] == (
        ".mcp.json declares okf's MCP server bundle"
    )


# r2: a broken piece fails with its name and its fix --------------------------------


def _edit(path: Path, old: str, new: str) -> None:
    path.write_text(path.read_text().replace(old, new))


def _drop_server(path: Path, name: str) -> None:
    """Take MCP server ``name`` out of the MCP file at ``path``, keeping the rest."""
    data = json.loads(path.read_text())
    del data["mcpServers"][name]
    path.write_text(json.dumps(data))


def test_kmctl_mcp_passes_for_claude_and_antigravity(complete: Setup) -> None:
    """kmctl's own MCP server, as the package declares it at this release, passes in both harnesses' files."""
    _, data = _doctor()
    checks = _by_id(data)

    for harness, shown in (
        ("claude", ".mcp.json"),
        ("antigravity", ".agents/mcp_config.json"),
    ):
        check = checks[f"{harness}.kmctl-mcp"]
        assert check["ok"] and check["status"] == "ok", check
        assert check["detail"] == f"{shown} runs kmctl mcp at {REF}"


def _drop_okf_entry(lock: Path, skill: str) -> None:
    """Take okf's ``skill`` folder out of the lock, as an install that lost it would."""
    data = yaml.safe_load(lock.read_text())
    data["dependencies"] = [
        d for d in data["dependencies"] if d.get("virtual_path") != f"skills/{skill}"
    ]
    lock.write_text(yaml.safe_dump(data))


def _okf_as_one_package(lock: Path) -> None:
    """Make the lock hold okf-skills as one package, as APM 0.33.0 installed it."""
    data = yaml.safe_load(lock.read_text())
    for dep in data["dependencies"]:
        if dep.get("repo_url") == plugin.OKF_REPO:
            dep.pop("virtual_path")
    lock.write_text(yaml.safe_dump(data))


SKILL = f".claude/skills/{SKILL_NAMES[0]}/SKILL.md"
BREAKS: dict[str, tuple[Callable[[Path], None], str, str, str]] = {
    # case: (how to break it, the check, what the line names, the fix)
    "skill": (
        lambda r: (r / SKILL).unlink(),
        "claude.files",
        f"{SKILL} is missing",
        CLAUDE_FIX,
    ),
    "skill-folder": (
        lambda r: shutil.rmtree(r / ".agents" / "skills" / SKILL_NAMES[-1]),
        "antigravity.files",
        f".agents/skills/{SKILL_NAMES[-1]} is missing",
        AG_FIX,
    ),
    "hash": (
        lambda r: (r / f".agents/skills/{SKILL_NAMES[0]}/SKILL.md").write_text("e\n"),
        "antigravity.files",
        f".agents/skills/{SKILL_NAMES[0]}/SKILL.md differs from apm.lock.yaml",
        AG_FIX,
    ),
    "okf-skill": (
        lambda r: (r / ".claude/skills/okf/SKILL.md").unlink(),
        "claude.okf-skills",
        ".claude/skills/okf/SKILL.md is missing",
        CLAUDE_FIX,
    ),
    "hook": (
        lambda r: (r / ".claude/settings.json").write_text("{}"),
        "claude.hook",
        "SessionStart hook is missing from .claude/settings.json",
        CLAUDE_FIX,
    ),
    "hook_form_inline": (
        lambda r: _edit(
            r / ".claude/settings.json",
            json.dumps(DEPLOYED_HOOK["claude"])[1:-1],
            INLINE_HOOK,
        ),
        "claude.hook",
        ".claude/settings.json holds the inline kmctl hook APM 0.33.0 installed",
        SWITCH_FIX,
    ),
    "hook_form_two_scripts": (
        lambda r: _edit(
            r / ".claude/settings.json",
            '"hooks": [{',
            '"hooks": [{"type": "command", "command": "sh kmctl-briefing.sh"}, {',
        ),
        "claude.hook",
        ".claude/settings.json holds 2 kmctl SessionStart hooks",
        "keep one of them in .claude/settings.json",
    ),
    "antigravity-hook": (
        lambda r: (r / ".agents" / "hooks.json").write_text("{}\n"),
        "antigravity.hook",
        "the kmctl SessionStart hook is missing from .agents/hooks.json",
        antigravity.APM_FIX,
    ),
    "hook_form_inline_antigravity": (
        lambda r: _edit(
            r / ".agents" / "hooks.json",
            json.dumps(DEPLOYED_HOOK["antigravity"])[1:-1],
            INLINE_HOOK,
        ),
        "antigravity.hook",
        ".agents/hooks.json holds the inline kmctl hook APM 0.33.0 installed",
        SWITCH_FIX,
    ),
    "okf_missing_from_the_lock": (
        lambda r: _drop_okf_entry(r / "apm.lock.yaml", "validate"),
        "claude.okf-skills",
        "apm.lock.yaml lists no okf skill validate",
        CLAUDE_FIX,
    ),
    "okf_missing_from_the_lock_antigravity": (
        lambda r: _drop_okf_entry(r / "apm.lock.yaml", "backfill"),
        "antigravity.okf-skills",
        "apm.lock.yaml lists no okf skill backfill",
        AG_FIX,
    ),
    "okf_missing_agent": (
        lambda r: (r / ".claude/agents/event-analyzer.md").unlink(),
        "claude.okf-agents",
        "okf's agent event-analyzer is missing for Claude Code",
        CLAUDE_FIX,
    ),
    "not_switched_okf_as_one_package": (
        lambda r: _okf_as_one_package(r / "apm.lock.yaml"),
        "claude.okf-skills",
        "apm.lock.yaml holds okf-skills as one package, as APM 0.33.0 installed it",
        SWITCH_FIX,
    ),
    "antigravity-mcp": (
        lambda r: (r / ".agents" / "mcp_config.json").unlink(),
        "antigravity.okf-mcp",
        ".agents/mcp_config.json is missing okf's MCP server",
        antigravity.APM_FIX,
    ),
    "mcp": (
        lambda r: (r / ".mcp.json").write_text("{}"),
        "claude.okf-mcp",
        "okf's MCP server bundle is missing from .mcp.json",
        CLAUDE_FIX,
    ),
    "bundle-runs-no-okf-script": (
        lambda r: _edit(r / ".mcp.json", "okf_mcp.py", "other.py"),
        "claude.okf-mcp",
        "okf's MCP server bundle in .mcp.json is not the one kmctl's package declares",
        f"take bundle out of .mcp.json, then {CLAUDE_FIX}",
    ),
    "kmctl-mcp": (
        lambda r: _drop_server(r / ".mcp.json", "kmctl"),
        "claude.kmctl-mcp",
        "kmctl's MCP server kmctl is missing from .mcp.json",
        CLAUDE_FIX,
    ),
    "kmctl-mcp-old-tag": (
        lambda r: _edit(r / ".mcp.json", f"@{REF}#", "@v0.0.1#"),
        "claude.kmctl-mcp",
        (
            "kmctl's MCP server kmctl in .mcp.json is not the one kmctl's package "
            "declares at this release"
        ),
        f"take kmctl out of .mcp.json, then {CLAUDE_FIX}",
    ),
    "antigravity-kmctl-mcp": (
        lambda r: _drop_server(r / ".agents" / "mcp_config.json", "kmctl"),
        "antigravity.kmctl-mcp",
        "kmctl's MCP server kmctl is missing from .agents/mcp_config.json",
        antigravity.APM_FIX,
    ),
    "lock": (
        lambda r: (r / "apm.lock.yaml").unlink(),
        "claude.lock",
        "apm.lock.yaml is missing",
        CLAUDE_FIX,
    ),
    "lock-antigravity": (
        lambda r: (r / "apm.lock.yaml").unlink(),
        "antigravity.lock",
        "apm.lock.yaml is missing",
        AG_FIX,
    ),
    "ref": (
        lambda r: _edit(r / "apm.lock.yaml", REF, "v0.0.1"),
        "claude.lock",
        f"apm.lock.yaml has kmctl's package at v0.0.1, this kmctl is {REF[1:]}",
        _update_fix("claude"),
    ),
    "ref-antigravity": (
        lambda r: _edit(r / "apm.lock.yaml", REF, "v0.0.1"),
        "antigravity.lock",
        "at v0.0.1",
        _update_fix("antigravity"),
    ),
    "okf": (
        lambda r: shutil.rmtree(r / ".okf"),
        "init.okf",
        ".okf/index.md is missing",
        "run kmctl init",
    ),
    "docs": (
        lambda r: shutil.rmtree(r / "docs"),
        "init.docs",
        "docs/README.md is missing",
        "run kmctl init",
    ),
}


@pytest.mark.parametrize("case", BREAKS)
def test_broken_piece_fails_naming_it_and_its_fix(complete: Setup, case: str) -> None:
    breaks, cid, piece, fix = BREAKS[case]
    breaks(complete.repo)

    result = _kmctl("doctor")

    assert result.exit_code == 1, result.output
    line = _fail_line(result.stdout, cid)
    assert piece in line, line
    assert line.endswith(f"; {fix}"), line


@pytest.mark.parametrize("path", ["packages/kmctl/apm", "apm"])
def test_broken_lock_and_hook_still_name_the_harness(
    complete: Setup, path: str
) -> None:
    """apm.yml's targets keep the harness found when the lock and the hook are both gone, under either package path."""
    manifest = yaml.safe_load((complete.repo / "apm.yml").read_text())
    manifest["dependencies"]["apm"] = [{"git": KMCTL_GIT, "path": path, "ref": REF}]
    (complete.repo / "apm.yml").write_text(yaml.safe_dump(manifest))
    (complete.repo / "apm.lock.yaml").unlink()
    (complete.repo / ".claude" / "settings.json").write_text("{}")

    result = _kmctl("doctor")

    assert result.exit_code == 1
    _fail_line(result.stdout, "claude.lock")
    _fail_line(result.stdout, "claude.hook")
    assert "fail kmctl.harness" not in result.stdout


@pytest.mark.parametrize("path", ["packages/kmctl/apm", "apm"])
def test_lock_under_either_package_path_is_kmctls(complete: Setup, path: str) -> None:
    """A lock that records kmctl's package and sub-packages under either path passes every check."""
    harnesses = ("claude", "antigravity")
    (complete.repo / "apm.lock.yaml").write_text(_lock(harnesses, REF, path))

    result = _kmctl("doctor")

    assert result.exit_code == 0, result.output
    assert [
        line for line in result.stdout.splitlines() if not line.startswith("ok ")
    ] == []


def test_old_release_entry_gets_the_whole_new_entry(
    complete: Setup, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A project pinned to {path: apm, ref: v0.12.2} is told to move to packages/kmctl/apm at this CLI's ref.

    The CLI is a release after the cutoff, v0.13.0, as the first one to ship
    the moved package is.
    """
    monkeypatch.setattr(plugin, "cli_version", lambda: "0.13.0")
    manifest = yaml.safe_load((complete.repo / "apm.yml").read_text())
    manifest["dependencies"]["apm"] = [
        {"git": KMCTL_GIT, "path": "apm", "ref": ROOT_RELEASE}
    ]
    (complete.repo / "apm.yml").write_text(yaml.safe_dump(manifest))
    lock = _lock(("claude", "antigravity"), ROOT_RELEASE)
    assert "virtual_path: apm\n" in lock
    (complete.repo / "apm.lock.yaml").write_text(lock)

    result = _kmctl("doctor")

    assert result.exit_code == 1, result.output
    for harness in ("claude", "antigravity"):
        line = _fail_line(result.stdout, f"{harness}.lock")
        assert f"kmctl's package at {ROOT_RELEASE}" in line, line
        new = {"git": KMCTL_GIT, "path": "packages/kmctl/apm", "ref": "v0.13.0"}
        assert line.endswith(f"; {_update_fix(harness, new)}"), line
    assert "fail claude.files" not in result.stdout
    assert "fail antigravity.files" not in result.stdout


def test_broken_each_problem_is_listed_once_capped(complete: Setup) -> None:
    files, _ = _package(("claude",))
    gone = [complete.repo / rel for rel in files]
    for path in gone:
        path.unlink()

    line = _fail_line(_kmctl("doctor").stdout, "claude.files")

    assert len(gone) > doctor.SHOWN_PROBLEMS
    assert line.count(" is missing") == doctor.SHOWN_PROBLEMS
    assert f"and {len(gone) - doctor.SHOWN_PROBLEMS} more" in line


def test_broken_settings_json_is_named(complete: Setup) -> None:
    (complete.repo / ".claude" / "settings.json").write_text("not json")

    line = _fail_line(_kmctl("doctor").stdout, "claude.hook")

    assert ".claude/settings.json is not a JSON object" in line


# r3: dependencies ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("tool", "cid", "hint"),
    [
        ("uv", "dep.uv", "install uv"),
        ("git", "dep.git", "install git"),
    ],
)
def test_dependency_missing_fails_with_install_hint(
    complete: Setup, tool: str, cid: str, hint: str
) -> None:
    complete.remove(tool)

    result = _kmctl("doctor")

    assert result.exit_code == 1
    line = _fail_line(result.stdout, cid)
    assert f"{tool} is not on PATH; {hint}" in line


def test_dependency_missing_uv_fails_apm_too(complete: Setup) -> None:
    complete.remove("uv")

    line = _fail_line(_kmctl("doctor").stdout, "dep.apm")

    assert line.endswith("; install uv (https://docs.astral.sh/uv/)")


def test_dependency_apm_not_in_uv_cache_names_the_fetch(complete: Setup) -> None:
    complete.fakes.on("uv", "apm --version", exit=2, stderr="offline\n")

    line = _fail_line(_kmctl("doctor").stdout, "dep.apm")

    assert "APM 0.39.3 is not in uv's cache" in line
    assert line.endswith(
        "; run uvx --from apm-cli==0.39.3 apm --version, which downloads it once"
    )


def test_dependency_apm_reports_its_version(complete: Setup) -> None:
    complete.fakes.on("uv", "apm --version", stdout="Agent Package Manager 0.33.0\n")

    _, data = _doctor()

    assert _by_id(data)["dep.apm"]["detail"].endswith("Agent Package Manager 0.33.0")


def test_dependency_of_a_harness_not_installed_is_not_checked(setup: Setup) -> None:
    _complete(setup, ("claude",))
    setup.remove("agy")

    result = _kmctl("doctor")

    assert result.exit_code == 0, result.output
    assert "dep.agy" not in result.stdout and "antigravity" not in result.stdout


def test_dependency_claude_not_checked_for_antigravity_alone(setup: Setup) -> None:
    _complete(setup, ("antigravity",))
    setup.remove("claude")

    result = _kmctl("doctor")

    assert result.exit_code == 0, result.output
    assert "dep.claude" not in result.stdout and "claude." not in result.stdout


def test_dependency_no_harness_fails_once_with_install(setup: Setup) -> None:
    assert _kmctl("init").exit_code == 0

    result = _kmctl("doctor")

    assert result.exit_code == 1
    fails = [line for line in result.stdout.splitlines() if line.startswith("fail")]
    assert fails == [
        ("fail kmctl.harness: no kmctl harness in this repository; " + CLAUDE_FIX)
    ]


# r3b: user scope -------------------------------------------------------------------


def _user_install(s: Setup) -> None:
    """Install claude at user scope; the fake claude cannot add the MCP server, so write it."""
    _install(s, ("claude",), "--scope", "user")
    plugin.user_mcp_file().write_text(
        json.dumps(
            {
                "mcpServers": {
                    plugin.MCP_NAME: plugin.okf_mcp_server(),
                    plugin.KMCTL_MCP_NAME: plugin.kmctl_mcp_server(),
                }
            }
        )
    )


def test_user_scope_install_passes(setup: Setup) -> None:
    _user_install(setup)

    result = _kmctl("doctor", "--scope", "user")

    assert result.exit_code == 0, result.output
    assert "init." not in result.stdout
    assert "ok   kmctl.harness: installed for claude at user scope" in result.stdout


@pytest.mark.parametrize(
    ("breaks", "cid"),
    [
        (lambda h: (h / ".claude" / "settings.json").write_text("{}"), "claude.hook"),
        (
            lambda h: shutil.rmtree(h / ".claude" / "skills" / SKILL_NAMES[0]),
            "claude.files",
        ),
        (lambda h: _edit(h / ".apm" / "apm.lock.yaml", REF, "v0.0.1"), "claude.lock"),
        (lambda h: plugin.user_mcp_file().write_text("{}"), "claude.okf-mcp"),
    ],
    ids=["hook", "skill", "ref", "mcp"],
)
def test_user_scope_broken_fails_with_scope_fix(
    setup: Setup, breaks: Callable[[Path], object], cid: str
) -> None:
    _user_install(setup)
    breaks(setup.home)

    result = _kmctl("doctor", "--scope", "user")

    assert result.exit_code == 1
    line = _fail_line(result.stdout, cid)
    assert "apm install -g --target claude" in line, line
    assert "kmctl update" not in line, line


def test_user_scope_seen_from_a_project_is_ok(setup: Setup) -> None:
    _user_install(setup)
    assert _kmctl("init").exit_code == 0

    result = _kmctl("doctor")

    assert result.exit_code == 0, result.output
    assert (
        "ok   claude.scope: installed at user scope; run kmctl doctor --scope user"
        in result.stdout
    )
    assert "plugin install" not in result.stdout


def test_user_scope_none_fails_with_user_install(setup: Setup) -> None:
    result = _kmctl("doctor", "--scope", "user")

    assert result.exit_code == 1
    assert _fail_line(result.stdout, "kmctl.harness").endswith(
        "; run apm install -g --target claude (kmctl's package must be in apm.yml)"
    )


# r4: --json ------------------------------------------------------------------------


def test_json_shape_and_ids(complete: Setup) -> None:
    result, data = _doctor()

    assert result.exit_code == 0
    assert set(data) == {"ok", "checks"} and data["ok"] is True
    assert [c["id"] for c in data["checks"]] == ALL_IDS
    for check in data["checks"]:
        assert set(check) == {"id", "harness", "status", "ok", "detail", "fix"}
        assert check["fix"] is None and check["detail"]
    harness = {c["id"]: c["harness"] for c in data["checks"]}
    assert harness["dep.uv"] is None and harness["dep.claude"] == "claude"
    assert harness["dep.agy"] == "antigravity"
    assert harness["claude.hook"] == "claude"
    assert harness["antigravity.hook"] == "antigravity"


def test_json_exit_code_and_fix_match_the_text(complete: Setup) -> None:
    (complete.repo / ".claude" / "settings.json").write_text("{}")

    result, data = _doctor()
    text = _kmctl("doctor")

    assert result.exit_code == text.exit_code == 1
    assert data["ok"] is False
    hook = _by_id(data)["claude.hook"]
    assert hook["ok"] is False and hook["fix"] == CLAUDE_FIX
    assert f"fail claude.hook: {hook['detail']}; {hook['fix']}" in text.stdout


def test_json_ids_are_the_documented_ones(complete: Setup) -> None:
    """Every id doctor can print is in the help and in the commands reference."""
    help_text = " ".join(plain(_kmctl("doctor", "--help").stdout).split())
    reference = COMMANDS.read_text()

    for cid in ALL_IDS + OTHER_IDS:
        short = (
            cid.split(".", 1)[1] if cid.startswith(("claude.", "antigravity.")) else cid
        )
        assert short in help_text, cid
        assert f"`{cid}`" in reference, cid


# r5: read only and offline -----------------------------------------------------------


def _snapshot(*roots: Path) -> dict[str, tuple[bytes | None, int]]:
    """Every file's bytes and every path's mtime under ``roots``."""
    found: dict[str, tuple[bytes | None, int]] = {}
    for root in roots:
        for path in [root, *root.rglob("*")]:
            stat = path.lstat()
            data = (
                path.read_bytes() if path.is_file() and not path.is_symlink() else None
            )
            found[str(path)] = (data, stat.st_mtime_ns)
    return found


def test_readonly_writes_nothing_connects_nowhere_runs_one_command(
    complete: Setup, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = _snapshot(complete.repo, complete.home)
    calls_before = len(complete.fakes.calls())
    connects: list[object] = []

    def refuse(self: socket.socket, address: object) -> None:
        connects.append(address)
        raise OSError("doctor must not connect")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "connect_ex", refuse)

    result = _kmctl("doctor")

    assert result.exit_code == 0, result.output
    assert _snapshot(complete.repo, complete.home) == before
    assert connects == []
    runs = complete.fakes.calls()[calls_before:]
    assert [(c.tool, c.args) for c in runs] == [("uv", list(doctor.APM_VERSION_ARGS))]
    assert doctor.APM_VERSION_ARGS == (
        "tool",
        "run",
        "--offline",
        "--from",
        "apm-cli==0.39.3",
        "apm",
        "--version",
    )


def test_readonly_broken_install_writes_nothing(complete: Setup) -> None:
    (complete.repo / ".agents" / "hooks.json").write_text("{}\n")
    (complete.repo / "apm.lock.yaml").unlink()
    before = _snapshot(complete.repo, complete.home)

    assert _kmctl("doctor").exit_code == 1

    assert _snapshot(complete.repo, complete.home) == before


@respx.mock
def test_readonly_online_alone_fetches_the_mcp_script(complete: Setup) -> None:
    route = respx.head(plugin.okf_mcp_url()).mock(return_value=httpx.Response(200))

    _, data = _doctor()
    assert route.call_count == 0
    assert "antigravity.okf-mcp-url" not in _by_id(data)

    online, data = _doctor("--online")

    assert online.exit_code == 0, online.output
    assert route.call_count == 1
    assert _by_id(data)["antigravity.okf-mcp-url"]["ok"] is True


@respx.mock
def test_readonly_online_fetch_failure_fails(complete: Setup) -> None:
    respx.head(plugin.okf_mcp_url()).mock(return_value=httpx.Response(404))

    result = _kmctl("doctor", "--online")

    assert result.exit_code == 1
    assert "HTTP 404" in _fail_line(result.stdout, "antigravity.okf-mcp-url")


def test_readonly_doctor_module_prints_and_exits_nothing() -> None:
    """doctor.py neither prints, exits nor calls a writer; the CLI renders its results."""
    tree = ast.parse(Path(doctor.__file__).read_text())
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    imported = {
        a.name.split(".")[0]
        for n in ast.walk(tree)
        if isinstance(n, ast.Import)
        for a in n.names
    } | {
        (n.module or "").split(".")[0]
        for n in ast.walk(tree)
        if isinstance(n, ast.ImportFrom)
    }

    assert not names & {"print", "exit", "quit", "SystemExit", "open"}
    assert not attrs & {
        "exit",
        "echo",
        "write",
        "write_text",
        "write_bytes",
        "mkdir",
        "unlink",
        "rmtree",
        "touch",
    }
    assert not imported & {"typer", "sys", "click", "os"}


# r6: help, docs, and plugin status folded into doctor ---------------------------------


def test_doctor_help_names_checks_exit_codes_and_flags() -> None:
    result = _kmctl("doctor", "--help")
    text = " ".join(plain(result.stdout).split())

    assert result.exit_code == 0
    for words in (
        "--json",
        "--online",
        "--scope",
        "--path",
        (
            "Exit 0 when no check fails (a warning fails nothing), 1 when any "
            "fails, 2 for a usage error"
        ),
        "writes nothing and uses no network unless --online",
        "uv tool run --offline --from apm-cli==0.39.3 apm --version",
        "docs/how-to/upgrade-from-v0-18-to-v1-0.md",
        "okf-agents",
        "antigravity.okf-stop",
    ):
        assert words in text, words


def test_doctor_replaces_plugin_status() -> None:
    result = _kmctl("plugin", "status")

    assert result.exit_code == 2
    assert "No such command" in plain(result.output)
    assert "plugin" not in get_command(app).commands


def test_docs_name_doctor_and_not_plugin_status() -> None:
    pages = [ROOT / "packages" / "kmctl" / "README.md", *(ROOT / "docs").rglob("*.md")]

    for page in pages:
        assert "plugin status" not in page.read_text(), page
    reference = " ".join(COMMANDS.read_text().split())
    assert "### `kmctl doctor`" in COMMANDS.read_text()
    for words in ("--online", "--json", "--scope", "Exit code: 0", "1 when"):
        assert words in reference, words


def test_docs_install_how_to_ends_with_doctor() -> None:
    text = INSTALL_HOW_TO.read_text()

    assert "kmctl doctor" in text
    assert "kmctl update" not in text and "plugin patch" not in text


# r6b: Antigravity trust -------------------------------------------------------------


@pytest.mark.parametrize(
    "trusted", [None, "other"], ids=["no-settings", "other-folder"]
)
def test_trust_missing_warns_with_trust_fix(
    complete: Setup, trusted: str | None, tmp_path: Path
) -> None:
    settings = complete.home / ".gemini" / "antigravity-cli" / "settings.json"
    if trusted is None:
        settings.unlink()
    else:
        _trust(complete, tmp_path / trusted)

    result = _kmctl("doctor")

    assert result.exit_code == 0, result.output
    line = _warn_line(result.stdout, "antigravity.trust")
    assert "trustedWorkspaces" in line
    assert line.endswith(
        '; run agy in this folder and choose "Yes, I trust this folder"'
    )


def test_trust_not_checked_without_agy(complete: Setup) -> None:
    complete.remove("agy")
    (complete.home / ".gemini" / "antigravity-cli" / "settings.json").unlink()

    result = _kmctl("doctor")

    assert "antigravity.trust" not in result.stdout
    _warn_line(result.stdout, "dep.agy")


# r7: a real install --------------------------------------------------------------------


@pytest.mark.integration
def test_doctor_after_a_real_install_exits_zero(
    consumer: Path, served: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The real APM 0.39.3 installs both harnesses; doctor then passes, offline.

    claude and agy are fakes on PATH: doctor only looks them up, and the
    install's claude plugin list must not reach the real claude.
    """
    fakes = FakeTools(tmp_path / "fakes", tools=("claude", "agy"))
    monkeypatch.setenv("PATH", f"{fakes.bin}:{os.environ['PATH']}")
    home = Path(os.environ["HOME"])
    trust = home / ".gemini" / "antigravity-cli" / "settings.json"
    trust.parent.mkdir(parents=True)
    trust.write_text(json.dumps({"trustedWorkspaces": [str(consumer.resolve())]}))

    apm_install(consumer, served, "claude,antigravity")
    init = _kmctl("init")
    result = _kmctl("doctor")

    assert init.exit_code == 0, init.output
    assert result.exit_code == 0, result.output
    assert re.findall(r"^\S+\s+([\w.-]+):", result.stdout, re.MULTILINE) == ALL_IDS
    assert [c.tool for c in fakes.calls()] == []
    assert not (consumer / ".agents" / "plugins" / "kmctl").exists()
    assert not antigravity.apm_okf_stop_present(consumer)


@pytest.mark.integration
def test_hands_back_real_install_twice_then_uninstall(
    consumer: Path, served: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Installed twice, APM delivers one recorded hook and okf's MCP server; uninstall leaves no kmctl hook or server."""
    fakes = FakeTools(tmp_path / "fakes", tools=("claude",))
    monkeypatch.setenv("PATH", f"{fakes.bin}:{os.environ['PATH']}")
    settings = consumer / ".claude" / "settings.json"

    apm_install(consumer, served, "claude,antigravity")
    apm_install(consumer, served, "claude,antigravity")

    assert len(plugin.kmctl_hooks(settings)) == 1
    recorded = json.loads((consumer / ".claude" / "apm-hooks.json").read_text())
    assert any(
        plugin.is_script_hook(h["command"])
        for g in recorded["SessionStart"]
        for h in g["hooks"]
    )
    lock = yaml.safe_load((consumer / "apm.lock.yaml").read_text())
    assert plugin.MCP_NAME in lock["mcp_servers"]
    assert plugin.okf_server_current(
        json.loads((consumer / ".mcp.json").read_text())["mcpServers"][plugin.MCP_NAME]
    )
    assert antigravity.hook_present(consumer)
    assert antigravity.mcp_present(consumer)

    url = urlsplit(served)
    entry = f"{url.hostname}:{url.port}{url.path.removesuffix('.git')}/{plugin.PACKAGE_PATH}"
    proc = subprocess.run(
        ["uvx", "--from", plugin.APM_CLI, "apm", "uninstall", entry],
        cwd=consumer,
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 0, proc.stderr + proc.stdout
    left = sorted(
        p.relative_to(consumer).as_posix()
        for top in (".claude", ".agents")
        for p in (consumer / top).rglob("*")
        if p.is_file()
    )
    kept = left
    assert plugin.kmctl_hooks(settings) == []
    # APM 0.39.3 deletes .agents/hooks.json once nothing is left in it.
    ag_hooks = consumer / ".agents" / "hooks.json"
    hooks = ag_hooks.read_text() if ag_hooks.exists() else ""
    assert plugin.HOOK_SCRIPT not in hooks and "executionNum" not in hooks
    for mcp in (consumer / ".mcp.json", consumer / ".agents" / "mcp_config.json"):
        assert plugin.MCP_NAME not in (mcp.read_text() if mcp.exists() else ""), mcp
    assert all(
        p in (".claude/settings.json", ".agents/hooks.json", ".agents/mcp_config.json")
        for p in kept
    ), kept


# apm-hands-back r5: kmctl's rules are APM's again ---------------------------------


def test_antigravity_files_cover_kmctls_rules_again(complete: Setup) -> None:
    rule = complete.repo / ".agents" / "rules" / "okf-bundle.md"
    assert rule.is_file()
    rule.unlink()

    _, data = _doctor()

    check = _by_id(data)["antigravity.files"]
    assert not check["ok"]
    assert ".agents/rules/okf-bundle.md is missing" in check["detail"]


# antigravity-okf-stop-hook r3: APM's okf Stop handler and kmctl's hooks -----------


def test_not_switched_okf_stop_handler_from_apm_0_33_is_reported_with_the_switch(
    complete: Setup,
) -> None:
    """The okf Stop handler APM 0.33.0 wrote is reported with the one-time switch, which takes it out."""
    path = complete.repo / ".agents" / "hooks.json"
    data = json.loads(path.read_text())
    data["okf"] = {"Stop": [_handler(antigravity.APM_OKF_STOP)]}
    path.write_text(json.dumps(data))

    result, checks = _doctor()

    check = _by_id(checks)["antigravity.okf-stop"]
    assert not check["ok"]
    assert check["detail"] == (
        ".agents/hooks.json holds the okf Stop handler APM 0.33.0 wrote, which "
        "fails at the end of every turn in Antigravity"
    )
    assert check["fix"] == SWITCH_FIX
    assert "docs/how-to/upgrade-from-v0-18-to-v1-0.md" in check["fix"]
    assert result.exit_code == 1


def test_okf_stop_hooks_without_okf_pass(complete: Setup) -> None:
    path = complete.repo / ".agents" / "hooks.json"
    data = json.loads(path.read_text())
    data["theirs"] = {"Stop": [{"command": "echo hi"}]}
    data["note"] = "okf-stop-check.sh"
    path.write_text(json.dumps(data))

    _, checks = _doctor()

    assert _by_id(checks)["antigravity.okf-stop"]["ok"]
    assert _by_id(checks)["antigravity.hook"]["ok"]


def test_okf_stop_handler_gone_and_no_stop_hook_passes_antigravity_hook(
    complete: Setup,
) -> None:
    """kmctl's package ships no Stop hook for Antigravity, so the hook check needs SessionStart alone."""
    data = json.loads((complete.repo / ".agents" / "hooks.json").read_text())

    _, checks = _doctor()

    assert "Stop" not in json.dumps(data)
    assert _by_id(checks)["antigravity.hook"]["ok"]


@pytest.mark.parametrize(
    "content", [b"not json okf-stop-check.sh", b"[]", b"\xff\xfe okf-stop-check.sh"]
)
def test_okf_stop_unparsable_names_the_file_and_the_repair(
    complete: Setup, content: bytes
) -> None:
    (complete.repo / ".agents" / "hooks.json").write_bytes(content)

    result, data = _doctor()

    for cid in ("antigravity.okf-stop", "antigravity.hook"):
        check = _by_id(data)[cid]
        assert not check["ok"], cid
        assert ".agents/hooks.json is not a JSON object" in check["detail"]
        assert check["fix"] == "repair .agents/hooks.json by hand"
    assert result.exit_code == 1


def test_okf_stop_docs_show_the_check() -> None:
    how_to = INSTALL_HOW_TO.read_text()
    assert (
        "ok   antigravity.okf-stop: .agents/hooks.json runs no okf Stop check" in how_to
    )
    assert "not a JSON object" in COMMANDS.read_text()


# plugin-patch r4: every fix names apm install, the apm.yml ref, kmctl init or the switch


def test_fix_names_no_old_verb(setup: Setup) -> None:
    for name, (breaks, _cid, _said, _fix) in BREAKS.items():
        _complete(setup)
        breaks(setup.repo)
        _, data = _doctor()
        for check in data["checks"]:
            fix = check.get("fix") or ""
            assert not re.search(
                r"plugin (install|update|remove|patch)|kmctl update", fix
            ), (name, fix)


# drop-summary-nudge r2: no check for a PostToolUse hook --------------------------


def test_doctor_has_no_nudge_check(complete: Setup) -> None:
    ids = _by_id(_doctor()[1])
    assert "claude.hook" in ids
    assert not [cid for cid in ids if cid.endswith("nudge-hook")]
    help_text = _kmctl("doctor", "--help").stdout
    assert "nudge" not in help_text


# doctor-correct-setups: warn for what doctor cannot judge, the old plugin at user scope


def test_missing_harness_cli_warns(complete: Setup) -> None:
    """A harness CLI this person may not use warns; the run still exits 0."""
    complete.remove("claude")
    complete.remove("agy")

    result = _kmctl("doctor")

    assert result.exit_code == 0, result.output
    claude = _warn_line(result.stdout, "dep.claude")
    agy = _warn_line(result.stdout, "dep.agy")
    assert claude.startswith("warn dep.claude: claude is not on PATH (needed only")
    assert claude.endswith(
        "; install Claude Code (https://code.claude.com/docs/en/setup)"
    )
    assert agy.endswith("; install the Antigravity CLI so agy is on PATH")
    assert "fail " not in result.stdout


def test_antigravity_trust_warns_and_names_the_ide(
    complete: Setup, tmp_path: Path
) -> None:
    _trust(complete, tmp_path / "other")

    result = _kmctl("doctor")

    assert result.exit_code == 0, result.output
    line = _warn_line(result.stdout, "antigravity.trust")
    assert "trustedWorkspaces" in line
    assert "Antigravity IDE" in line
    assert line.endswith(
        '; run agy in this folder and choose "Yes, I trust this folder"'
    )


def test_json_status_field(complete: Setup) -> None:
    complete.remove("claude")

    result, data = _doctor()

    assert result.exit_code == 0, result.output
    assert data["ok"] is True
    checks = _by_id(data)
    assert all(c["status"] in ("ok", "warn", "fail") for c in data["checks"])
    assert checks["dep.claude"]["status"] == "warn"
    assert checks["dep.claude"]["ok"] is True
    assert checks["dep.claude"]["fix"].startswith("install Claude Code")
    assert checks["dep.uv"]["status"] == "ok" and checks["dep.uv"]["fix"] is None

    (complete.repo / ".claude" / "settings.json").write_text("{}")
    result, data = _doctor()

    assert result.exit_code == 1
    hook = _by_id(data)["claude.hook"]
    assert hook["status"] == "fail" and hook["ok"] is False


def test_status_is_on_the_check_for_calling_code(complete: Setup) -> None:
    complete.remove("agy")

    result = doctor.run_doctor(complete.repo)

    checks = {c.id: c for c in result.checks}
    assert result.ok
    assert checks["dep.agy"].status == "warn" and checks["dep.agy"].ok
    assert checks["dep.uv"].status == "ok"


# r13: the opencode install ----------------------------------------------------------------


def _opencode_install(
    s: Setup,
    monkeypatch: pytest.MonkeyPatch,
    *,
    commit: str | None = None,
    staged_by: str | None = None,
    links: int = 1,
    version: str | None = "2.7.0",
    dest: Path | None = None,
) -> Path:
    """Stage the payload ``scripts/install_opencode.py`` writes, link it, and fake the CLI.

    ``links`` is how many plugin links exist (1 is the user folder, 2 adds the
    project folder, which loads the plugin twice); ``version`` is what
    ``opencode --version`` prints, or None when the CLI is missing. ``dest``
    is the ``--dest`` folder, which holds the payload and the one link.
    KMCTL_PINNED is unset, so doctor runs as the kmctl on PATH.
    """
    monkeypatch.delenv("KMCTL_PINNED")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(s.home / ".config"))
    payload = s.home / ".local" / "share" / "kmctl" / "opencode"
    if dest is not None:
        payload = dest / "payload"
    payload.mkdir(parents=True)
    (payload / "kmctl.js").write_text("// the shim, as install copies it\n")
    wiring = {
        "kmctl_version": staged_by or plugin.cli_version(),
        "okf_commit": commit if commit is not None else plugin.OKF_COMMIT,
        "skills": [],
        "agents": [],
    }
    (payload / "wiring.json").write_text(json.dumps(wiring))
    folders = [
        s.home / ".config" / "opencode" / "plugins",
        s.repo / ".opencode" / "plugins",
    ]
    if dest is not None:
        folders = [dest / "plugins"]
    for folder in folders[:links]:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "kmctl.js").symlink_to(payload / "kmctl.js")
    if version is not None:
        s.fakes.add("opencode")
        s.fakes.on("opencode", "--version", stdout=f"{version}\n")
    return payload


def test_opencode_absent_is_a_pass(complete: Setup) -> None:
    """No payload and no link: opencode is not installed, and that passes (it is not an APM target)."""
    _, data = _doctor()

    check = _by_id(data)["opencode.install"]
    assert check["status"] == "ok"
    assert "not installed" in check["detail"]


def test_opencode_fresh_install_passes(
    setup: Setup, monkeypatch: pytest.MonkeyPatch
) -> None:
    _opencode_install(setup, monkeypatch)

    _, data = _doctor()

    check = _by_id(data)["opencode.install"]
    assert check["status"] == "ok" and check["fix"] is None
    assert "2.7.0" in check["detail"]


def test_opencode_stale_payload_fails(
    setup: Setup, monkeypatch: pytest.MonkeyPatch
) -> None:
    _opencode_install(setup, monkeypatch, commit="0" * 40)

    _, data = _doctor()

    check = _by_id(data)["opencode.install"]
    assert check["status"] == "fail" and check["ok"] is False
    assert "stale" in check["detail"]
    assert check["fix"] == f"{doctor.OPENCODE_FIX} at tag {REF}"


def test_opencode_payload_from_another_release_fails(
    setup: Setup, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A payload an older kmctl staged is stale even when the okf pin did not move."""
    _opencode_install(setup, monkeypatch, staged_by="0.0.1")

    _, data = _doctor()

    check = _by_id(data)["opencode.install"]
    assert check["status"] == "fail"
    assert "stale" in check["detail"] and "0.0.1" in check["detail"]


def test_opencode_payload_from_another_release_warns_under_a_pinned_kmctl(
    setup: Setup, monkeypatch: pytest.MonkeyPatch
) -> None:
    """One payload serves every project, so a project's pinned kmctl cannot call it stale."""
    _opencode_install(setup, monkeypatch, commit="0" * 40, staged_by="0.0.1")
    monkeypatch.setenv("KMCTL_PINNED", "1")

    _, data = _doctor()

    check = _by_id(data)["opencode.install"]
    assert check["status"] == "warn" and check["ok"] is True
    assert "0.0.1" in check["detail"] and check["fix"]


def test_opencode_too_old_fails_under_a_pinned_kmctl(
    setup: Setup, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The release warning a pinned kmctl gives does not hide a failure."""
    _opencode_install(setup, monkeypatch, staged_by="0.0.1", version="1.1.25")
    monkeypatch.setenv("KMCTL_PINNED", "1")

    _, data = _doctor()

    check = _by_id(data)["opencode.install"]
    assert check["status"] == "fail" and "1.1.25" in check["detail"]


def test_opencode_only_setup_passes(
    setup: Setup, monkeypatch: pytest.MonkeyPatch
) -> None:
    """opencode counts as a harness, so doctor passes with no APM install at all."""
    assert _kmctl("init").exit_code == 0
    _opencode_install(setup, monkeypatch)

    result = _kmctl("doctor")

    assert result.exit_code == 0, result.output
    assert "ok   kmctl.harness: installed for opencode" in result.stdout


@pytest.mark.parametrize("pinned", [False, True])
def test_opencode_dest_install_is_checked(
    setup: Setup, monkeypatch: pytest.MonkeyPatch, pinned: bool
) -> None:
    """A stale --dest install in the project's .opencode folder fails, pinned or not, and its fix names --dest."""
    dest = setup.repo / ".opencode"
    _opencode_install(setup, monkeypatch, dest=dest, staged_by="0.0.1")
    if pinned:
        monkeypatch.setenv("KMCTL_PINNED", "1")

    _, data = _doctor()

    check = _by_id(data)["opencode.install"]
    assert check["status"] == "fail" and "stale" in check["detail"]
    assert f"--dest {dest.resolve()}" in check["fix"]


def test_opencode_user_and_dest_installs_together_fail(
    setup: Setup, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A user install and a --dest install in the project load the plugin twice."""
    _opencode_install(setup, monkeypatch)
    monkeypatch.setenv("KMCTL_PINNED", "1")
    _opencode_install(setup, monkeypatch, dest=setup.repo / ".opencode", version=None)

    _, data = _doctor()

    check = _by_id(data)["opencode.install"]
    assert check["status"] == "fail" and "twice" in check["detail"]


def test_opencode_double_link_fails(
    setup: Setup, monkeypatch: pytest.MonkeyPatch
) -> None:
    _opencode_install(setup, monkeypatch, links=2)

    _, data = _doctor()

    check = _by_id(data)["opencode.install"]
    assert check["status"] == "fail" and check["ok"] is False
    assert "twice" in check["detail"]


@pytest.mark.parametrize("version", ["2.0.23", "v2.0.23", "opencode v2.0.23"])
def test_opencode_below_minimum_fails(
    setup: Setup, monkeypatch: pytest.MonkeyPatch, version: str
) -> None:
    """opencode prints a bare version; a leading v or name reads the same."""
    _opencode_install(setup, monkeypatch, version=version)

    _, data = _doctor()

    check = _by_id(data)["opencode.install"]
    assert check["status"] == "fail" and check["ok"] is False
    assert "2.0.24" in check["detail"]


def test_opencode_missing_cli_warns(
    setup: Setup, monkeypatch: pytest.MonkeyPatch
) -> None:
    _opencode_install(setup, monkeypatch, version=None)

    _, data = _doctor()

    check = _by_id(data)["opencode.install"]
    assert check["status"] == "warn" and check["ok"] is True
    assert check["fix"]


def test_opencode_dangling_link_fails(
    setup: Setup, monkeypatch: pytest.MonkeyPatch
) -> None:
    """f3: a link left over by a removed payload fails, not passes as absent."""
    payload = _opencode_install(setup, monkeypatch)
    shutil.rmtree(payload)

    _, data = _doctor()

    check = _by_id(data)["opencode.install"]
    assert check["status"] == "fail" and check["ok"] is False
    assert "missing payload" in check["detail"]
    assert check["fix"] == doctor.OPENCODE_FIX
