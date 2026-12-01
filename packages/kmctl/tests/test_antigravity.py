"""kmctl's Antigravity pieces and kmctl briefing --format antigravity (ADR 0015, ADR 0020).

APM installs kmctl's and okf's skills, the rules, the SessionStart hook and
both MCP servers into .agents/; kmctl writes no agents there and ships no
Stop hook. kmctl update, run after apm install, takes APM's broken okf Stop
handler out of .agents/hooks.json (ADR 0075). No test here without a marker
runs the real APM. HOME, CLAUDE_CONFIG_DIR and XDG_DATA_HOME point at
scratch folders. The ``integration`` test runs the real APM 0.33.0 against
this tree served from a local git server.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
from conftest import apm_install, plain
from fixtures.fake_tools import FakeTools
from jsonschema import Draft202012Validator
from typer.testing import CliRunner, Result

from kmctl import antigravity, app
from kmctl.briefing import hook_workspace
from kmctl.kinds import schema, skeleton
from kmctl.okf import front_matter

ROOT = Path(__file__).resolve().parents[3]
DOT_APM = ROOT / "packages" / "kmctl" / "apm" / ".apm"
SKILLS = DOT_APM / "skills"
INSTRUCTIONS = ROOT / "packages" / "kmctl" / "apm" / "claude" / ".apm" / "instructions"
DECISIONS = ROOT / ".okf" / "decisions"
MANIFESTO = ROOT / ".okf" / "manifesto.md"
ADR_0003 = DECISIONS / "0003-claude-code-plugin-first-depends-on-okf.md"
COMMANDS = ROOT / "docs" / "reference" / "commands.md"
INSTALL_HOW_TO = ROOT / "docs" / "how-to" / "install-the-plugin-and-the-ci-action.md"
RULE_NAMES = sorted(
    p.name.removesuffix(".instructions.md")
    for p in INSTRUCTIONS.glob("*.instructions.md")
)


def _split(text: str) -> tuple[dict, str]:
    """The front matter and the body of a markdown file."""
    assert text.startswith("---\n"), text[:40]
    end = text.index("\n---\n", 4)
    return yaml.safe_load(text[4:end]), text[end + 5 :]


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A scratch HOME, with CLAUDE_CONFIG_DIR and XDG_DATA_HOME under it."""
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home / ".claude"))
    monkeypatch.setenv("XDG_DATA_HOME", str(home / ".local" / "share"))
    return home


@pytest.fixture
def repo(tmp_path: Path, home: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A scratch repository with a .okf/ folder, as the working folder."""
    repo = tmp_path / "repo"
    (repo / ".okf").mkdir(parents=True)
    monkeypatch.chdir(repo)
    return repo


@pytest.fixture
def fakes(tmp_path: Path, home: Path, monkeypatch: pytest.MonkeyPatch) -> FakeTools:
    """Fake uvx and claude alone on PATH; kmctl update runs neither APM nor uvx."""
    tools = FakeTools(tmp_path, tools=("uvx", "claude"))
    monkeypatch.setenv("PATH", tools.path)
    return tools


def _kmctl(*args: str, stdin: str | None = None) -> Result:
    """Run kmctl in-process with ``args``."""
    return CliRunner().invoke(app, list(args), input=stdin)


def _update() -> Result:
    """Run ``kmctl update`` in the working folder; fail unless it exits 0."""
    result = _kmctl("update")
    assert result.exit_code == 0, result.output
    return result


# r3: kmctl briefing --format antigravity --------------------------------------


def _text_briefing(root: Path) -> str:
    result = _kmctl("briefing", "--path", str(root))
    assert result.exit_code == 0, result.output
    return result.stdout.rstrip("\n")


def _steps(result: Result) -> str:
    """The systemMessage of a ``--format antigravity`` briefing; fail unless it has that shape."""
    assert result.exit_code == 0, result.output
    data = json.loads(result.stdout)
    assert list(data) == ["injectSteps"]
    [step] = data["injectSteps"]
    assert list(step) == ["systemMessage"] and list(step["systemMessage"]) == [
        "systemMessage"
    ]
    return step["systemMessage"]["systemMessage"]


def test_briefing_format_antigravity_wraps_the_text_briefing(repo: Path) -> None:
    result = _kmctl("briefing", "--format", "antigravity", "--path", str(repo))

    assert _steps(result) == _text_briefing(repo)


def test_briefing_format_antigravity_reads_workspace_from_stdin(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    hook_input = json.dumps({"workspacePaths": [str(repo)], "hookEventName": "x"})

    result = _kmctl("briefing", "--format", "antigravity", stdin=hook_input)

    assert _steps(result) == _text_briefing(repo)
    assert _steps(result) != _text_briefing(elsewhere)


def test_briefing_format_antigravity_reads_a_file_uri(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    hook_input = json.dumps({"workspacePaths": [repo.resolve().as_uri()]})

    result = _kmctl("briefing", "--format", "antigravity", stdin=hook_input)

    assert _steps(result) == _text_briefing(repo)


@pytest.mark.parametrize(
    "stdin",
    [
        "",
        "not json",
        "[]",
        '{"workspacePaths": []}',
        '{"workspacePaths": ["/no/such"]}',
    ],
)
def test_briefing_format_antigravity_falls_back_to_path(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stdin: str
) -> None:
    monkeypatch.chdir(tmp_path)

    result = _kmctl(
        "briefing", "--format", "antigravity", "--path", str(repo), stdin=stdin
    )

    assert _steps(result) == _text_briefing(repo)


def test_briefing_format_antigravity_from_a_terminal_uses_path(repo: Path) -> None:
    """A terminal on stdin is never read, so the command does not wait for input."""

    class Terminal:
        def isatty(self) -> bool:
            return True

        def read(self) -> str:
            raise AssertionError("read a terminal")

    assert hook_workspace(Terminal()) is None


def test_briefing_format_antigravity_stdin_path_runs_from_any_folder(
    repo: Path, tmp_path: Path
) -> None:
    """The real CLI, run from another folder with the hook's JSON piped in."""
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    kmctl = shutil.which("kmctl", path=os.environ.get("PATH", ""))
    assert kmctl, "kmctl must be on PATH (uv run)"

    proc = subprocess.run(
        [kmctl, "briefing", "--format", "antigravity"],
        input=json.dumps({"workspacePaths": [str(repo)]}),
        cwd=elsewhere,
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    assert data["injectSteps"][0]["systemMessage"]["systemMessage"] == (
        _text_briefing(repo)
    )


def test_briefing_format_text_is_the_default(repo: Path) -> None:
    default = _kmctl("briefing", "--path", str(repo))
    text = _kmctl("briefing", "--format", "text", "--path", str(repo))

    assert default.stdout == text.stdout
    assert not default.stdout.startswith("{")


def test_briefing_format_json_keeps_its_meaning(repo: Path) -> None:
    data = json.loads(_kmctl("briefing", "--path", str(repo), "--json").stdout)

    assert set(data) == {"routing", "setup", "state", "rules", "skills"}


def test_briefing_format_antigravity_with_json_is_refused(repo: Path) -> None:
    result = _kmctl(
        "briefing", "--format", "antigravity", "--json", "--path", str(repo)
    )

    assert result.exit_code == 2
    output = plain(result.output)
    assert "--json" in output and "--format" in output


# r4 and I1: the hook never blocks ---------------------------------------------


def _run_hook(cwd: Path, path: str) -> subprocess.CompletedProcess[str]:
    """Run the Antigravity hook command in ``cwd`` with only ``path`` on PATH."""
    return subprocess.run(
        ["/bin/sh", "-c", antigravity.HOOK_COMMAND],
        input=json.dumps({"workspacePaths": [str(cwd)]}),
        env={"PATH": path, "HOME": str(cwd)},
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def _fake_kmctl(tmp_path: Path, script: str) -> str:
    """A bin folder holding a fake kmctl running ``script``; returns a PATH with it."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "kmctl"
    fake.write_text(f"#!/bin/sh\n{script}\n")
    fake.chmod(0o755)
    return f"{bin_dir}:/usr/bin:/bin"


def test_hook_never_blocks_without_kmctl(tmp_path: Path) -> None:
    result = _run_hook(tmp_path, "/usr/bin:/bin")

    assert result.returncode == 0
    assert json.loads(result.stdout) == {}


def test_hook_never_blocks_when_kmctl_fails(tmp_path: Path) -> None:
    path = _fake_kmctl(tmp_path, "echo 'half a briefing'; echo boom >&2; exit 3")

    result = _run_hook(tmp_path, path)

    assert result.returncode == 0
    assert json.loads(result.stdout) == {}


def test_hook_never_blocks_and_relays_the_briefing(tmp_path: Path) -> None:
    """When kmctl works, the hook passes its JSON and the hook's stdin through."""
    path = _fake_kmctl(
        tmp_path,
        'read -r line; printf \'{"injectSteps": [], "got": %s}\\n\' "$line"',
    )

    result = _run_hook(tmp_path, path)

    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert data["got"] == {"workspacePaths": [str(tmp_path)]}


# r7: a real install in a scratch consumer --------------------------------------


@pytest.mark.integration
def test_consumer_update_after_a_real_install_leaves_no_stop_handler_or_plugin_folder(
    consumer: Path, served: str
) -> None:
    apm_install(consumer, served, "antigravity")

    agents = consumer / ".agents"
    for skill in sorted(p.name for p in SKILLS.iterdir() if p.is_dir()):
        assert (agents / "skills" / skill / "SKILL.md").read_bytes() == (
            SKILLS / skill / "SKILL.md"
        ).read_bytes(), skill
    for skill in ("okf", "validate", "backfill", "visualize"):
        assert (agents / "skills" / skill / "SKILL.md").is_file(), skill
    assert len(RULE_NAMES) == 4
    for rule in RULE_NAMES:
        meta, _ = _split((agents / "rules" / f"{rule}.md").read_text())
        assert meta["trigger"] == "glob", rule
        assert isinstance(meta["globs"], str), rule
        assert all(g.startswith("**/") for g in meta["globs"].split(", ")), rule
    assert antigravity.mcp_present(consumer)
    assert not (agents / "plugins" / "kmctl").exists()
    assert antigravity.hook_present(consumer)
    (consumer / ".okf").mkdir(exist_ok=True)
    assert _kmctl("init").exit_code == 0
    doctor = _kmctl("doctor", "--json")
    checks = {c["id"]: c for c in json.loads(doctor.stdout)["checks"]}
    for cid in (
        "antigravity.files",
        "antigravity.okf-skills",
        "antigravity.hook",
        "antigravity.apm-hooks",
        "antigravity.okf-mcp",
    ):
        assert checks[cid]["ok"], checks[cid]
    assert not antigravity.apm_okf_stop_present(consumer)


# r8: the decision and the docs ------------------------------------------------


def _decision() -> Path:
    [path] = [p for p in DECISIONS.glob("0015-*.md")]
    return path


def _flat(text: str) -> str:
    return " ".join(text.split())


def _sections(text: str) -> list[str]:
    return [line[3:].strip() for line in text.splitlines() if line.startswith("## ")]


def test_docs_decision_matches_the_decision_schema() -> None:
    meta = json.loads(json.dumps(front_matter(_decision()), default=str))

    errors = [
        e.message for e in Draft202012Validator(schema("decision")).iter_errors(meta)
    ]

    assert errors == []
    # Later corrections are appended, never written into the skeleton's sections.
    sections = [
        s
        for s in _sections(_decision().read_text())
        if not s.startswith("Correction, ")
    ]
    assert sections == skeleton("decision")


def test_docs_decision_records_the_route() -> None:
    text = _flat(_decision().read_text())

    for words in (
        "kmctl plugin install --harness antigravity",
        "apm install",
        ".agents/plugins/kmctl/",
        "agy plugin install",
        "trust",
        "Read",
        "view_file",
        "grep_search",
        "find_by_name",
        "list_dir",
        "write_to_file",
        "replace_file_content",
        "run_command",
        "kmctl briefing --format antigravity",
        "mcp_config.json",
    ):
        assert words in text, words


def test_docs_manifesto_names_antigravity() -> None:
    text = MANIFESTO.read_text()
    parts = text.split("## Parts", 1)[1].split("\n## ", 1)[0]
    out_of_scope = text.split("## Out of scope for now", 1)[1]

    assert "Antigravity" in parts
    assert "--target antigravity" in _flat(parts)
    assert "Antigravity" not in out_of_scope


def test_docs_adr_0003_points_to_the_new_decision() -> None:
    assert _decision().name in ADR_0003.read_text()


def test_docs_commands_reference_documents_harness_and_format() -> None:
    text = _flat(COMMANDS.read_text())

    assert "kmctl update" in text and "plugin patch" not in text
    assert "--format" in text and "injectSteps" in text
    assert ".agents/hooks.json" in text


def test_docs_install_how_to_covers_antigravity() -> None:
    text = _flat(INSTALL_HOW_TO.read_text())

    assert "apm install --target antigravity" in text
    assert "kmctl update" in text and "plugin patch" not in text
    assert "trust" in text.lower()
    assert re.search(r"okf's MCP server[^.]*needs `?uv`?", text), (
        "uv for the MCP server"
    )


# kmctl update takes APM's okf Stop handler out ------------------------------------

APM_OKF_HANDLER = {
    "type": "command",
    "statusMessage": "Checking OKF bundle...",
    "command": 'bash ".agents/hooks/okf-skills/hooks/okf-stop-check.sh"',
    "timeout": 15,
}


def _apm_hooks(repo: Path) -> Path:
    return repo / antigravity.APM_HOOKS


def test_update_removes_the_okf_stop_handler_keeping_every_other_hook(
    repo: Path, fakes: FakeTools
) -> None:
    other = {"type": "command", "command": "echo other", "timeout": 5}
    grouped = {"matcher": "*", "hooks": [other]}
    path = _apm_hooks(repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "apm": {"Stop": [APM_OKF_HANDLER]},
                "mixed": {"Stop": [APM_OKF_HANDLER, other], "PreToolUse": [grouped]},
                "theirs": {"SessionStart": [other]},
                "empty": {},
            }
        )
    )

    _update()

    assert json.loads(path.read_text()) == {
        "mixed": {"Stop": [other], "PreToolUse": [grouped]},
        "theirs": {"SessionStart": [other]},
        "empty": {},
    }
    before = path.read_bytes()
    _update()
    assert path.read_bytes() == before


def test_update_stop_handler_missing_file_stays_missing(
    repo: Path, fakes: FakeTools
) -> None:
    _update()

    assert not _apm_hooks(repo).exists()


def test_update_stop_handler_unparsable_file_left_alone(
    repo: Path, fakes: FakeTools
) -> None:
    path = _apm_hooks(repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("not json okf-stop-check.sh")

    _update()

    assert path.read_text() == "not json okf-stop-check.sh"


def test_okf_stop_docs_name_the_hook_and_the_check() -> None:
    decision = DECISIONS / "0018-kmctl-runs-okf-s-stop-check-for-antigravity.md"
    text = _flat(decision.read_text())
    for term in ("executionNum", "continue", "block", "repository root", "hooks.json"):
        assert term in text, term
    assert "0018" in _decision().read_text()
    for path in (COMMANDS, INSTALL_HOW_TO):
        assert "Stop" in path.read_text(), path.name
    commands = COMMANDS.read_text()
    assert ".agents/hooks.json" in commands
    assert "antigravity.apm-hooks" in commands


# kmctl-thin-cli: no agents and no Stop hook of kmctl's own in Antigravity ----------


def test_update_writes_no_plugin_folder_and_the_package_ships_no_stop_handler(
    repo: Path, fakes: FakeTools
) -> None:
    """kmctl update writes nothing under .agents/, and the package's Antigravity hooks.json holds SessionStart alone."""
    start = {"type": "command", "command": antigravity.HOOK_COMMAND, "timeout": 10}
    path = _apm_hooks(repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {"kmctl": {"SessionStart": [start]}, "okf": {"Stop": [APM_OKF_HANDLER]}}
        )
    )

    _update()

    assert sorted(
        p.relative_to(repo / ".agents").as_posix()
        for p in (repo / ".agents").rglob("*")
        if p.is_file()
    ) == ["hooks.json"]
    assert json.loads(path.read_text()) == {"kmctl": {"SessionStart": [start]}}
    assert antigravity.hook_present(repo)
    shipped = json.loads(
        (ROOT / "packages/kmctl/apm/antigravity/.apm/hooks/hooks.json").read_text()
    )
    assert shipped == antigravity.package_hooks("antigravity")
    assert list(shipped["hooks"]) == ["SessionStart"]
    assert fakes.calls("uvx") == []
    for name in ("STOP_COMMAND", "write_plugin", "plugin_files", "translate_agent"):
        assert not hasattr(antigravity, name), name
