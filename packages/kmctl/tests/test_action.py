"""The GitHub Action's script, run locally against fixture repositories (ADR 0005)."""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from helpers import fill

from kmctl.accept import accept
from kmctl.docs_index import folder_index

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "action" / "knowledge-ci.sh"
AGENT = ROOT / "action" / "agent.py"


def _env() -> dict[str, str]:
    """This process's environment without the CI runner's GitHub variables.

    On a pull request run the runner sets GITHUB_EVENT_NAME, GITHUB_BASE_REF
    and more; the scripts under test would read them and look for a base
    branch the scratch repository lacks. Each test adds the ones it means.
    """
    return {k: v for k, v in os.environ.items() if not k.startswith("GITHUB_")}


def _git(cwd: Path, *args: str) -> None:
    env = _env() | {
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.com",
    }
    subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True)


def _kmctl_bin(tmp_path: Path, crash_review_due: bool = False) -> Path:
    """A folder with a kmctl that runs this checkout's code, optionally crashing on review due."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    crash = (
        'if [ "$1" = review ]; then echo "Traceback: boom" >&2; exit 2; fi\n'
        if crash_review_due
        else ""
    )
    (bin_dir / "kmctl").write_text(
        f'#!/bin/sh\n{crash}exec {sys.executable} -c "import sys; from kmctl import main; sys.argv[0] = \'kmctl\'; main()" "$@"\n'
    )
    (bin_dir / "kmctl").chmod(0o755)
    return bin_dir


def _repo(path: Path, *, broken: bool = False, due: bool = False) -> Path:
    """A committed repository with a bundle; optionally an unlisted concept, or a concept due."""
    path.mkdir(parents=True)
    _git(path, "init", "-q", "-b", "main")
    okf = path / ".okf"
    okf.mkdir()
    (okf / "index.md").write_text('---\nokf_version: "0.2"\n---\n\n# Bundle\n')
    (okf / "log.md").write_text("# Log\n")
    if broken:
        (okf / "unlisted.md").write_text(
            '---\ntype: note\ntitle: "U"\ndescription: "U."\n---\n'
        )
    if due:
        (okf / "index.md").write_text(
            (okf / "index.md").read_text() + "\n- [Note](note.md): a note.\n"
        )
        (okf / "note.md").write_text(
            '---\ntype: note\ntitle: "N"\ndescription: "N."\n'
            "stale_after: 2020-01-01T00:00:00Z\n---\n"
        )
    _git(path, "add", "-A")
    _git(path, "commit", "-q", "-m", "c")
    return path


def _run(
    repo: Path, bin_dir: Path, tmp_path: Path, extra: dict[str, str] | None = None
) -> tuple[subprocess.CompletedProcess[str], str]:
    summary = tmp_path / "summary.md"
    summary.write_text("")
    env = (
        _env()
        | {
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
            "GITHUB_STEP_SUMMARY": str(summary),
        }
        | (extra or {})
    )
    proc = subprocess.run(
        ["bash", str(SCRIPT)],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    return proc, summary.read_text()


def test_script_passes_and_writes_the_check_report(tmp_path: Path) -> None:
    proc, summary = _run(_repo(tmp_path / "r"), _kmctl_bin(tmp_path), tmp_path)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "## kmctl check" in summary


def test_script_passes_and_shows_root_missing_folder_link(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "r")
    (repo / "docs/how-to").mkdir(parents=True)
    (repo / "docs/README.md").write_text("# Docs\n")
    (repo / "docs/how-to/install.md").write_text("# Install\n")
    (repo / "docs/how-to/README.md").write_text(folder_index(repo / "docs/how-to"))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "docs")

    proc, summary = _run(repo, _kmctl_bin(tmp_path), tmp_path)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "warning  index  docs/README.md  does not link how-to/" in summary
    assert "all checks passed, 1 warning" in summary


def test_script_fails_when_check_fails(tmp_path: Path) -> None:
    proc, summary = _run(
        _repo(tmp_path / "r", broken=True), _kmctl_bin(tmp_path), tmp_path
    )

    assert proc.returncode != 0
    assert "unlisted.md" in summary


def _ready_pull_request(tmp_path: Path) -> dict[str, str]:
    """The environment GitHub gives a ready pull request into main."""
    event = tmp_path / "ready.json"
    event.write_text(json.dumps({"pull_request": {"draft": False}}))
    return {
        "GITHUB_EVENT_NAME": "pull_request",
        "GITHUB_EVENT_PATH": str(event),
        "GITHUB_BASE_REF": "main",
    }


def _headings(summary: str) -> list[str]:
    return [line for line in summary.splitlines() if line.startswith("## ")]


def test_checks_mode_runs_no_review_due_on_a_pull_request(tmp_path: Path) -> None:
    """On a pull request, a due concept passes and the summary holds only kmctl check's report.

    The kmctl here crashes on any review verb, so a pass also shows the
    script never ran a review verb.
    """
    repo = _repo(tmp_path / "r", due=True)
    _git(repo, "update-ref", "refs/remotes/origin/main", "main")

    proc, summary = _run(
        repo,
        _kmctl_bin(tmp_path, crash_review_due=True),
        tmp_path,
        _ready_pull_request(tmp_path),
    )

    assert proc.returncode == 0, proc.stdout + proc.stderr + summary
    assert _headings(summary) == ["## kmctl check"]
    assert "review due" not in summary
    assert "made due" not in summary


def test_checks_mode_runs_no_review_due_on_a_push(tmp_path: Path) -> None:
    """On a push, a due concept passes and the summary holds only kmctl check's report."""
    proc, summary = _run(
        _repo(tmp_path / "r", due=True),
        _kmctl_bin(tmp_path, crash_review_due=True),
        tmp_path,
        {"GITHUB_EVENT_NAME": "push"},
    )

    assert proc.returncode == 0, proc.stdout + proc.stderr + summary
    assert _headings(summary) == ["## kmctl check"]
    assert "review due" not in summary


def test_checks_mode_deepens_a_shallow_clone_and_fetches_the_base(
    tmp_path: Path,
) -> None:
    """The script keeps the full history and the base branch that kmctl check --base reads."""
    origin = _repo(tmp_path / "origin", due=True)
    (origin / "extra.txt").write_text("x\n")
    _git(origin, "add", "-A")
    _git(origin, "commit", "-q", "-m", "second")
    clone = tmp_path / "clone"
    subprocess.run(
        ["git", "clone", "-q", "--depth", "1", origin.resolve().as_uri(), str(clone)],
        check=True,
        capture_output=True,
    )
    _git(clone, "update-ref", "-d", "refs/remotes/origin/main")

    proc, summary = _run(
        clone, _kmctl_bin(tmp_path), tmp_path, _ready_pull_request(tmp_path)
    )

    def git_out(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=clone, capture_output=True, text=True, check=True
        ).stdout.strip()

    assert proc.returncode == 0, proc.stdout + proc.stderr + summary
    assert git_out("rev-parse", "--is-shallow-repository") == "false"
    assert git_out("rev-list", "--count", "HEAD") == "2"
    assert git_out("rev-parse", "origin/main") == git_out("rev-parse", "HEAD")


def test_checks_mode_script_runs_no_review_due() -> None:
    """knowledge-ci.sh runs kmctl check alone, and keeps the history and base fetches."""
    script = SCRIPT.read_text()

    assert "kmctl review" not in script
    assert "review due" not in script
    assert "git fetch --quiet --unshallow" in script
    assert 'check_args+=(--base "$base_ref")' in script


RUN_ENV = {
    "GITHUB_SERVER_URL": "https://github.com",
    "GITHUB_REPOSITORY": "acme/widgets",
    "GITHUB_RUN_ID": "42",
    "GITHUB_RUN_ATTEMPT": "2",
}
RUN_URL = "https://github.com/acme/widgets/actions/runs/42/attempts/2"


def _error_lines(out: str) -> list[str]:
    return [line for line in out.splitlines() if line.startswith("::error")]


def test_script_prints_error_line_when_check_fails(tmp_path: Path) -> None:
    proc, _ = _run(
        _repo(tmp_path / "r", broken=True), _kmctl_bin(tmp_path), tmp_path, RUN_ENV
    )

    assert proc.returncode != 0
    lines = _error_lines(proc.stdout)
    assert len(lines) == 1, proc.stdout
    assert "kmctl check failed" in lines[0]
    assert "summary page" in lines[0]
    assert RUN_URL in lines[0]


def test_script_prints_no_error_line_when_passing(tmp_path: Path) -> None:
    proc, _ = _run(_repo(tmp_path / "r"), _kmctl_bin(tmp_path), tmp_path, RUN_ENV)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert _error_lines(proc.stdout) == []


def test_script_prints_error_line_without_run_url(tmp_path: Path) -> None:
    env = {k: "" for k in RUN_ENV}
    proc, _ = _run(
        _repo(tmp_path / "r", broken=True), _kmctl_bin(tmp_path), tmp_path, env
    )

    assert proc.returncode != 0
    lines = _error_lines(proc.stdout)
    assert len(lines) == 1, proc.stdout
    assert "kmctl check failed" in lines[0]
    assert "summary page" in lines[0]
    assert "http" not in lines[0]
    assert "/actions/runs/" not in lines[0]


def test_action_and_workflow_wiring() -> None:
    action = yaml.safe_load((ROOT / "action.yml").read_text())
    workflows = list((ROOT / ".github" / "workflows").glob("*.yml"))

    assert action["runs"]["using"] == "composite"
    assert any(
        "knowledge-ci.sh" in str(step.get("run", ""))
        for step in action["runs"]["steps"]
    )
    assert any("uses: ./" in w.read_text() for w in workflows)


def test_action_install_subdirectory_is_packages_kmctl() -> None:
    """The action installs kmctl from packages/kmctl of the tag it runs at, not from the root (ADR 0044)."""
    action = yaml.safe_load((ROOT / "action.yml").read_text())
    [install] = [
        s for s in action["runs"]["steps"] if "uv tool install" in s.get("run", "")
    ]

    assert (
        install["run"] == 'uv tool install "${{ github.action_path }}/packages/kmctl"'
    )
    assert (ROOT / "packages" / "kmctl" / "pyproject.toml").is_file()


WORKFLOW = ROOT / ".github" / "workflows" / "knowledge-audit.yml"
TOKENS = ("GH_TOKEN", "GITHUB_TOKEN")
OLD_AUDIT = (
    "action/knowledge-audit.sh",
    "action/audit-batches.py",
    "action/audit-report.py",
    "action/hermes/kmctl-read/__init__.py",
    "action/knowledge-audit-issue.sh",
)


def test_old_audit_is_gone() -> None:
    texts = [
        (ROOT / "action.yml").read_text(),
        WORKFLOW.read_text(),
        (ROOT / "pyproject.toml").read_text(),
        (ROOT / "packages" / "kmctl" / "pyproject.toml").read_text(),
    ]

    for rel in OLD_AUDIT:
        assert not (ROOT / rel).exists(), rel
    for text in texts:
        assert "hermes" not in text.lower()
        assert "knowledge-audit-issue" not in text


def _uses(steps: list[dict], prefix: str) -> list[dict]:
    return [s for s in steps if str(s.get("uses", "")).startswith(prefix)]


def _no_token(step_or_job: dict) -> None:
    text = yaml.safe_dump(step_or_job)
    for name in (*TOKENS, "github.token"):
        assert name not in text, name


def _no_cache(steps: list[dict]) -> None:
    """Every setup-uv turns its cache off, and no step uses actions/cache."""
    uvs = _uses(steps, "astral-sh/setup-uv")
    assert uvs
    for step in uvs:
        assert step.get("with", {}).get("enable-cache") is False, step
    assert _uses(steps, "actions/cache") == []


def _agent_steps(steps: list[dict]) -> tuple[dict, dict]:
    """The agent step and the upload after it."""
    agent = next(s for s in steps if "--model" in str(s.get("run", "")))
    keep = _uses(steps, "actions/upload-artifact")[0]
    assert steps.index(agent) < steps.index(keep)
    return agent, keep


def _publish_steps(steps: list[dict]) -> tuple[dict, dict]:
    """The artifact download and the publish step after it."""
    fetch = next(
        s
        for s in _uses(steps, "actions/download-artifact")
        if "publish" in str(s.get("if", ""))
    )
    post = next(
        s
        for s in steps
        if "agent.py" in str(s.get("run", "")) and "publish" in str(s.get("run", ""))
    )
    assert steps.index(fetch) < steps.index(post)
    return fetch, post


def test_action_audit_mode_runs_agent_without_token() -> None:
    action = yaml.safe_load((ROOT / "action.yml").read_text())
    steps = action["runs"]["steps"]
    agent, keep = _agent_steps(steps)

    assert action["inputs"]["mode"]["default"] == "checks"
    for name in ("model", "base_url", "api_key_env", "timeout"):
        assert action["inputs"][name]["description"], name
        assert f"${{{{ inputs.{name} }}}}" in agent["env"].values(), name
    assert "provider" not in action["inputs"]
    for step in (agent, keep):
        assert "inputs.mode == 'audit'" in step["if"], step
    assert "${{ github.action_path }}/action/agent.py" in agent["run"]
    _no_cache(steps)
    for step in steps:
        if "inputs.mode == 'audit'" in str(step.get("if", "")):
            _no_token(step)
    assert keep["with"] == {
        "name": "${{ inputs.report_name }}",
        "path": "${{ runner.temp }}/agent-report",
        "if-no-files-found": "ignore",
    }
    assert action["inputs"]["report_name"]["default"] == "agent-report"


def test_removed_inputs_are_gone() -> None:
    """Only what the pull request reread needs is left (ADR 0060)."""
    action = yaml.safe_load((ROOT / "action.yml").read_text())

    for name in (
        "audit",
        "prompt",
        "prompt_file",
        "system_prompt_file",
        "context",
        "skills",
        "mention",
        "issue_title",
    ):
        assert name not in action["inputs"], name
    assert action["inputs"]["title"]["default"] == "Knowledge audit"


def test_action_installs_kmctl_only_for_checks() -> None:
    action = yaml.safe_load((ROOT / "action.yml").read_text())
    [install] = [
        s for s in action["runs"]["steps"] if "uv tool install" in s.get("run", "")
    ]

    assert install["if"] == "inputs.mode == 'checks'"


def test_action_publish_mode_posts_from_the_artifact() -> None:
    action = yaml.safe_load((ROOT / "action.yml").read_text())
    steps = action["runs"]["steps"]
    fetch, post = _publish_steps(steps)

    for name in ("min_severity", "title"):
        assert action["inputs"][name]["description"], name
        assert f"${{{{ inputs.{name} }}}}" in post["env"].values(), name
    assert action["inputs"]["min_severity"]["default"] == "low"
    for step in (fetch, post):
        assert "inputs.mode == 'publish'" in step["if"], step
    assert fetch["with"] == {
        "name": "${{ inputs.report_name }}",
        "path": "${{ runner.temp }}/agent-report",
    }
    assert "${{ github.action_path }}/action/agent.py" in post["run"]
    assert '"$RUNNER_TEMP/agent-report/report.json"' in post["run"]
    assert post["env"]["GH_TOKEN"] == "${{ github.token }}"
    fetch_previous = _previous_step(steps)
    holders = [post, fetch_previous, _suggest_step(steps), *_status_steps(steps)]
    for step in steps:
        if not any(step is holder for holder in holders):
            _no_token(step)
    assert "publish" in action["inputs"]["mode"]["description"]


def _event_check(steps: list[dict]) -> dict:
    """The step that decides whether the audit runs for this event."""
    return next(s for s in steps if "GITHUB_EVENT_NAME" in str(s.get("run", "")))


def _run_check(
    step: dict, event: str, tmp_path: Path, **env: str
) -> tuple[subprocess.CompletedProcess[str], str]:
    """Run the event check as GitHub would; return the process and what it wrote to GITHUB_OUTPUT."""
    output = tmp_path / f"output-{event}-{len(env)}"
    output.write_text("")
    proc = subprocess.run(
        ["bash", "-c", step["run"]],
        env=_env() | {"GITHUB_EVENT_NAME": event, "GITHUB_OUTPUT": str(output)} | env,
        capture_output=True,
        text=True,
        check=False,
    )
    return proc, output.read_text()


SAME_REPO = {"HEAD_REPO": "o/r", "BASE_REPO": "o/r", "ACTOR": "alice"}


def _action_steps() -> list[dict]:
    return yaml.safe_load((ROOT / "action.yml").read_text())["runs"]["steps"]


def test_event_check_runs_only_on_a_same_repository_pull_request(
    tmp_path: Path,
) -> None:
    steps = _action_steps()
    check = _event_check(steps)
    agent, _ = _agent_steps(steps)

    assert "inputs.mode == 'audit'" in check["if"]
    assert steps.index(check) < steps.index(agent)
    assert check["env"]["HEAD_REPO"] == (
        "${{ github.event.pull_request.head.repo.full_name }}"
    )
    assert check["env"]["BASE_REPO"] == "${{ github.repository }}"
    assert check["env"]["ACTOR"] == "${{ github.actor }}"
    proc, output = _run_check(check, "pull_request", tmp_path, **SAME_REPO)
    assert proc.returncode == 0, proc.stderr
    assert "run=true" in output
    for env in (
        {**SAME_REPO, "HEAD_REPO": "someone/fork"},
        {**SAME_REPO, "ACTOR": "dependabot[bot]"},
    ):
        proc, output = _run_check(check, "pull_request", tmp_path, **env)
        assert proc.returncode == 0, proc.stderr
        assert "run=false" in output
    proc, output = _run_check(check, "schedule", tmp_path, **SAME_REPO)
    assert proc.returncode != 0
    assert "refused for event 'schedule'" in proc.stderr
    assert "run=true" not in output


def test_event_check_skips_fork_pull_request(tmp_path: Path) -> None:
    steps = _action_steps()
    check = _event_check(steps)
    agent, _ = _agent_steps(steps)

    for env in (
        {**SAME_REPO, "HEAD_REPO": "someone/fork"},
        {**SAME_REPO, "ACTOR": "dependabot[bot]"},
    ):
        proc, output = _run_check(check, "pull_request", tmp_path, **env)
        assert proc.returncode == 0, proc.stderr
        assert "::notice::" in proc.stdout
        assert "run=false" in output
    gate = f"steps.{check['id']}.outputs.run == 'true'"
    assert gate in agent["if"]


def test_event_check_refuses_other_events(tmp_path: Path) -> None:
    check = _event_check(_action_steps())

    for event in ("pull_request_target", "push", "schedule"):
        proc, output = _run_check(check, event, tmp_path, **SAME_REPO)
        assert proc.returncode != 0, event
        assert f"refused for event '{event}'" in proc.stderr
        assert "run=true" not in output


def _stub_bin(tmp_path: Path) -> tuple[Path, Path]:
    """A uv that records its arguments and a git that answers the agent step's calls."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(parents=True)
    calls = tmp_path / "uv-args.json"
    (bin_dir / "uv").write_text(
        f"#!{sys.executable}\nimport json, sys\n"
        f"json.dump(sys.argv[1:], open({str(calls)!r}, 'w'))\n"
    )
    (bin_dir / "git").write_text(
        "#!/bin/sh\n"
        'case "$1" in\n'
        '  rev-parse) [ "$2" = --show-prefix ] && echo "sub/"; exit 0 ;;\n'
        '  worktree) [ -d "$5" ] && [ -z "$(ls -A "$5")" ] || exit 9; exit 0 ;;\n'
        "esac\n"
        "exit 0\n"
    )
    for name in ("uv", "git"):
        (bin_dir / name).chmod(0o755)
    return bin_dir, calls


def _run_step(step: dict, tmp_path: Path, event: str, **env: str) -> list[str]:
    """Run a step's script with stub uv and git; return the arguments uv got."""
    bin_dir, calls = _stub_bin(tmp_path)
    (tmp_path / "runner").mkdir()
    script = step["run"].replace("${{ github.action_path }}", str(ROOT))
    base_env = {k: "" for k in step.get("env", {})}
    # GitHub runs a bash step as bash --noprofile --norc -eo pipefail.
    proc = subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script],
        cwd=tmp_path,
        env=_env()
        | base_env
        | {
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
            "GITHUB_EVENT_NAME": event,
            "GITHUB_BASE_REF": "main",
            "BASE_BRANCH": "main",
            "RUNNER_TEMP": str(tmp_path / "runner"),
            "MODEL": "test",
            "TIMEOUT": "30m",
        }
        | env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(calls.read_text())


def test_agent_step_passes_base_without_a_worktree(tmp_path: Path) -> None:
    agent, _ = _agent_steps(_action_steps())

    args = _run_step(agent, tmp_path, "pull_request")

    assert args[args.index("--base") + 1] == "origin/main"
    assert "--instructions-root" not in args and "--no-shell" not in args
    assert "git worktree" not in agent["run"]
    assert not list((tmp_path / "runner").iterdir())


def test_publish_step_passes_pr(tmp_path: Path) -> None:
    _, post = _publish_steps(_action_steps())

    assert post["env"]["PR_NUMBER"] == (
        "${{ inputs.pr || github.event.pull_request.number }}"
    )
    args = _run_step(
        post, tmp_path, "pull_request", PR_NUMBER="12", MIN_SEVERITY="high"
    )
    assert args[args.index("--pr") + 1] == "12"


def test_publish_step_refuses_without_a_pull_request(tmp_path: Path) -> None:
    _, post = _publish_steps(_action_steps())
    bin_dir, calls = _stub_bin(tmp_path)
    script = post["run"].replace("${{ github.action_path }}", str(ROOT))

    proc = subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script],
        env=_env()
        | {
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
            "GITHUB_EVENT_NAME": "workflow_dispatch",
            "PR_NUMBER": "",
            "RUNNER_TEMP": str(tmp_path),
        },
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 1
    assert "give the pr input, or run on a pull_request" in proc.stderr
    assert not calls.exists()


def _agent_parser():
    """Load action/agent.py and return its argument parser."""
    spec = importlib.util.spec_from_file_location("action_agent", AGENT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["action_agent"] = module
    spec.loader.exec_module(module)
    return module.parser()


def _script_args(uv_args: list[str]) -> list[str]:
    """The arguments after agent.py in a captured ``uv run ... agent.py ...``."""
    at = next(i for i, a in enumerate(uv_args) if a.endswith("action/agent.py"))
    return uv_args[at + 1 :]


def test_step_arguments_parse_with_the_agent(tmp_path: Path) -> None:
    """A flag the agent no longer takes fails here, not in a consumer's first run."""
    steps = _action_steps()
    agent, _ = _agent_steps(steps)
    _, post = _publish_steps(steps)
    parser = _agent_parser()

    for extra in ({}, {"BASE_URL": "http://x/v1", "API_KEY_ENV": "K"}):
        run_args = _script_args(
            _run_step(agent, tmp_path / f"run{len(extra)}", "pull_request", **extra)
        )
        parsed = parser.parse_args(run_args)
        assert parsed.command == "run" and parsed.base == "origin/main"
    publish_args = _script_args(
        _run_step(
            post,
            tmp_path / "publish",
            "pull_request",
            PR_NUMBER="12",
            MIN_SEVERITY="high",
            TITLE="Knowledge audit",
        )
    )
    parsed = parser.parse_args(publish_args)
    assert parsed.command == "publish" and parsed.pr == 12
    previous_args = _script_args(
        _run_step(
            _previous_step(steps),
            tmp_path / "previous",
            "pull_request",
            PR_NUMBER="12",
            TITLE="Knowledge audit",
            REPORT_NAME="agent-report",
        )
    )
    assert parser.parse_args(previous_args).command == "previous"


def _previous_step(steps: list[dict]) -> dict:
    """The step that runs agent.py previous."""
    return next(
        s
        for s in steps
        if "agent.py" in str(s.get("run", ""))
        and "previous --pr" in str(s.get("run", ""))
    )


def test_previous_mode_uploads_the_report(tmp_path: Path) -> None:
    """Previous mode fetches with a token in its own step and hands the report on as an artifact."""
    steps = _action_steps()
    fetch = _previous_step(steps)
    [hand] = [
        s
        for s in _uses(steps, "actions/upload-artifact")
        if "previous" in str(s.get("if", ""))
    ]

    assert fetch["if"] == "inputs.mode == 'previous'"
    assert fetch["env"]["GH_TOKEN"] == "${{ github.token }}"
    assert hand["if"] == "inputs.mode == 'previous'"
    assert hand["with"]["name"] == "previous-report"
    assert hand["with"]["path"] == "${{ runner.temp }}/previous-report"
    args = _script_args(
        _run_step(
            fetch,
            tmp_path,
            "pull_request",
            PR_NUMBER="12",
            TITLE="Knowledge audit",
            REPORT_NAME="agent-report",
        )
    )
    parsed = _agent_parser().parse_args(args)
    assert parsed.command == "previous" and parsed.pr == 12
    assert parsed.out == str(tmp_path / "runner" / "previous-report")


def test_audit_step_passes_previous_only_when_present(tmp_path: Path) -> None:
    """The agent step passes --previous when the artifact arrived, and --head always."""
    steps = _action_steps()
    agent, _ = _agent_steps(steps)
    [download] = [
        s
        for s in _uses(steps, "actions/download-artifact")
        if "audit" in str(s.get("if", ""))
    ]
    assert download["with"]["name"] == "previous-report"
    assert download["continue-on-error"] is True
    assert steps.index(download) < steps.index(agent)
    assert agent["env"]["HEAD_SHA"] == (
        "${{ inputs.head || github.event.pull_request.head.sha }}"
    )

    without = _run_step(agent, tmp_path / "none", "pull_request", HEAD_SHA="abc")
    assert "--previous" not in without
    assert without[without.index("--head") + 1] == "abc"

    with_dir = tmp_path / "some"
    (with_dir / "runner" / "previous-report").mkdir(parents=True)
    (with_dir / "runner" / "previous-report" / "report.json").write_text("{}")
    bin_dir, calls = _stub_bin(with_dir)
    script = agent["run"].replace("${{ github.action_path }}", str(ROOT))
    subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script],
        cwd=with_dir,
        env=_env()
        | {k: "" for k in agent["env"]}
        | {
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
            "GITHUB_BASE_REF": "main",
            "RUNNER_TEMP": str(with_dir / "runner"),
            "MODEL": "test",
            "TIMEOUT": "30m",
            "HEAD_SHA": "abc",
            "BASE_BRANCH": "main",
        },
        check=True,
    )
    given = json.loads(calls.read_text())
    assert given[given.index("--previous") + 1] == str(
        with_dir / "runner" / "previous-report" / "report.json"
    )
    assert _agent_parser().parse_args(_script_args(given)).previous


def test_publish_step_tolerates_missing_artifact() -> None:
    fetch, _ = _publish_steps(_action_steps())

    assert fetch["continue-on-error"] is True


def _draft_repo(path: Path) -> Path:
    """A committed repository from kmctl init, its ADR 0001 accepted, with one draft decision, 0002."""
    from typer.testing import CliRunner

    from kmctl import app

    path.mkdir(parents=True)
    _git(path, "init", "-q", "-b", "main")
    from kmctl.concepts import new_concept

    runner = CliRunner()
    assert runner.invoke(app, ["init", "--path", str(path)]).exit_code == 0
    accept(path, "1", "human:ada")
    new_concept(path, "decision", "Use a queue", "Use a queue.", draft=True)
    fill(max((path / ".okf/decisions").glob("0*.md")))
    _git(path, "add", "-A")
    _git(path, "commit", "-q", "-m", "c")
    return path


def _run_drafts(
    tmp_path: Path, drafts: str | None, event: str | None, pr_draft: bool | None
) -> tuple[subprocess.CompletedProcess[str], str]:
    """Run the script on a repository with a draft decision, as GitHub would for ``event``."""
    repo = _draft_repo(tmp_path / "r")
    summary = tmp_path / "summary.md"
    summary.write_text("")
    env = {k: v for k, v in _env().items() if k != "KMCTL_DRAFTS"} | {
        "PATH": f"{_kmctl_bin(tmp_path)}:{os.environ['PATH']}",
        "GITHUB_STEP_SUMMARY": str(summary),
    }
    if drafts is not None:
        env["KMCTL_DRAFTS"] = drafts
    if event is not None:
        payload = tmp_path / "event.json"
        payload.write_text(
            json.dumps({"pull_request": {"draft": pr_draft}})
            if pr_draft is not None
            else "{}"
        )
        env |= {"GITHUB_EVENT_NAME": event, "GITHUB_EVENT_PATH": str(payload)}
    proc = subprocess.run(
        ["bash", str(SCRIPT)],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    return proc, summary.read_text()


def test_drafts_fail_on_a_pull_request_ready_for_review(tmp_path: Path) -> None:
    proc, summary = _run_drafts(tmp_path, None, "pull_request", pr_draft=False)

    assert proc.returncode != 0
    assert "error  draft  .okf/decisions/0002-use-a-queue.md" in summary
    assert "Draft decisions fail (drafts: fail-when-ready)." in summary


def test_drafts_pass_on_a_draft_pull_request(tmp_path: Path) -> None:
    proc, summary = _run_drafts(tmp_path, None, "pull_request", pr_draft=True)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "Draft decisions pass here (drafts: fail-when-ready)." in summary


def test_drafts_pass_on_a_push(tmp_path: Path) -> None:
    proc, summary = _run_drafts(tmp_path, None, "push", pr_draft=None)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "draft  .okf/decisions" not in summary


def test_drafts_fail_always_and_pass_never(tmp_path: Path) -> None:
    failing, _ = _run_drafts(tmp_path / "a", "fail", "push", pr_draft=None)
    passing, _ = _run_drafts(tmp_path / "b", "pass", "pull_request", pr_draft=False)

    assert failing.returncode != 0
    assert passing.returncode == 0, passing.stdout + passing.stderr


def test_drafts_refuses_an_unknown_value(tmp_path: Path) -> None:
    proc, _ = _run_drafts(tmp_path, "sometimes", None, pr_draft=None)

    assert proc.returncode == 1
    assert (
        "drafts must be fail-when-ready, fail or pass, not 'sometimes'" in proc.stderr
    )


def test_action_passes_the_drafts_input_to_the_script() -> None:
    action = yaml.safe_load((ROOT / "action.yml").read_text())

    assert action["inputs"]["drafts"]["default"] == "fail-when-ready"
    [step] = [
        s for s in action["runs"]["steps"] if "knowledge-ci.sh" in str(s.get("run", ""))
    ]
    assert step["env"]["KMCTL_DRAFTS"] == "${{ inputs.drafts }}"


def test_action_runs_the_agent_script_without_uv_config() -> None:
    agent, _ = _agent_steps(_action_steps())
    _, post = _publish_steps(_action_steps())

    for step in (agent, post):
        assert "uv run --no-config --script" in step["run"], step["name"]
        assert "uv run --script" not in step["run"], step["name"]


@pytest.mark.parametrize("event", ["workflow_dispatch", "issue_comment"])
def test_event_check_runs_on_a_dispatch_or_comment_with_a_base(
    tmp_path: Path, event: str
) -> None:
    """A dispatch or a comment runs the audit when the previous job's base reaches it, and is refused without."""
    check = _event_check(_action_steps())

    assert check["env"]["BASE_INPUT"] == "${{ inputs.base }}"
    proc, output = _run_check(check, event, tmp_path, BASE_INPUT="main")
    assert proc.returncode == 0, proc.stderr
    assert "run=true" in output
    proc, output = _run_check(check, event, tmp_path, BASE_INPUT="")
    assert proc.returncode != 0
    assert f"refused for {event} without the base input" in proc.stderr
    assert "run=true" not in output


def test_agent_step_reads_base_and_head_from_inputs_or_event(tmp_path: Path) -> None:
    """The step's base and head come from the inputs on a dispatch, from the event on a pull request."""
    agent, _ = _agent_steps(_action_steps())

    assert agent["env"]["BASE_BRANCH"] == "${{ inputs.base || github.base_ref }}"
    assert agent["env"]["HEAD_SHA"] == (
        "${{ inputs.head || github.event.pull_request.head.sha }}"
    )
    args = _run_step(
        agent, tmp_path, "workflow_dispatch", BASE_BRANCH="release", HEAD_SHA="feed"
    )
    assert args[args.index("--base") + 1] == "origin/release"
    assert args[args.index("--head") + 1] == "feed"


def test_agent_step_runs_from_the_action_and_reads_the_checkout(
    tmp_path: Path,
) -> None:
    """uv runs in the action's folder, never the pull request's, and --repo names the checkout."""
    agent, _ = _agent_steps(_action_steps())

    assert agent["working-directory"] == "${{ github.action_path }}"
    assert agent["env"]["REPO_PATH"] == "${{ inputs.path }}"
    assert (
        'uv run --no-config --script "${{ github.action_path }}/action/agent.py"'
        in (agent["run"])
    )
    args = _run_step(
        agent, tmp_path / "rel", "pull_request", REPO_PATH="sub", GITHUB_WORKSPACE="/w"
    )
    assert args[args.index("--repo") + 1] == "/w/sub"
    args = _run_step(
        agent, tmp_path / "abs", "pull_request", REPO_PATH="/x/y", GITHUB_WORKSPACE="/w"
    )
    assert args[args.index("--repo") + 1] == "/x/y"


def test_dispatch_inputs_reach_publish_and_previous(tmp_path: Path) -> None:
    """Publish and previous take pr from the input; previous resolves on each event and exposes outputs."""
    action = yaml.safe_load((ROOT / "action.yml").read_text())
    steps = action["runs"]["steps"]
    fetch = _previous_step(steps)
    _, post = _publish_steps(steps)

    for name in ("pr", "base", "head"):
        assert action["inputs"][name]["description"], name
        assert (
            action["outputs"][name]["value"] == f"${{{{ steps.fetch.outputs.{name} }}}}"
        )
    assert fetch["id"] == "fetch"
    pr_expr = "${{ inputs.pr || github.event.pull_request.number }}"
    assert fetch["env"]["PR_NUMBER"] == (
        "${{ inputs.pr || github.event.pull_request.number"
        " || github.event.issue.number }}"
    )
    assert fetch["env"]["EVENT_HEAD"] == "${{ github.event.pull_request.head.sha }}"
    assert post["env"]["PR_NUMBER"] == pr_expr
    on_dispatch = _run_step(
        fetch,
        tmp_path / "dispatch",
        "workflow_dispatch",
        PR_NUMBER="12",
        TITLE="Knowledge audit",
        REPORT_NAME="agent-report",
        GITHUB_SHA="cafe",
    )
    assert on_dispatch[on_dispatch.index("--resolve") + 1] == "cafe"
    on_pr = _run_step(
        fetch,
        tmp_path / "pr",
        "pull_request",
        PR_NUMBER="12",
        TITLE="Knowledge audit",
        REPORT_NAME="agent-report",
        GITHUB_SHA="merge",
        EVENT_HEAD="beef",
    )
    assert on_pr[on_pr.index("--resolve") + 1] == "beef"
    on_comment = _run_step(
        fetch,
        tmp_path / "comment",
        "issue_comment",
        PR_NUMBER="12",
        TITLE="Knowledge audit",
        REPORT_NAME="agent-report",
        GITHUB_SHA="main-tip",
    )
    assert on_comment[on_comment.index("--resolve") + 1] == ""
    on_schedule = _run_step(
        fetch,
        tmp_path / "schedule",
        "schedule",
        PR_NUMBER="12",
        TITLE="Knowledge audit",
        REPORT_NAME="agent-report",
    )
    assert "--resolve" not in on_schedule
    parser = _agent_parser()
    assert parser.parse_args(_script_args(on_dispatch)).resolve == "cafe"
    assert parser.parse_args(_script_args(on_comment)).resolve == ""


def _status_steps(steps: list[dict]) -> list[dict]:
    """The steps that set the audit commit status."""
    return [s for s in steps if 'agent.py" status' in str(s.get("run", ""))]


def test_pending_and_publish_modes_set_the_audit_status(tmp_path: Path) -> None:
    """Pending mode marks audit pending; publish with head and audit_result settles it."""
    action = yaml.safe_load((ROOT / "action.yml").read_text())
    steps = action["runs"]["steps"]
    [pending] = [s for s in _status_steps(steps) if "pending" in s["if"]]
    [settle] = [s for s in _status_steps(steps) if "publish" in s["if"]]
    parser = _agent_parser()

    assert pending["if"] == "inputs.mode == 'pending'"
    assert (
        pending["env"]["SHA"]
        == "${{ inputs.head || github.event.pull_request.head.sha }}"
    )
    assert pending["env"]["URL"].endswith("/actions/workflows/knowledge-audit.yml")
    args = _script_args(
        _run_step(
            pending, tmp_path / "pending", "pull_request", SHA="abc", URL="https://x/wf"
        )
    )
    parsed = parser.parse_args(args)
    assert (parsed.command, parsed.sha, parsed.state, parsed.url) == (
        "status",
        "abc",
        "pending",
        "https://x/wf",
    )
    assert action["inputs"]["audit_result"]["description"]
    assert (
        "inputs.audit_result != ''" in settle["if"]
        and "inputs.head != ''" in settle["if"]
    )
    assert settle["env"]["RESULT"] == "${{ inputs.audit_result }}"
    for result, state in (
        ("success", "success"),
        ("failure", "failure"),
        ("skipped", "failure"),
    ):
        args = _script_args(
            _run_step(
                settle,
                tmp_path / result,
                "workflow_dispatch",
                RESULT=result,
                SHA="abc",
                RUN="https://x/run",
            )
        )
        assert parser.parse_args(args).state == state, result


def _run_with_agent(
    step: dict, tmp_path: Path, draft: bool, **env: str
) -> tuple[subprocess.CompletedProcess[str], list[list[str]]]:
    """Run a step's script on a pull_request event whose pull request is ``draft``.

    Its uv runs action/agent.py with this Python, and its gh records each
    call; return the run and the gh calls.
    """
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(parents=True)
    calls = tmp_path / "gh-calls.jsonl"
    (bin_dir / "uv").write_text(
        f"#!{sys.executable}\nimport os, sys\nargs = sys.argv[1:]\n"
        "rest = args[args.index('--script') + 1:]\n"
        f"os.execv({sys.executable!r}, [{sys.executable!r}, *rest])\n"
    )
    (bin_dir / "gh").write_text(
        f"#!{sys.executable}\nimport json, sys\n"
        f"open({str(calls)!r}, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n"
        "print('{}')\n"
    )
    for name in ("uv", "gh"):
        (bin_dir / name).chmod(0o755)
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"pull_request": {"draft": draft}}))
    script = step["run"].replace("${{ github.action_path }}", str(ROOT))
    proc = subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script],
        cwd=tmp_path,
        env=_env()
        | {k: "" for k in step.get("env", {})}
        | {
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_EVENT_PATH": str(event),
        }
        | env,
        capture_output=True,
        text=True,
        check=False,
    )
    lines = calls.read_text().splitlines() if calls.exists() else []
    return proc, [json.loads(line) for line in lines]


def _mode_step(mode: str) -> dict:
    """The action's step that runs action/agent.py in ``mode``."""
    [step] = [
        s
        for s in _action_steps()
        if s.get("if") == f"inputs.mode == '{mode}'" and "agent.py" in s.get("run", "")
    ]
    return step


@pytest.mark.parametrize("draft", [True, False])
def test_pending_step_skips_a_draft_pull_request(tmp_path: Path, draft: bool) -> None:
    """On a draft, pending posts no status, exits 0 and says why; on a ready one it posts."""
    proc, calls = _run_with_agent(
        _mode_step("pending"), tmp_path, draft, SHA="abc", URL="https://x/wf"
    )

    assert proc.returncode == 0, proc.stderr
    if draft:
        assert calls == []
        assert "is a draft" in proc.stdout and "ready for review" in proc.stdout
    else:
        [call] = calls
        assert call[:4] == ["api", "-X", "POST", "repos/{owner}/{repo}/statuses/abc"]


def test_suggest_step_skips_a_draft_pull_request(tmp_path: Path) -> None:
    """On a draft, suggest asks gh nothing, exits 0 and says why."""
    proc, calls = _run_with_agent(
        _mode_step("suggest"),
        tmp_path,
        True,
        PR_NUMBER="12",
        BASE_BRANCH="main",
        HEAD_SHA="abc",
    )

    assert proc.returncode == 0, proc.stderr
    assert calls == []
    assert "is a draft" in proc.stdout and "ready for review" in proc.stdout


def test_checks_run_on_a_draft_pull_request(tmp_path: Path) -> None:
    """Mode checks runs kmctl check on a draft pull request, where its drafts pass."""
    for step in _action_steps():
        if "inputs.mode == 'checks'" in str(step.get("if", "")):
            assert "draft" not in step["if"], step
    proc, summary = _run_drafts(tmp_path, None, "pull_request", pr_draft=True)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "## kmctl check" in summary
    assert "all checks passed" in summary


def test_script_passes_base_to_check_on_a_pull_request(tmp_path: Path) -> None:
    """A branch's decision takes a number origin/main already gave another file."""
    from typer.testing import CliRunner

    from kmctl import app
    from kmctl.concepts import new_concept

    repo = _draft_repo(tmp_path / "r")
    runner = CliRunner()
    accepted = runner.invoke(
        app, ["accept", "2", "--by", "human:ada", "--path", str(repo)]
    )
    assert accepted.exit_code == 0, accepted.output
    _git(repo, "commit", "-qam", "accept")
    _git(repo, "branch", "topic")
    for title in ("Use a stream", "Use a log"):
        new_concept(repo, "decision", title, "Why.", draft=False)
        fill(max((repo / ".okf/decisions").glob("0*.md")))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "main")
    _git(repo, "update-ref", "refs/remotes/origin/main", "main")
    _git(repo, "checkout", "-q", "topic")
    new_concept(repo, "decision", "Use a file", "Why.", draft=False)
    fill(max((repo / ".okf/decisions").glob("0*.md")))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "branch")
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"pull_request": {"draft": False}}))

    proc, summary = _run(
        repo,
        _kmctl_bin(tmp_path),
        tmp_path,
        {
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_EVENT_PATH": str(event),
            "GITHUB_BASE_REF": "main",
        },
    )

    assert proc.returncode != 0
    assert (
        "kmctl's mv tool (old decisions/0003-use-a-file, new decisions/0005-use-a-file)"
        in summary
    )
    assert "kmctl mv" not in summary


def test_script_shows_a_rewritten_decision_warning_and_passes(tmp_path: Path) -> None:
    """A pull request that changes a line of an accepted decision gets a warning naming the fix, and passes."""
    from typer.testing import CliRunner

    from kmctl import app

    repo = tmp_path / "r"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    assert CliRunner().invoke(app, ["init", "--path", str(repo)]).exit_code == 0
    accept(repo, "1", "human:ada")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "init")
    _git(repo, "update-ref", "refs/remotes/origin/main", "main")
    _git(repo, "switch", "-q", "-c", "feature")
    [record] = (repo / ".okf" / "decisions").glob("0001-*.md")
    record.write_text(
        record.read_text().replace("a wiki drifts", "a shared wiki drifts")
    )
    _git(repo, "commit", "-qam", "rewrite")
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"pull_request": {"draft": False}}))

    proc, summary = _run(
        repo,
        _kmctl_bin(tmp_path),
        tmp_path,
        {
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_EVENT_PATH": str(event),
            "GITHUB_BASE_REF": "main",
        },
    )
    check = summary.split("## kmctl review due", 1)[0]

    assert proc.returncode == 0, proc.stdout + proc.stderr + summary
    assert f"warning  rewrite  .okf/decisions/{record.name}:" in check
    assert "one line per stale fact" in check
    assert "superseding record" in check


# The summary is best-effort: no summary input, no freshness check (ADR 0069) ---


def test_summary_input_is_gone_from_the_action_and_the_script() -> None:
    action = yaml.safe_load((ROOT / "action.yml").read_text())
    script = SCRIPT.read_text()

    assert "summary" not in action["inputs"]
    assert "inputs.summary" not in (ROOT / "action.yml").read_text()
    assert "KMCTL_SUMMARY" not in script
    assert "--summary-current" not in script


def test_summary_untouched_by_a_ready_pull_request_that_accepts_a_decision(
    tmp_path: Path,
) -> None:
    """A branch that adds a concept and accepts a draft passes with no summary edit and no ack."""
    from typer.testing import CliRunner

    from kmctl import app

    repo = _draft_repo(tmp_path / "r")
    _git(repo, "update-ref", "refs/remotes/origin/main", "main")
    _git(repo, "switch", "-q", "-c", "feature")
    from kmctl.concepts import new_concept

    new_concept(repo, "practice", "Pin tools", "Pin tools.")
    made = CliRunner().invoke(
        app, ["accept", "2", "--by", "human:ada", "--path", str(repo)]
    )
    assert made.exit_code == 0, made.output
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "a concept and an accept, summary untouched")
    payload = tmp_path / "event.json"
    payload.write_text(json.dumps({"pull_request": {"draft": False}}))

    proc, report = _run(
        repo,
        _kmctl_bin(tmp_path),
        tmp_path,
        {
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_EVENT_PATH": str(payload),
            "GITHUB_BASE_REF": "main",
            "KMCTL_SUMMARY": "fail",
        },
    )

    assert proc.returncode == 0, proc.stdout + proc.stderr + report
    assert "Draft decisions fail" in report
    assert "summary ack" not in report
    assert "behind" not in report
    assert "(summary:" not in report


# The draft check covers only the drafts a pull request adds -----------------


def _ready_env(tmp_path: Path, base: str = "main") -> dict[str, str]:
    """The environment GitHub gives a ready pull request into ``base``."""
    event = tmp_path / "ready-event.json"
    event.write_text(json.dumps({"pull_request": {"draft": False}}))
    return {
        "GITHUB_EVENT_NAME": "pull_request",
        "GITHUB_EVENT_PATH": str(event),
        "GITHUB_BASE_REF": base,
    }


def _branch_off_a_draft(tmp_path: Path) -> Path:
    """main holds draft 0002 and is origin/main; the checkout is branch feature."""
    repo = _draft_repo(tmp_path / "r")
    _git(repo, "update-ref", "refs/remotes/origin/main", "main")
    _git(repo, "switch", "-q", "-c", "feature")
    return repo


def _kmctl(repo: Path, *words: str) -> None:
    """Run kmctl ``words`` on ``repo`` in process."""
    from typer.testing import CliRunner

    from kmctl import app

    made = CliRunner().invoke(app, [*words, "--path", str(repo)])
    assert made.exit_code == 0, made.output


def test_draft_base_fails_only_the_added_draft_on_a_ready_pull_request(
    tmp_path: Path,
) -> None:
    """The script passes --base origin/BASE, so only the draft the pull request adds fails."""
    repo = _branch_off_a_draft(tmp_path)
    from kmctl.concepts import new_concept

    new_concept(repo, "decision", "Use a log", "Why.", draft=True)
    fill(max((repo / ".okf/decisions").glob("0*.md")))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "add a draft")

    proc, summary = _run(repo, _kmctl_bin(tmp_path), tmp_path, _ready_env(tmp_path))

    assert proc.returncode != 0
    assert "error  draft  .okf/decisions/0003-use-a-log.md" in summary
    assert "0002-use-a-queue" not in summary


def test_draft_base_refused_when_the_base_cannot_be_read(tmp_path: Path) -> None:
    """A ready pull request whose base git cannot read fails with the fix, not on every draft."""
    repo = _branch_off_a_draft(tmp_path)

    proc, summary = _run(
        repo, _kmctl_bin(tmp_path), tmp_path, _ready_env(tmp_path, base="nope")
    )

    assert proc.returncode == 2
    assert "kmctl check: refused" in summary and "origin/nope" in summary
    assert "error  draft" not in summary


def test_base_draft_never_blocks_an_unrelated_pull_request(tmp_path: Path) -> None:
    """main holds a draft; a ready pull request that changes only other files passes."""
    repo = _branch_off_a_draft(tmp_path)
    (repo / "README.md").write_text("# Hello\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "unrelated")

    proc, summary = _run(repo, _kmctl_bin(tmp_path), tmp_path, _ready_env(tmp_path))

    assert proc.returncode == 0, proc.stdout + proc.stderr + summary
    assert "Draft decisions fail (drafts: fail-when-ready)." in summary
    assert "error  draft" not in summary


def test_base_draft_never_blocks_a_pull_request_that_runs_kmctl_mv(
    tmp_path: Path,
) -> None:
    """The mv tool rewrites a link inside the base draft; the ready pull request still passes."""
    repo = _branch_off_a_draft(tmp_path)
    [first] = (repo / ".okf" / "decisions").glob("0001-*.md")
    draft = repo / ".okf" / "decisions" / "0002-use-a-queue.md"
    draft.write_text(draft.read_text() + f"\nSee [ADR 0001]({first.name}).\n")
    _git(repo, "commit", "-qam", "link")
    _git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    from kmctl.mv import mv

    mv(repo, f"decisions/{first.stem}", "decisions/0001-kept")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "mv")
    assert "(0001-kept.md)" in draft.read_text()

    proc, summary = _run(repo, _kmctl_bin(tmp_path), tmp_path, _ready_env(tmp_path))

    assert proc.returncode == 0, proc.stdout + proc.stderr + summary
    assert "error  draft" not in summary


# Suggest mode: a Commit suggestion per draft decision the pull request adds ---


def _suggest_step(steps: list[dict]) -> dict:
    """The step that runs agent.py suggest."""
    return next(s for s in steps if 'agent.py" \\\n  suggest' in str(s.get("run", "")))


def test_suggest_mode_runs_the_agent_with_kmctl_from_the_action(
    tmp_path: Path,
) -> None:
    """Suggest mode runs agent.py suggest with this action's kmctl, the token and the pull request's base and head."""
    action = yaml.safe_load((ROOT / "action.yml").read_text())
    step = _suggest_step(action["runs"]["steps"])

    assert step["if"] == "inputs.mode == 'suggest'"
    assert "suggest" in action["inputs"]["mode"]["description"]
    assert (
        'uv run --no-config --with "${{ github.action_path }}/packages/kmctl" --script'
        in step["run"]
    )
    assert step["env"]["GH_TOKEN"] == "${{ github.token }}"
    assert step["env"]["PR_NUMBER"] == (
        "${{ inputs.pr || github.event.pull_request.number }}"
    )
    assert step["env"]["HEAD_SHA"] == (
        "${{ inputs.head || github.event.pull_request.head.sha }}"
    )
    assert step["env"]["BASE_BRANCH"] == "${{ inputs.base || github.base_ref }}"
    uv_args = _run_step(
        step,
        tmp_path,
        "pull_request",
        PR_NUMBER="12",
        BASE_BRANCH="main",
        HEAD_SHA="abc",
    )
    assert uv_args[uv_args.index("--with") + 1] == f"{ROOT}/packages/kmctl"
    parsed = _agent_parser().parse_args(_script_args(uv_args))
    assert (parsed.command, parsed.pr, parsed.base, parsed.head) == (
        "suggest",
        12,
        "origin/main",
        "abc",
    )


def test_suggest_step_refuses_without_a_pull_request(tmp_path: Path) -> None:
    step = _suggest_step(_action_steps())
    bin_dir, calls = _stub_bin(tmp_path)
    script = step["run"].replace("${{ github.action_path }}", str(ROOT))

    proc = subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script],
        env=_env()
        | {
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
            "GITHUB_EVENT_NAME": "push",
            "PR_NUMBER": "",
            "BASE_BRANCH": "",
            "HEAD_SHA": "",
        },
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 1
    assert "kmctl suggest: refused for event 'push'" in proc.stderr
    assert not calls.exists()


# The length caps: --base on every pull request, whatever the drafts input ---


def _long_record(repo: Path, number: str, words: int) -> Path:
    """Write accepted, filled-in decision ``number`` with a body of about ``words`` words, and index it."""
    path = repo / ".okf" / "decisions" / f"{number}-long.md"
    path.write_text(
        f'---\ntype: decision\ntitle: "ADR {number}: Long"\ndescription: "Long."\n'
        "status: stable\nverified:\n  - by: human:ada\n    at: 2026-01-01T00:00:00Z\n"
        "---\n\n# Long\n\n## Context\n\n"
        + " ".join(["word"] * words)
        + "\n\n## Decision\n\nchosen\n\n## Consequences\n\nsome\n"
    )
    from typer.testing import CliRunner

    from kmctl import app

    # The record is not committed yet, so it is new and over the cap: a
    # warning, which never fails the check.
    fixed = CliRunner().invoke(app, ["check", "--fix", "--path", str(repo)])
    assert fixed.exit_code == 0, fixed.output
    assert f"warning  decision-length  .okf/decisions/{number}-long.md" in fixed.output
    return path


def _length_branch(tmp_path: Path) -> Path:
    """main holds a 1500-word accepted record and is origin/main; branch feature adds a 1050-word one, committed."""
    repo = tmp_path / "r"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _kmctl(repo, "init")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "init")
    _long_record(repo, "0002", 1500)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "a long record on main")
    _git(repo, "update-ref", "refs/remotes/origin/main", "main")
    _git(repo, "switch", "-q", "-c", "feature")
    _long_record(repo, "0003", 1050)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "a long record on the branch")
    return repo


def _recording_bin(tmp_path: Path) -> tuple[Path, Path]:
    """A kmctl that writes its arguments to a file, then runs this checkout's kmctl."""
    real = _kmctl_bin(tmp_path)
    log = tmp_path / "kmctl-args.txt"
    bin_dir = tmp_path / "rec-bin"
    bin_dir.mkdir()
    (bin_dir / "kmctl").write_text(
        f'#!/bin/sh\necho "$@" >> {log}\nexec {real / "kmctl"} "$@"\n'
    )
    (bin_dir / "kmctl").chmod(0o755)
    return bin_dir, log


@pytest.mark.parametrize(
    ("drafts", "pr_draft"),
    [("pass", False), ("fail", False), ("fail-when-ready", True), (None, False)],
)
def test_length_base_passed_on_every_pull_request(
    tmp_path: Path, drafts: str | None, pr_draft: bool
) -> None:
    """Whatever the drafts input, a pull request runs kmctl check --base origin/BASE, so only the record it adds is over the cap, and that warns without failing."""
    repo = _length_branch(tmp_path)
    bin_dir, log = _recording_bin(tmp_path)
    event = tmp_path / "pr-event.json"
    event.write_text(json.dumps({"pull_request": {"draft": pr_draft}}))
    env = {
        "GITHUB_EVENT_NAME": "pull_request",
        "GITHUB_EVENT_PATH": str(event),
        "GITHUB_BASE_REF": "main",
    }
    if drafts is not None:
        env["KMCTL_DRAFTS"] = drafts

    proc, summary = _run(repo, bin_dir, tmp_path, env)

    assert "--base origin/main" in log.read_text()
    assert proc.returncode == 0, summary
    assert "warning  decision-length  .okf/decisions/0003-long.md" in summary
    assert "over the 700-word cap" in summary
    assert "0002-long.md" not in summary


def test_length_base_not_passed_on_a_push(tmp_path: Path) -> None:
    """A push has no base branch: kmctl check runs without --base, and a committed record is not new."""
    repo = _length_branch(tmp_path)
    bin_dir, log = _recording_bin(tmp_path)
    env = {k: "" for k in ("GITHUB_BASE_REF", "GITHUB_EVENT_PATH")}
    env["GITHUB_EVENT_NAME"] = "push"

    proc, summary = _run(repo, bin_dir, tmp_path, env)

    assert "--base" not in log.read_text()
    assert proc.returncode == 0, summary
    assert "decision-length" not in summary


def test_length_base_passed_with_drafts_pass_when_the_base_cannot_be_read(
    tmp_path: Path,
) -> None:
    """With drafts: pass and a base git cannot read, the script still passes --base, so kmctl refuses with the fix."""
    repo = _length_branch(tmp_path)
    bin_dir, log = _recording_bin(tmp_path)
    env = _ready_env(tmp_path, base="nope") | {"KMCTL_DRAFTS": "pass"}

    proc, summary = _run(repo, bin_dir, tmp_path, env)

    assert "--base origin/nope" in log.read_text()
    assert proc.returncode == 2
    assert "kmctl check: refused" in summary and "origin/nope" in summary
