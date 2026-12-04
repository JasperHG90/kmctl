"""kmctl's Antigravity pieces and kmctl briefing --format antigravity (ADR 0015, ADR 0020).

APM installs kmctl's and okf's skills, the rules, the SessionStart hook and
both MCP servers into .agents/; kmctl writes no agents there and ships no
Stop hook. An install APM 0.33.0 made left okf's Stop handler in
.agents/hooks.json, which doctor reports with the one-time switch (ADR
0079). No test here without a marker runs the real APM. HOME,
CLAUDE_CONFIG_DIR and XDG_DATA_HOME point at scratch folders. The
``integration`` test runs the real APM 0.39.3 against this tree served from
a local git server.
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
from fixtures.fake_tools import FakeTools
from helpers import apm_install, plain
from jsonschema import Draft202012Validator
from typer.testing import CliRunner, Result

from kmctl import antigravity, app
from kmctl.briefing import hook_workspace
from kmctl.kinds import schema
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

    assert set(data) == {"routing", "setup", "rules", "skills", "okf_missing"}


def test_briefing_format_antigravity_with_json_is_refused(repo: Path) -> None:
    result = _kmctl(
        "briefing", "--format", "antigravity", "--json", "--path", str(repo)
    )

    assert result.exit_code == 2
    output = plain(result.output)
    assert "--json" in output and "--format" in output


# r7: a real install in a scratch consumer --------------------------------------


@pytest.mark.integration
def test_consumer_after_a_real_install_has_no_stop_handler_or_plugin_folder(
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
        "antigravity.okf-stop",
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
    # Later corrections are appended, never written into the record's sections,
    # which keep the three-section shape it was written in.
    sections = [
        s
        for s in _sections(_decision().read_text())
        if not s.startswith("Correction, ") and s != "Corrections"
    ]
    assert sections == ["Context", "Decision", "Consequences"]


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

    assert "kmctl update" not in text and "plugin patch" not in text
    assert "--format" in text and "injectSteps" in text
    assert ".agents/hooks.json" in text


def test_docs_install_how_to_covers_antigravity() -> None:
    text = _flat(INSTALL_HOW_TO.read_text())

    assert "apm install --target antigravity" in text
    assert "kmctl update" not in text and "plugin patch" not in text
    assert "trust" in text.lower()
    assert re.search(r"okf's MCP server[^.]*needs `?uv`?", text), (
        "uv for the MCP server"
    )


# doctor finds what only APM 0.33.0 wrote, so the install can be switched ------

APM_OKF_HANDLER = {
    "type": "command",
    "statusMessage": "Checking OKF bundle...",
    "command": 'bash ".agents/hooks/okf-skills/hooks/okf-stop-check.sh"',
    "timeout": 15,
}
#: kmctl's SessionStart hook as APM 0.39.3 deploys it for Antigravity (spike:apm-039-compat/5).
DEPLOYED_START = {
    "type": "command",
    "command": 'sh "./hooks/antigravity/kmctl-briefing.sh"',
    "timeout": 10,
}
#: The inline hook APM 0.33.0 installed from kmctl up to v1.0.0.
INLINE_START = {
    "type": "command",
    "command": (
        "command -v kmctl >/dev/null 2>&1 || { echo '{}'; exit 0; }; "
        "out=$(kmctl briefing --format antigravity 2>/dev/null) "
        "&& printf '%s\\n' \"$out\" || echo '{}'; exit 0"
    ),
    "timeout": 10,
}


def _apm_hooks(repo: Path, data: object) -> Path:
    path = repo / antigravity.APM_HOOKS
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data))
    return path


def test_not_switched_okf_stop_handler_is_found_in_any_named_hook(repo: Path) -> None:
    other = {"type": "command", "command": "echo other", "timeout": 5}
    _apm_hooks(
        repo, {"theirs": {"Stop": [other]}, "okf": {"Stop": [other, APM_OKF_HANDLER]}}
    )

    assert antigravity.apm_okf_stop_present(repo)


def test_not_switched_okf_stop_handler_absent_without_apm_0_33s_command(
    repo: Path,
) -> None:
    other = {"type": "command", "command": "bash okf-stop-check.sh", "timeout": 5}
    _apm_hooks(
        repo, {"kmctl": {"SessionStart": [DEPLOYED_START]}, "x": {"Stop": [other]}}
    )

    assert not antigravity.apm_okf_stop_present(repo)
    assert not antigravity.apm_okf_stop_present(repo / "missing")


def test_not_switched_unparsable_hooks_file_raises(repo: Path) -> None:
    _apm_hooks(repo, "not json okf-stop-check.sh")

    with pytest.raises(antigravity.PluginError):
        antigravity.apm_okf_stop_present(repo)
    assert antigravity.kmctl_start_commands(repo) == []


def test_hook_form_script_and_inline_are_told_apart(repo: Path) -> None:
    """The deployed script hook counts as kmctl's hook; the 0.33.0 inline one is found as not switched."""
    _apm_hooks(repo, {"kmctl": {"SessionStart": [DEPLOYED_START]}})
    assert antigravity.hook_present(repo)
    assert not antigravity.inline_hook_present(repo)

    _apm_hooks(repo, {"kmctl": {"SessionStart": [INLINE_START]}})
    assert not antigravity.hook_present(repo)
    assert antigravity.inline_hook_present(repo)
    assert antigravity.kmctl_start_commands(repo) == [INLINE_START["command"]]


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
    assert "antigravity.okf-stop" in commands


# kmctl-thin-cli: no agents and no Stop hook of kmctl's own in Antigravity ----------


def test_package_ships_no_stop_handler_and_no_agent_writer() -> None:
    """The package's Antigravity hooks.json holds SessionStart alone, and kmctl has no code that writes agy files."""
    shipped = json.loads(
        (ROOT / "packages/kmctl/apm/antigravity/.apm/hooks/hooks.json").read_text()
    )
    assert shipped == antigravity.package_hooks("antigravity")
    assert list(shipped["hooks"]) == ["SessionStart"]
    for name in (
        "STOP_COMMAND",
        "write_plugin",
        "plugin_files",
        "translate_agent",
        "drop_apm_okf_stop",
    ):
        assert not hasattr(antigravity, name), name
