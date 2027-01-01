"""The release workflows: a hand-run version pull request, then a tag and a GitHub Release (ADR 0012)."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

from scripts.release import (
    APM_DOC,
    APM_FILES,
    COPIER,
    DOC_FILES,
    HERMES_MANIFEST,
    HOOKS,
    KMAUDIT_CLAUDE,
    KMAUDIT_DOCS,
    KMAUDIT_MANIFEST,
    KMAUDIT_README,
    MANIFEST,
    OLD_MANIFEST,
    SHIM,
    set_version,
)

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"
RELEASE = WORKFLOWS / "release.yml"
RELEASE_TAG = WORKFLOWS / "release-tag.yml"
KNOWLEDGE_AUDIT = WORKFLOWS / "knowledge-audit.yml"
AUDIT_PENDING = WORKFLOWS / "knowledge-audit-pending.yml"
OPENVIKING_SYNC = WORKFLOWS / "openviking-sync.yaml"
ACTION = ROOT / "action.yml"
CI = WORKFLOWS / "ci.yml"
PROMPTS = ROOT / ".github" / "prompts"
# The job in each workflow that may write; every other job reads only.
WRITERS = {RELEASE: {"bump"}, RELEASE_TAG: {"tag"}}
# Each package builds from packages/<package> (ADR 0044); --package picks its pyproject.
CHECK_WHEEL = 'uv run scripts/check_wheel.py --package "$PACKAGE" dist/*.whl'
SMOKE_WHEEL = (
    'uv run scripts/smoke_wheel.py --package "$PACKAGE" dist/*.whl --version "$VERSION"'
)


def _load(path: Path) -> dict[Any, Any]:
    """Parse a workflow; PyYAML reads the ``on:`` key as True, so put it back under ``on``."""
    data: dict[Any, Any] = yaml.safe_load(path.read_text())
    data["on"] = data.pop(True)
    return data


def _steps(path: Path, job: str) -> list[dict[str, Any]]:
    """The steps of ``job`` in the workflow at ``path``."""
    steps: list[dict[str, Any]] = _load(path)["jobs"][job]["steps"]
    return steps


def _index(steps: list[dict[str, Any]], needle: str) -> int:
    """The index of the first step whose ``run`` holds ``needle``."""
    for i, step in enumerate(steps):
        if needle in step.get("run", ""):
            return i
    raise AssertionError(f"no step runs {needle!r}")


def _runs(path: Path, job: str) -> str:
    """Every ``run`` script of ``job``, joined."""
    return "\n".join(step.get("run", "") for step in _steps(path, job))


def test_release_starts_by_hand_with_its_inputs() -> None:
    """release.yml runs only on workflow_dispatch, with package, increment, pre-release, version, dry run."""
    on = _load(RELEASE)["on"]

    assert list(on) == ["workflow_dispatch"]
    inputs = on["workflow_dispatch"]["inputs"]
    assert list(inputs) == ["package", "increment", "prerelease", "version", "dry_run"]
    assert inputs["increment"]["type"] == "choice"
    assert inputs["increment"]["options"] == ["PATCH", "MINOR", "MAJOR", "PRE", "FINAL"]
    assert inputs["increment"]["default"] == "PATCH"
    assert inputs["prerelease"]["options"] == ["none", "a", "b", "rc"]
    assert inputs["prerelease"]["default"] == "none"
    assert inputs["version"]["type"] == "string"
    assert inputs["version"]["required"] is False
    assert inputs["dry_run"]["type"] == "boolean"
    assert inputs["dry_run"]["default"] is True


def test_release_resolves_and_refuses() -> None:
    """The version comes from the script; a real run off main and an existing tag refuse."""
    steps = _steps(RELEASE, "resolve")
    runs = _runs(RELEASE, "resolve")

    assert "uv run scripts/next_release_version.py" in runs
    off_main = [
        s
        for s in steps
        if "!inputs.dry_run" in s.get("if", "")
        and "github.ref != 'refs/heads/main'" in s.get("if", "")
    ]
    assert len(off_main) == 1
    assert "exit 1" in off_main[0]["run"]
    tag = steps[
        _index(steps, 'git ls-remote --exit-code --tags origin "refs/tags/$TAG"')
    ]
    assert "already exists" in tag["run"]
    assert "exit 1" in tag["run"]


def test_release_runs_the_lint_and_the_tests() -> None:
    """The hooks (ruff among them), kmctl check and the tests run as their own steps, since the version PR starts no workflow."""
    steps = _steps(RELEASE, "test")
    runs = [s.get("run", "").strip() for s in steps]

    assert "uvx prek@0.5.5 run --all-files" in runs
    assert {"uses": "./"} in steps
    assert "uv run pytest" in runs


def test_release_builds_and_checks_at_the_release_version() -> None:
    """The build job sets the version, builds, runs twine check and the two wheel scripts."""
    steps = _steps(RELEASE, "build")

    order = [
        _index(steps, 'uv run scripts/release.py --package "$PACKAGE" set "$VERSION"'),
        _index(steps, 'uv build --package "$PACKAGE" -o dist'),
        _index(steps, "uvx twine check dist/*"),
        _index(steps, CHECK_WHEEL),
        _index(steps, SMOKE_WHEEL),
    ]
    assert order == sorted(order)
    assert '*-"$VERSION"-*.whl | *-"$VERSION".tar.gz' in _runs(RELEASE, "build")


def test_release_bump_stages_copier_yml() -> None:
    """The bump step stages copier.yml, so the version pull request carries kmctl_ref's new default."""
    adds = [
        line.split()[2:]
        for line in _runs(RELEASE, "bump").splitlines()
        if line.strip().startswith("git add")
    ]

    assert COPIER.as_posix() in {path for add in adds for path in add}


def test_release_bump_reinstalls_kmctl_after_set() -> None:
    """For kmctl, the bump reruns apm install after set, so .mcp.json and the lock follow the new version."""
    runs = _runs(RELEASE, "bump")
    set_at = runs.index('uv run scripts/release.py --package "$PACKAGE" set "$VERSION"')
    # --no-frozen: under CI=true apm installs --frozen and refuses the bump.
    install_at = runs.index("uvx --from apm-cli==0.39.3 apm install --no-frozen")
    lock = yaml.safe_load((ROOT / "apm.lock.yaml").read_text())

    assert set_at < install_at < runs.index("git add")
    assert '[ "$PACKAGE" = kmctl ]' in runs[set_at:install_at]
    assert lock["apm_version"] == "0.39.3"


def test_release_bump_lets_apm_rewrite_the_deployed_hook() -> None:
    """Before reinstalling, the bump deletes .claude/hooks/claude, which APM 0.39.3 otherwise keeps as a possible local edit, and stages the copies it writes."""
    runs = _runs(RELEASE, "bump")

    assert runs.index("rm -rf .claude/hooks/claude") < runs.index(
        "apm install --no-frozen"
    )
    adds = " ".join(
        line for line in runs.splitlines() if line.strip().startswith("git add")
    )
    for path in (
        ".claude/hooks/claude/kmctl-briefing.sh",
        ".claude/hooks/claude/apm.yml",
    ):
        assert path in adds, path


def test_release_bump_opens_the_version_pull_request() -> None:
    """A real run commits ``release.py set`` on release/TAG, staging every file it wrote."""
    job = _load(RELEASE)["jobs"]["bump"]
    runs = _runs(RELEASE, "bump")

    assert job["if"] == "${{ !inputs.dry_run }}"
    assert set(job["needs"]) == {"resolve", "test", "build", "notes"}
    assert 'BRANCH="release/$TAG"' in runs
    assert 'uv run scripts/release.py --package "$PACKAGE" set "$VERSION"' in runs
    adds = [
        line.split()[2:]
        for line in runs.splitlines()
        if line.strip().startswith("git add")
    ]
    staged = {path for add in adds for path in add}
    written = {
        MANIFEST,
        *APM_FILES,
        *DOC_FILES,
        SHIM,
        APM_DOC,
        COPIER,
        HOOKS,
        KMAUDIT_MANIFEST,
        KMAUDIT_CLAUDE,
        KMAUDIT_README,
        KMAUDIT_DOCS,
    }
    assert {p.as_posix() for p in written} <= staged
    assert {".mcp.json", "apm.lock.yaml"} <= staged
    assert not [p for p in staged if p.startswith("apm/") or p.endswith("/VERSION")]
    assert "gh pr create --base main" in runs
    assert "Allow GitHub Actions to create and approve pull requests" in runs
    assert 'git push origin --delete "$BRANCH"' in runs


def test_release_bump_stages_every_file_set_writes_for_kmctl(tmp_path: Path) -> None:
    """The kmctl ``git add`` line names every file ``release.py set`` changes, or the bump refuses its own tree."""
    tracked = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.split("\0")
    before = {}
    for rel in filter(None, tracked):
        if (ROOT / rel).is_file() and not (ROOT / rel).is_symlink():
            (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, tmp_path / rel)
            before[rel] = (ROOT / rel).read_bytes()

    set_version(tmp_path, "9.9.9")

    after = {
        p.relative_to(tmp_path).as_posix(): p.read_bytes()
        for p in tmp_path.rglob("*")
        if p.is_file()
    }
    changed = {rel for rel, data in after.items() if before.get(rel) != data}
    [staged] = [
        set(line.split()[2:])
        for line in _runs(RELEASE, "bump").splitlines()
        if line.strip().startswith("git add apm.yml ")
    ]
    assert HERMES_MANIFEST.as_posix() in changed
    assert changed <= staged


def test_release_tag_runs_on_a_version_source_change_on_main() -> None:
    """release-tag.yml runs on a push to main touching either package's apm.yml, and nothing else."""
    on = _load(RELEASE_TAG)["on"]

    assert on == {
        "push": {
            "branches": ["main"],
            "paths": [MANIFEST.as_posix(), KMAUDIT_MANIFEST.as_posix()],
        }
    }
    assert on["push"]["paths"] == [
        "packages/kmctl/apm/apm.yml",
        "packages/kmaudit/apm/apm.yml",
    ]


@pytest.mark.parametrize("path", [RELEASE, RELEASE_TAG], ids=lambda p: p.name)
def test_release_workflows_name_no_old_version_source_as_current(path: Path) -> None:
    """Neither workflow stages, triggers on or describes apm/apm.yml or packages/kmaudit/VERSION as a version source.

    release-tag's one mention of apm/apm.yml is the comment on the before read,
    which falls back to it on a commit from before the move.
    """
    text = path.read_text()
    old = re.compile(r"(?<![\w/])apm/apm\.yml")
    mentions = [line.strip() for line in text.splitlines() if old.search(line)]

    assert "packages/kmaudit/VERSION" not in text
    assert "kmaudit/VERSION" not in text
    if path == RELEASE:
        assert mentions == []
    else:
        assert mentions == [
            "# the version source alone (for kmctl, apm/apm.yml on a commit from"
        ]


def test_release_tag_builds_before_it_tags_and_publishes_the_release() -> None:
    """Build and check, then the annotated tag, then a Release with wheel, sdist and SHA256SUMS."""
    steps = _steps(RELEASE_TAG, "tag")
    runs = _runs(RELEASE_TAG, "tag")

    order = [
        _index(steps, "uv run scripts/release.py compare"),
        _index(steps, 'uv build --package "$PACKAGE" -o dist'),
        _index(steps, 'git tag -a "$TAG"'),
        _index(steps, 'gh release create "$TAG"'),
    ]
    assert order == sorted(order)
    build = steps[order[1]]["run"]
    for needle in (
        "uvx twine check dist/*",
        CHECK_WHEEL,
        SMOKE_WHEEL,
        "sha256sum ./* > SHA256SUMS",
    ):
        assert needle in build
    assert "dist/*" in steps[order[3]]["run"]
    assert "uv run scripts/release.py is-prerelease" in runs
    assert "--prerelease" in runs


def _before_read() -> str:
    """The line of release-tag.yml's plan step that reads the before commit's version."""
    [line] = [
        line.strip()
        for line in _runs(RELEASE_TAG, "tag").splitlines()
        if line.strip().startswith("OLD=")
    ]
    return line


def test_release_tag_reads_the_before_version_from_the_manifest_alone() -> None:
    """The before read uses ``release.py manifest``, not ``current``, which refuses differing copies."""
    line = _before_read()

    assert 'scripts/release.py --repo "$RUNNER_TEMP/before" manifest' in line
    assert '--package "$PACKAGE"' in line
    assert " current" not in line


def test_release_tag_reports_lowered_when_the_before_root_apm_yml_differs(
    tmp_path: Path,
) -> None:
    """A before commit at 0.3.0 whose root apm.yml says 0.2.9 still makes 0.2.0 lowered.

    The plan step's before read runs in bash against such a folder, with the
    test's Python in place of ``uv run``, and its OLD goes to ``compare``.
    """
    before = tmp_path / "before"
    (before / MANIFEST).parent.mkdir(parents=True)
    (before / MANIFEST).write_text("name: kmctl\nversion: 0.3.0\n")
    (before / "apm.yml").write_text("name: kmctl\nversion: 0.2.9\n")
    script = _before_read().replace("uv run ", f"{sys.executable} ")

    res = subprocess.run(
        ["bash", "-c", f'set -euo pipefail\n{script}\nprintf %s "$OLD"'],
        cwd=ROOT,
        env={"RUNNER_TEMP": str(tmp_path), "PACKAGE": "kmctl", "PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
        check=False,
    )
    verdict = subprocess.run(
        [sys.executable, "scripts/release.py", "compare", res.stdout, "0.2.0"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert res.returncode == 0, res.stderr
    assert res.stdout == "0.3.0"
    assert verdict.stdout == "lowered\n"


def test_release_tag_reads_apm_yml_on_a_before_commit_from_before_the_move(
    tmp_path: Path,
) -> None:
    """A before commit with only apm/apm.yml at 0.12.2 gives OLD 0.12.2, so 0.13.0 is raised.

    The first release after ADR 0045 compares against such a commit.
    """
    before = tmp_path / "before"
    (before / OLD_MANIFEST).parent.mkdir(parents=True)
    (before / OLD_MANIFEST).write_text("name: kmctl\nversion: 0.12.2\n")
    script = _before_read().replace("uv run ", f"{sys.executable} ")

    res = subprocess.run(
        ["bash", "-c", f'set -euo pipefail\n{script}\nprintf %s "$OLD"'],
        cwd=ROOT,
        env={"RUNNER_TEMP": str(tmp_path), "PACKAGE": "kmctl", "PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
        check=False,
    )
    verdict = subprocess.run(
        [sys.executable, "scripts/release.py", "compare", res.stdout, "0.13.0"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert res.returncode == 0, res.stderr
    assert res.stdout == "0.12.2"
    assert verdict.stdout == "raised\n"


@pytest.mark.parametrize("path", [RELEASE, RELEASE_TAG], ids=lambda p: p.name)
def test_no_workflow_publishes_to_pypi(path: Path) -> None:
    """GitHub Releases only: no upload to PyPI and no publish action."""
    text = path.read_text().lower()

    for needle in (
        "twine upload",
        "uv publish",
        "pypa/gh-action-pypi-publish",
        "pypi.org",
    ):
        assert needle not in text
    # PyPI trusted publishing needs an OIDC token; only release.yml's notes
    # job holds one, to join the lab tailnet for Hermes.
    holders = {
        name
        for name, job in _load(path)["jobs"].items()
        if "id-token" in (job.get("permissions") or {})
    }
    assert holders <= ({"notes"} if path == RELEASE else set())
    assert "id-token" not in str(_load(path).get("permissions", {}))


@pytest.mark.parametrize(
    "path",
    [RELEASE, RELEASE_TAG, KNOWLEDGE_AUDIT, ACTION, OPENVIKING_SYNC],
    ids=lambda p: p.name,
)
def test_every_action_is_pinned_by_commit_sha(path: Path) -> None:
    """Each ``uses:`` names a 40-character commit SHA with its version, or for an untagged action its branch and date, as a comment.

    ``uses: ./``, this repository's own action from the checkout, needs no pin.
    """
    # A uses: key, not a word that ends in it, such as statuses:.
    lines = [
        line
        for line in path.read_text().splitlines()
        if re.match(r"\s*-?\s*uses:", line) and line.split("uses:")[1].strip() != "./"
    ]

    assert lines
    for line in lines:
        assert re.search(
            r"uses: [\w.-]+/[\w./-]+@[0-9a-f]{40} "
            r"# (v\d+\.\d+\.\d+|main, \d{4}-\d{2}-\d{2})$",
            line,
        ), line


@pytest.mark.parametrize("path", [RELEASE, RELEASE_TAG], ids=lambda p: p.name)
def test_only_the_writing_job_asks_for_write(path: Path) -> None:
    """The top level reads only; write permissions sit on the one job that writes.

    ``id-token: write`` only lets a job ask for an OIDC token, as release.yml's
    notes job does to join the lab tailnet, so it does not make a writer.
    """
    data = _load(path)

    assert data["permissions"] == {"contents": "read"}
    writers = {
        name
        for name, job in data["jobs"].items()
        if any(
            level == "write" and scope != "id-token"
            for scope, level in (job.get("permissions") or {}).items()
        )
    }
    assert writers == WRITERS[path]


def test_ci_starter_job_bootstraps_a_generated_project() -> None:
    """ci.yml's starter job installs uv and just and runs the starter's integration test."""
    steps = _steps(CI, "starter")

    assert any(s.get("uses", "").startswith("astral-sh/setup-uv@") for s in steps)
    assert "uv tool install rust-just==" in _runs(CI, "starter")
    runs = [s.get("run") for s in steps]
    assert "uv run pytest packages/kmctl/tests/test_starter.py -m integration" in runs
    assert (ROOT / "packages" / "kmctl" / "tests" / "test_starter.py").is_file()


def test_ci_starter_job_runs_the_real_range_check_on_full_history() -> None:
    """ci.yml's starter job checks out the whole history and runs the real v2.1.0 range test, which a shallow clone cannot."""
    steps = _steps(CI, "starter")
    checkout = next(
        s for s in steps if s.get("uses", "").startswith("actions/checkout@")
    )

    assert checkout.get("with", {}).get("fetch-depth") == 0
    assert steps[-1]["run"] == (
        "uv run pytest tests/scripts/test_release.py -m integration -k real_v2_1_0"
    )


def _installs_just_before(path: Path, job: str, pytest_step: int) -> bool:
    """Whether ``job`` in ``path`` installs just with uv in a step before step ``pytest_step``."""
    steps = _steps(path, job)
    return any(
        "uv tool install rust-just==" in s.get("run", "") for s in steps[:pytest_step]
    )


def test_ci_kmctl_and_release_test_jobs_install_just() -> None:
    """The default tier runs the template's just recipes (packages/kmctl/tests/test_starter.py), so kmctl's CI job and the release test job install just first."""
    ci = _steps(CI, "kmctl")
    [ci_pytest] = [
        i for i, s in enumerate(ci) if "toiminnot/actions/pytest@" in s.get("uses", "")
    ]
    release = _steps(RELEASE, "test")
    [release_pytest] = [
        i for i, s in enumerate(release) if s.get("run") == "uv run pytest"
    ]

    assert _installs_just_before(CI, "kmctl", ci_pytest)
    assert _installs_just_before(RELEASE, "test", release_pytest)


def _setup_uv_steps(path: Path) -> list[dict[str, Any]]:
    """Every astral-sh/setup-uv step in the workflow at ``path``, across its jobs."""
    jobs = yaml.safe_load(path.read_text())["jobs"]
    return [
        step
        for job in jobs.values()
        for step in job.get("steps", [])
        if step.get("uses", "").startswith("astral-sh/setup-uv@")
    ]


@pytest.mark.parametrize("path", [RELEASE, RELEASE_TAG], ids=["release", "release-tag"])
def test_release_workflows_never_restore_the_uv_cache(path: Path) -> None:
    """A cache entry the audit agent could write on main must never reach a release build (ADR 0017)."""
    steps = _setup_uv_steps(path)

    assert steps
    assert all(s.get("with", {}).get("enable-cache") is False for s in steps), steps


def test_release_workflows_cache_record_names_the_reason() -> None:
    """ADR 0017 carries a dated Correction saying the release workflows run without the uv cache."""
    [adr] = (ROOT / ".okf" / "decisions").glob("0017-*.md")
    text = " ".join(adr.read_text().split())
    corrections = text.split("## Correction, ")[1:]

    assert any(
        "release.yml" in c and "release-tag.yml" in c and "cache" in c
        for c in corrections
    )


# The release flow per package (ADR 0012): release.yml takes a package, drafts
# its notes and commits them in the version pull request; release-tag.yml
# publishes that file for whichever package's version rose.

GIT = ["git", "-c", "user.email=o@e.com", "-c", "user.name=O"]


def _step(path: Path, job: str, name: str) -> dict[str, Any]:
    """The step of ``job`` named ``name``."""
    [step] = [s for s in _steps(path, job) if s.get("name") == name]
    return step


def _stub_bin(tmp_path: Path, gh: str = "") -> Path:
    """A folder with a ``uv`` that runs ``uv run scripts/X`` as this repo's script, and a ``gh``.

    ``gh`` records each argument on its own line in ``$RUNNER_TEMP/gh-args``,
    and copies ``--notes-file`` or ``--body-file`` to ``$RUNNER_TEMP/gh-file``.
    """
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "uv").write_text(
        f'#!/bin/sh\nshift\nf="$1"; shift\nexec {sys.executable} "{ROOT}/$f" "$@"\n'
    )
    (bin_ / "gh").write_text(
        "#!/bin/bash\n"
        'printf "%s\\n" "$@" > "$RUNNER_TEMP/gh-args"\n'
        "prev=''\n"
        'for a in "$@"; do\n'
        '  case "$prev" in --notes-file|--body-file) cp "$a" "$RUNNER_TEMP/gh-file" ;; esac\n'
        '  prev="$a"\n'
        "done\n" + gh
    )
    for f in bin_.iterdir():
        f.chmod(0o755)
    return bin_


def _bash(
    script: str, cwd: Path, env: dict[str, str]
) -> subprocess.CompletedProcess[str]:
    """Run a workflow step's script in bash, as GitHub's ``shell: bash`` does."""
    return subprocess.run(
        ["bash", "-e", "-c", script],
        cwd=cwd,
        # PYTHONDONTWRITEBYTECODE: macOS's /usr/bin/python3 caches bytecode under
        # $HOME/Library, which is the repository here, and a step that checks
        # for a clean tree would then see an untracked Library/.
        env={
            "PATH": "/usr/bin:/bin",
            "HOME": str(cwd),
            "PYTHONDONTWRITEBYTECODE": "1",
            **env,
        },
        capture_output=True,
        text=True,
        check=False,
    )


def _git_out(repo: Path, *args: str) -> str:
    return subprocess.run(
        [*GIT, "-C", str(repo), *args], capture_output=True, text=True, check=True
    ).stdout.strip()


def _change(repo: Path, subject: str, *paths: str) -> str:
    """Commit ``subject`` with a new line in each of ``paths``; return the commit."""
    for rel in paths:
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as fh:
            fh.write(f"{subject}\n")
        _git_out(repo, "add", rel)
    _git_out(repo, "commit", "-q", "-m", subject)
    return _git_out(repo, "rev-parse", "HEAD")


def test_release_package_input_picks_kmctl_or_kmaudit() -> None:
    """The first input is package, a choice of kmctl or kmaudit, kmctl by default."""
    inputs = _load(RELEASE)["on"]["workflow_dispatch"]["inputs"]

    assert next(iter(inputs)) == "package"
    assert inputs["package"]["type"] == "choice"
    assert inputs["package"]["options"] == ["kmctl", "kmaudit"]
    assert inputs["package"]["default"] == "kmctl"


def test_release_package_steps_read_the_input() -> None:
    """Every release.yml step that uses $PACKAGE gets it from the package input."""
    for job in ("resolve", "build", "notes", "bump"):
        for step in _steps(RELEASE, job):
            if "$PACKAGE" in step.get("run", ""):
                assert step["env"]["PACKAGE"] == "${{ inputs.package }}", step["name"]


def test_release_package_resolve_works_out_the_family_s_version_and_tag(
    tmp_path: Path,
) -> None:
    """Run in bash, resolve raises kmaudit's own newest tag and names a kmaudit-v tag."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git_out(repo, "init", "-q", "-b", "main")
    _change(repo, "start", "README.md")
    for tag in ("v0.5.0", "kmaudit-v0.1.0"):
        _git_out(repo, "tag", tag)
    steps = _steps(RELEASE, "resolve")
    work = _step(RELEASE, "resolve", "Work out the version")
    out = tmp_path / "output"

    res = _bash(
        work["run"],
        repo,
        {
            "PATH": f"{_stub_bin(tmp_path)}:/usr/bin:/bin",
            "PACKAGE": "kmaudit",
            "INCREMENT": "MINOR",
            "PRE": "none",
            "OVERRIDE": "",
            "GITHUB_OUTPUT": str(out),
        },
    )

    assert res.returncode == 0, res.stderr
    assert out.read_text().splitlines() == ["version=0.2.0", "tag=kmaudit-v0.2.0"]
    check = steps[
        _index(steps, 'git ls-remote --exit-code --tags origin "refs/tags/$TAG"')
    ]
    assert check["env"]["TAG"] == "${{ steps.next.outputs.tag }}"
    assert _load(RELEASE)["jobs"]["resolve"]["outputs"]["tag"] == (
        "${{ steps.next.outputs.tag }}"
    )


def test_release_package_build_builds_and_checks_the_chosen_package() -> None:
    """build sets the package's version, runs uv build --package and both wheel checks for it."""
    runs = _runs(RELEASE, "build")

    assert 'uv build --package "$PACKAGE" -o dist' in runs
    assert "uv build --package kmctl" not in runs
    assert CHECK_WHEEL in runs
    assert SMOKE_WHEEL in runs


def test_release_package_notes_job_drafts_in_dry_runs_and_uploads_the_file() -> None:
    """The notes job has no dry-run condition, drafts the file in a step of its own, shows it and uploads it."""
    job = _load(RELEASE)["jobs"]["notes"]
    steps = job["steps"]
    draft = _step(RELEASE, "notes", "Draft the notes")
    upload = [
        s for s in steps if s.get("uses", "").startswith("actions/upload-artifact@")
    ]

    assert "if" not in job
    assert job["needs"] == "resolve"
    assert job["outputs"]["sha"] == "${{ steps.draft.outputs.sha }}"
    assert draft["id"] == "draft"
    assert (
        'uv run scripts/release_notes.py --package "$PACKAGE" "$TAG" --ref HEAD'
        ' --out "$RUNNER_TEMP/release-notes/$TAG.md"' in draft["run"]
    )
    assert 'echo "sha=$(git rev-parse HEAD)" >> "$GITHUB_OUTPUT"' in draft["run"]
    assert "GITHUB_STEP_SUMMARY" not in draft["run"]
    assert draft["env"]["TAG"] == "${{ needs.resolve.outputs.tag }}"
    show = steps.index(_step(RELEASE, "notes", "Show the notes"))
    assert 'cat "$DIR/$TAG.md"' in steps[show]["run"]
    assert '>> "$GITHUB_STEP_SUMMARY"' in steps[show]["run"]
    assert len(upload) == 1
    assert steps.index(draft) < show < steps.index(upload[0])
    assert upload[0]["with"]["name"] == "release-notes"
    assert upload[0]["with"]["path"] == "${{ runner.temp }}/release-notes/"
    # It reads the whole history, so the family's previous tag is there.
    assert steps[0]["with"]["fetch-depth"] == 0


def test_release_package_bump_starts_from_the_drafted_commit_with_the_notes() -> None:
    """bump checks out the notes job's commit and downloads the notes before it commits."""
    job = _load(RELEASE)["jobs"]["bump"]
    steps = job["steps"]
    [checkout] = [s for s in steps if s.get("uses", "").startswith("actions/checkout@")]
    [download] = [
        s for s in steps if s.get("uses", "").startswith("actions/download-artifact@")
    ]
    commit = _step(
        RELEASE, "bump", "Commit the version and the notes, and open the pull request"
    )

    assert "notes" in job["needs"]
    assert checkout["with"]["ref"] == "${{ needs.notes.outputs.sha }}"
    assert download["with"] == {
        "name": "release-notes",
        "path": "${{ runner.temp }}/release-notes",
    }
    assert steps.index(checkout) < steps.index(download) < steps.index(commit)
    assert commit["env"]["DRAFTED"] == "${{ needs.notes.outputs.sha }}"
    assert commit["env"]["TAG"] == "${{ needs.resolve.outputs.tag }}"


def _run_bump(
    tmp_path: Path, notes: str, before: str | None = None, tested: str | None = None
) -> tuple[subprocess.CompletedProcess[str], Path, str, Path]:
    """Run bump's commit step in bash for kmaudit-v0.2.0 with ``notes`` (and a before-Hermes file).

    ``tested`` is the tree the check job reports; by default the tree the
    bump makes, so the step goes on to commit.

    Returns the result, the origin repository, the drafted commit and RUNNER_TEMP.
    """
    origin = tmp_path / "origin.git"
    _git_out(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    repo = tmp_path / "repo"
    repo.mkdir()
    _git_out(repo, "init", "-q", "-b", "main")
    for rel in (KMAUDIT_MANIFEST, KMAUDIT_CLAUDE, KMAUDIT_README, KMAUDIT_DOCS):
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_bytes((ROOT / rel).read_bytes())
    _git_out(repo, "add", ".")
    _git_out(repo, "commit", "-q", "-m", "start")
    _git_out(repo, "remote", "add", "origin", str(origin))
    _git_out(repo, "push", "-q", "origin", "main")
    drafted = _git_out(repo, "rev-parse", "HEAD")
    if tested is None:
        tested = _tree_after_set(tmp_path, repo)
    temp = tmp_path / "runner"
    (temp / "release-notes").mkdir(parents=True)
    (temp / "release-notes" / "kmaudit-v0.2.0.md").write_text(notes)
    if before is not None:
        (temp / "release-notes" / "kmaudit-v0.2.0.before-hermes.md").write_text(before)
    commit = _step(
        RELEASE, "bump", "Commit the version and the notes, and open the pull request"
    )

    res = _bash(
        commit["run"],
        repo,
        {
            "PATH": f"{_stub_bin(tmp_path)}:/usr/bin:/bin",
            "GH_TOKEN": "x",
            "PACKAGE": "kmaudit",
            "VERSION": "0.2.0",
            "TAG": "kmaudit-v0.2.0",
            "DRAFTED": drafted,
            "TESTED": tested,
            "RUNNER_TEMP": str(temp),
            "GITHUB_OUTPUT": str(temp / "output"),
            "GITHUB_STEP_SUMMARY": str(temp / "summary"),
        },
    )
    return res, origin, drafted, temp


def test_release_package_bump_commits_the_notes_and_makes_them_the_body(
    tmp_path: Path,
) -> None:
    """Run in bash for kmaudit, bump commits its apm.yml, the README and the notes file on the drafted commit.

    The commit carries a Drafted-From trailer, and the pull request body
    holds the notes file and the same trailer.
    """
    notes = "## What changed\n\n- kmaudit learns a trick. (`trick`)\n"

    res, origin, drafted, temp = _run_bump(tmp_path, notes)

    assert res.returncode == 0, res.stdout + res.stderr
    branch = "release/kmaudit-v0.2.0"
    assert _git_out(origin, "log", "-1", "--format=%P", branch) == drafted
    assert _git_out(origin, "log", "-1", "--format=%s", branch) == (
        "release: kmaudit-v0.2.0"
    )
    trailer = _git_out(
        origin, "log", "-1", "--format=%(trailers:key=Drafted-From,valueonly)", branch
    )
    assert trailer == drafted
    assert set(
        _git_out(origin, "diff", "--name-only", drafted, branch).splitlines()
    ) == {
        KMAUDIT_MANIFEST.as_posix(),
        KMAUDIT_CLAUDE.as_posix(),
        KMAUDIT_README.as_posix(),
        KMAUDIT_DOCS.as_posix(),
        ".github/release-notes/kmaudit-v0.2.0.md",
    }
    committed = _git_out(
        origin, "show", f"{branch}:.github/release-notes/kmaudit-v0.2.0.md"
    )
    assert committed + "\n" == notes
    head = _git_out(origin, "rev-parse", branch)
    assert (temp / "output").read_text() == f"sha={head}\n"
    args = (temp / "gh-args").read_text().splitlines()
    assert args[:2] == ["pr", "create"]
    assert "--body-file" in args
    body = (temp / "gh-file").read_text()
    assert notes in body
    assert f"Drafted-From: {drafted}" in body
    assert "Draft before Hermes" not in body


def test_release_tag_runs_once_per_package() -> None:
    """The tag job is a matrix over kmctl and kmaudit, each comparing its own version before and after."""
    job = _load(RELEASE_TAG)["jobs"]["tag"]
    plan = _step(RELEASE_TAG, "tag", "Decide whether this push releases")["run"]

    assert job["strategy"]["matrix"] == {"package": ["kmctl", "kmaudit"]}
    assert job["strategy"]["fail-fast"] is False
    assert job["env"] == {"PACKAGE": "${{ matrix.package }}"}
    assert 'uv run scripts/release.py current --package "$PACKAGE"' in plan
    assert 'uv run scripts/release.py compare "$OLD" "$VERSION"' in plan
    assert 'uv run scripts/release.py tag "$VERSION" --package "$PACKAGE"' in plan


def test_release_tag_kmaudit_before_its_version_file_releases_nothing(
    tmp_path: Path,
) -> None:
    """A before commit with no packages/kmaudit/apm/apm.yml gives an empty OLD, and 0.1.0.dev0 then skips."""
    (tmp_path / "before").mkdir()
    script = _before_read().replace("uv run ", f"{sys.executable} ")

    res = _bash(
        f'set -euo pipefail\n{script}\nprintf %s "$OLD"',
        ROOT,
        {"RUNNER_TEMP": str(tmp_path), "PACKAGE": "kmaudit"},
    )
    verdict = subprocess.run(
        [sys.executable, "scripts/release.py", "compare", res.stdout, "0.1.0.dev0"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert res.returncode == 0, res.stderr
    assert res.stdout == ""
    assert verdict.stdout == "skip\n"


REFUSE = "Refuse a release without its committed notes"
LATE = "Name commits that landed after the notes were drafted"
PUBLISH = "Publish the GitHub Release"


def test_release_tag_refuses_missing_notes_before_it_tags() -> None:
    """The notes check runs before the build, the tag and the publish, for both verdicts that publish."""
    steps = _steps(RELEASE_TAG, "tag")
    refuse = steps.index(_step(RELEASE_TAG, "tag", REFUSE))

    assert refuse < _index(steps, 'uv build --package "$PACKAGE" -o dist')
    assert refuse < _index(steps, 'git tag -a "$TAG"')
    assert steps[refuse]["if"] == steps[_index(steps, 'gh release create "$TAG"')]["if"]


@pytest.mark.parametrize(
    ("content", "code"),
    [(None, 1), ("", 1), ("  \n\n\t\n", 1), ("## What changed\n\n- A thing.\n", 0)],
    ids=["missing", "empty", "blank", "written"],
)
def test_release_tag_refuses_missing_or_blank_notes(
    tmp_path: Path, content: str | None, code: int
) -> None:
    """Run in bash, the notes check fails on a missing, empty or blank file, naming it, and passes a written one."""
    notes = tmp_path / ".github" / "release-notes" / "kmaudit-v0.2.0.md"
    if content is not None:
        notes.parent.mkdir(parents=True)
        notes.write_text(content)

    res = _bash(
        _step(RELEASE_TAG, "tag", REFUSE)["run"],
        tmp_path,
        {"TAG": "kmaudit-v0.2.0", "PACKAGE": "kmaudit"},
    )

    assert res.returncode == code, res.stdout + res.stderr
    if code:
        assert "::error::.github/release-notes/kmaudit-v0.2.0.md" in res.stdout


@pytest.mark.parametrize(
    ("package", "version", "latest"),
    [
        ("kmctl", "0.3.0", ["--latest"]),
        ("kmaudit", "0.2.0", ["--latest=false"]),
        ("kmctl", "0.3.0rc1", ["--prerelease", "--latest=false"]),
    ],
)
def test_release_tag_publishes_the_committed_notes_latest_only_for_kmctl(
    tmp_path: Path, package: str, version: str, latest: list[str]
) -> None:
    """Run in bash, the publish step passes the committed notes file, byte for byte, and --latest only for a kmctl release."""
    tag = f"{'v' if package == 'kmctl' else 'kmaudit-v'}{version}"
    notes = tmp_path / ".github" / "release-notes" / f"{tag}.md"
    notes.parent.mkdir(parents=True)
    notes.write_bytes(b"## What changed\n\n- Reviewed by hand. \n")
    reviewed = notes.read_bytes()
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "a.whl").write_text("x")
    temp = tmp_path / "runner"
    temp.mkdir()

    res = _bash(
        _step(RELEASE_TAG, "tag", PUBLISH)["run"],
        tmp_path,
        {
            "PATH": f"{_stub_bin(tmp_path)}:/usr/bin:/bin",
            "PACKAGE": package,
            "VERSION": version,
            "TAG": tag,
            "GH_TOKEN": "x",
            "RUNNER_TEMP": str(temp),
            "GITHUB_STEP_SUMMARY": str(temp / "summary"),
        },
    )

    assert res.returncode == 0, res.stdout + res.stderr
    args = (temp / "gh-args").read_text().splitlines()
    assert args[:3] == ["release", "create", tag]
    assert args[args.index("--notes-file") + 1] == f".github/release-notes/{tag}.md"
    assert (temp / "gh-file").read_bytes() == reviewed
    assert [a for a in args if a.startswith(("--latest", "--prerelease"))] == latest


def test_release_tag_never_writes_its_own_notes() -> None:
    """release-tag.yml neither runs release_notes.py nor asks GitHub to generate notes."""
    text = RELEASE_TAG.read_text()

    assert "release_notes.py" not in text
    assert "--generate-notes" not in text


@pytest.fixture
def released(tmp_path: Path) -> dict[str, Any]:
    """A repo where the notes were drafted, then kmctl, kmaudit and loop commits landed on main.

    Returns the repo, the drafted commit and the release branch, whose one
    commit carries the notes file and the Drafted-From trailer.
    """
    repo = tmp_path / "repo"
    repo.mkdir()
    _git_out(repo, "init", "-q", "-b", "main")
    _change(repo, "Start", "README.md", "packages/kmaudit/apm/apm.yml")
    drafted = _git_out(repo, "rev-parse", "HEAD")
    _git_out(repo, "switch", "-q", "-c", "release/kmaudit-v0.2.0")
    notes = repo / ".github" / "release-notes" / "kmaudit-v0.2.0.md"
    notes.parent.mkdir(parents=True)
    notes.write_text("## What changed\n\n- Reviewed.\n")
    (repo / "packages" / "kmaudit" / "apm" / "apm.yml").write_text("version: 0.2.0\n")
    _git_out(repo, "add", ".")
    _git_out(
        repo,
        "commit",
        "-q",
        "-m",
        "release: kmaudit-v0.2.0",
        "-m",
        f"Drafted-From: {drafted}",
    )
    _git_out(repo, "switch", "-q", "main")
    return {"repo": repo, "drafted": drafted, "notes": notes}


def _land_late_commits(repo: Path) -> None:
    _change(repo, "Late kmctl fix", "docs/a.md")
    _change(repo, "Late kmaudit fix", "packages/kmaudit/a.py")
    _change(repo, "loop: stamp", ".loop/a.json")


def _merge_release(repo: Path, squash: bool, trailer: bool = True) -> None:
    """Land release/kmaudit-v0.2.0 on main as a merge commit or a squash merge, without the Drafted-From trailer when ``trailer`` is false."""
    if not squash:
        if not trailer:
            # The release commit as the bump job would write it without the
            # trailer, such as one made by hand.
            _git_out(repo, "switch", "-q", "release/kmaudit-v0.2.0")
            message = _git_out(repo, "log", "-1", "--format=%B")
            _git_out(
                repo, "commit", "-q", "--amend", "-m", message.split("Drafted-From")[0]
            )
            _git_out(repo, "switch", "-q", "main")
        _git_out(
            repo,
            "merge",
            "-q",
            "--no-ff",
            "-m",
            "Merge pull request #3",
            "release/kmaudit-v0.2.0",
        )
        return
    message = _git_out(repo, "log", "-1", "--format=%B", "release/kmaudit-v0.2.0")
    if not trailer:
        message = message.split("Drafted-From")[0]
    _git_out(repo, "merge", "-q", "--squash", "release/kmaudit-v0.2.0")
    _git_out(repo, "commit", "-q", "-m", f"release: kmaudit-v0.2.0 (#3)\n\n* {message}")


def _late(
    repo: Path, tmp_path: Path, package: str
) -> tuple[subprocess.CompletedProcess[str], str]:
    """Run the late-commits step for ``package`` on HEAD; return the result and the step summary.

    The step runs from the checkout's root, so the repo gets this tree's
    scripts/release_paths.py, untracked and excluded, which the step asks who owns a path.
    """
    (repo / "scripts").mkdir(exist_ok=True)
    (repo / "scripts" / "release_paths.py").write_text(
        (ROOT / "scripts" / "release_paths.py").read_text()
    )
    with (repo / ".git" / "info" / "exclude").open("a") as fh:
        fh.write("/scripts/release_paths.py\n")
    summary = tmp_path / f"summary-{package}"
    summary.write_text("")
    res = _bash(
        _step(RELEASE_TAG, "tag", LATE)["run"],
        repo,
        {
            "PACKAGE": package,
            "TAG": "kmaudit-v0.2.0",
            "GITHUB_SHA": _git_out(repo, "rev-parse", "HEAD"),
            "GITHUB_STEP_SUMMARY": str(summary),
        },
    )
    return res, summary.read_text()


@pytest.mark.parametrize("squash", [False, True], ids=["merge", "squash"])
@pytest.mark.parametrize(
    ("package", "named", "unnamed"),
    [
        ("kmaudit", "Late kmaudit fix", "Late kmctl fix"),
        ("kmctl", "Late kmctl fix", "Late kmaudit fix"),
    ],
)
def test_release_tag_names_the_package_s_late_commits(
    released: dict[str, Any],
    tmp_path: Path,
    squash: bool,
    package: str,
    named: str,
    unnamed: str,
) -> None:
    """Run in bash, the step finds the drafted commit and warns, naming only the package's later commits.

    The reviewed notes file stays byte for byte as committed.
    """
    repo: Path = released["repo"]
    _land_late_commits(repo)
    _merge_release(repo, squash)
    reviewed = released["notes"].read_bytes()

    res, summary = _late(repo, tmp_path, package)

    assert res.returncode == 0, res.stdout + res.stderr
    [warning] = [ln for ln in res.stdout.splitlines() if ln.startswith("::warning::")]
    assert named in warning
    assert unnamed not in warning
    assert "loop: stamp" not in warning
    assert released["drafted"] in warning
    assert "## Commits missing from the kmaudit-v0.2.0 notes" in summary
    assert named in summary and unnamed not in summary
    assert released["notes"].read_bytes() == reviewed
    assert _git_out(repo, "status", "--porcelain") == ""


@pytest.mark.parametrize("squash", [False, True], ids=["merge", "squash"])
def test_release_tag_stays_quiet_without_late_commits(
    released: dict[str, Any], tmp_path: Path, squash: bool
) -> None:
    """With nothing landed after the draft, the step writes no warning and no summary section."""
    repo: Path = released["repo"]
    _merge_release(repo, squash)

    res, summary = _late(repo, tmp_path, "kmaudit")

    assert res.returncode == 0, res.stdout + res.stderr
    assert "::warning::" not in res.stdout
    assert summary == ""


def test_release_tag_warns_when_it_cannot_find_the_drafted_commit(
    released: dict[str, Any], tmp_path: Path
) -> None:
    """A squash merge that lost the trailer warns that late commits were not checked, and does not fail."""
    repo: Path = released["repo"]
    _land_late_commits(repo)
    _merge_release(repo, squash=True, trailer=False)

    res, _ = _late(repo, tmp_path, "kmaudit")

    assert res.returncode == 0, res.stdout + res.stderr
    assert "::warning::Could not find the commit" in res.stdout


# Hermes rewrites the drafted notes for users; scripts/hermes_release_notes.py
# keeps the rewrite only when it passes its checks, else the draft (ADR 0035).

HERMES_ACTION = (
    "JasperHG90/toiminnot/actions/hermes@551e8a6cbb23aba74045fa3578bf4c14ffb92893"
)
# Every Hermes toolset: an empty enabled_toolsets is dropped by the runner and
# loads the defaults, so each one is disabled by name.
TOOLSETS = {
    "browser",
    "clarify",
    "code_execution",
    "delegation",
    "file",
    "memory",
    "project",
    "session_search",
    "skills",
    "terminal",
    "todo",
    "tts",
    "web",
    "vision",
}
HERMES_DRAFT = (
    "## What changed\n\n- Add kmaudit mcp. (`kmaudit-mcp`)\n\n"
    "## Other changes\n\nNone.\n\n## Install\n\nFirst release.\n"
)
HERMES_REWRITE = HERMES_DRAFT.replace(
    "Add kmaudit mcp.", "Drive the audit from any MCP harness."
)
BEFORE = "kmaudit-v0.2.0.before-hermes.md"


def test_release_notes_job_joins_the_tailnet_before_hermes() -> None:
    """The notes job reaches agentgateway as the audit does: lab Environment, OIDC, lab-auth, before Hermes, which holds no OIDC or Vault token (ADR 0089)."""
    job = _load(RELEASE)["jobs"]["notes"]
    names = [s.get("name") for s in job["steps"]]
    join = _step(RELEASE, "notes", "Join the lab tailnet")
    audit = _step(WORKFLOWS / "knowledge-audit.yml", "audit", "Join the lab tailnet")

    assert job["environment"] == "lab"
    assert job["permissions"] == {"contents": "read", "id-token": "write"}
    assert join["uses"] == audit["uses"]
    assert names.index("Join the lab tailnet") < names.index(
        "Rewrite the notes with Hermes"
    )
    hermes = _step(RELEASE, "notes", "Rewrite the notes with Hermes")
    assert hermes["env"] == {
        "ACTIONS_ID_TOKEN_REQUEST_TOKEN": "",
        "ACTIONS_ID_TOKEN_REQUEST_URL": "",
        "VAULT_TOKEN": "",
    }, "the Hermes action may not ask for an OIDC token or use Vault's (ADR 0089)"


def test_hermes_release_step_is_pinned_with_every_tool_off() -> None:
    """The notes job's Hermes step: pinned action, key, model, prompt, no tools, 3 turns, may fail, times out."""
    hermes = _step(RELEASE, "notes", "Rewrite the notes with Hermes")
    w = hermes["with"]

    assert hermes["id"] == "hermes"
    assert hermes["uses"] == HERMES_ACTION
    assert w["api_key"] == "${{ steps.gateway.outputs.token }}"
    assert w["base_url"] == "https://agentgateway.lab.orangecluster.nl/v1"
    assert w["model"] == "ollama/deepseek-v4.1-flash"
    assert w["system_prompt_file"] == ".github/prompts/release-notes-system.md"
    assert (ROOT / w["system_prompt_file"]).is_file()
    assert set(w["disabled_toolsets"].split(",")) == TOOLSETS
    assert not w.get("enabled_toolsets")
    assert "skills_dir" not in w
    assert w["max_iterations"] == "3"
    assert w["user_message"] == (
        "@${{ runner.temp }}/release-notes/${{ needs.resolve.outputs.tag }}.md"
    )
    assert hermes["continue-on-error"] is True
    assert 0 < hermes["timeout-minutes"] <= 15


def test_hermes_release_step_sits_between_the_draft_and_the_upload() -> None:
    """Draft, Hermes, the check, the summary, then the upload, in that order."""
    steps = _steps(RELEASE, "notes")
    order = [
        steps.index(_step(RELEASE, "notes", name))
        for name in (
            "Draft the notes",
            "Rewrite the notes with Hermes",
            "Check the rewrite",
            "Show the notes",
        )
    ]
    [upload] = [
        i
        for i, s in enumerate(steps)
        if s.get("uses", "").startswith("actions/upload-artifact@")
    ]

    assert order == sorted(order)
    assert order[-1] < upload


def test_hermes_release_prompt_rewrites_only_what_changed() -> None:
    """The prompt keeps references, other sections, and never says work was deferred."""
    text = (PROMPTS / "release-notes-system.md").read_text()

    assert "## What changed" in text
    assert "## Other changes" in text
    assert "postponed, deferred or planned" in text
    assert "@hermes" not in text.lower()


def test_hermes_release_runs_never_expand_an_expression() -> None:
    """Step outputs, the tag and commit-derived values reach release.yml's scripts through env only."""
    for job in _load(RELEASE)["jobs"]:
        assert "${{" not in _runs(RELEASE, job), job


def _check_rewrite(tmp_path: Path, response: str | None) -> Path:
    """Run the Check the rewrite step in bash on HERMES_DRAFT; return the release-notes folder."""
    temp = tmp_path / "runner"
    notes = temp / "release-notes"
    notes.mkdir(parents=True)
    (notes / "kmaudit-v0.2.0.md").write_text(HERMES_DRAFT)
    resp = ""
    if response is not None:
        (tmp_path / "response.md").write_text(response)
        resp = str(tmp_path / "response.md")
    step = _step(RELEASE, "notes", "Check the rewrite")

    res = _bash(
        step["run"],
        ROOT,
        {
            "PATH": f"{_stub_bin(tmp_path)}:/usr/bin:/bin",
            "TAG": "kmaudit-v0.2.0",
            "RESPONSE_FILE": resp,
            "RUNNER_TEMP": str(temp),
        },
    )

    assert res.returncode == 0, res.stdout + res.stderr
    assert step["env"]["RESPONSE_FILE"] == "${{ steps.hermes.outputs.response_file }}"
    assert step["env"]["TAG"] == "${{ needs.resolve.outputs.tag }}"
    return notes


def test_hermes_release_notes_file_is_the_cleaning_script_s_output(
    tmp_path: Path,
) -> None:
    """A passing rewrite becomes TAG.md, with the draft's What changed in the before-Hermes file."""
    notes = _check_rewrite(tmp_path, HERMES_REWRITE)

    assert (notes / "kmaudit-v0.2.0.md").read_text() == HERMES_REWRITE
    before = (notes / BEFORE).read_text()
    assert "Draft before Hermes" in before
    assert "- Add kmaudit mcp. (`kmaudit-mcp`)" in before


@pytest.mark.parametrize(
    "response",
    [None, "", HERMES_REWRITE.replace("(`kmaudit-mcp`)", "(`other`)")],
    ids=["no-response", "empty", "rejected"],
)
def test_hermes_release_failure_keeps_the_draft(
    tmp_path: Path, response: str | None
) -> None:
    """No response, an empty one or a rejected rewrite leaves the draft as TAG.md and no before file."""
    notes = _check_rewrite(tmp_path, response)

    assert (notes / "kmaudit-v0.2.0.md").read_text() == HERMES_DRAFT
    assert not (notes / BEFORE).exists()


@pytest.mark.parametrize("kept", [True, False], ids=["hermes", "draft"])
def test_hermes_release_summary_names_the_source_and_the_draft(
    tmp_path: Path, kept: bool
) -> None:
    """The summary says which source won and, when Hermes won, shows the draft before Hermes."""
    notes = _check_rewrite(tmp_path, HERMES_REWRITE if kept else None)
    summary = tmp_path / "summary"
    step = _step(RELEASE, "notes", "Show the notes")

    res = _bash(
        step["run"],
        ROOT,
        {
            "TAG": "kmaudit-v0.2.0",
            "RUNNER_TEMP": str(notes.parent),
            "GITHUB_STEP_SUMMARY": str(summary),
        },
    )

    assert res.returncode == 0, res.stderr
    text = summary.read_text()
    first = text.splitlines()[0]
    assert (notes / "kmaudit-v0.2.0.md").read_text() in text
    if kept:
        assert "Hermes" in first and "draft" in first
        assert "Draft before Hermes" in text
        assert "- Add kmaudit mcp. (`kmaudit-mcp`)" in text
    else:
        assert first.startswith("**Notes source:** the draft")
        assert "Draft before Hermes" not in text


def test_hermes_release_pr_body_carries_the_draft_before_hermes(
    tmp_path: Path,
) -> None:
    """When Hermes won, the body adds the draft's What changed, collapsed; the file is not committed."""
    before = "<details>\n<summary>Draft before Hermes</summary>\n\n## What changed\n\n- Add kmaudit mcp. (`kmaudit-mcp`)\n\n</details>\n"

    res, origin, drafted, temp = _run_bump(tmp_path, HERMES_REWRITE, before)

    assert res.returncode == 0, res.stdout + res.stderr
    body = (temp / "gh-file").read_text()
    assert HERMES_REWRITE in body
    assert before in body
    assert body.index(HERMES_REWRITE) < body.index(before)
    changed = _git_out(
        origin, "diff", "--name-only", drafted, "release/kmaudit-v0.2.0"
    ).splitlines()
    assert not any("before-hermes" in path for path in changed)


def test_release_tag_reads_the_trailer_past_an_update_branch_merge(
    released: dict[str, Any], tmp_path: Path
) -> None:
    """A release branch that took an "Update branch" merge from main, then a later commit, still names the late commits.

    The second parent's parent is then the update merge, whose history holds
    the late commits, so the step must read the release commit's trailer.
    """
    repo: Path = released["repo"]
    _land_late_commits(repo)
    _git_out(repo, "switch", "-q", "release/kmaudit-v0.2.0")
    _git_out(repo, "merge", "-q", "--no-ff", "-m", "Merge branch 'main'", "main")
    _change(repo, "Edit notes", ".github/release-notes/kmaudit-v0.2.0.md")
    _git_out(repo, "switch", "-q", "main")
    _merge_release(repo, squash=False)

    res, summary = _late(repo, tmp_path, "kmaudit")

    assert res.returncode == 0, res.stdout + res.stderr
    [warning] = [ln for ln in res.stdout.splitlines() if ln.startswith("::warning::")]
    assert "Late kmaudit fix" in warning
    assert released["drafted"] in warning
    assert "Late kmaudit fix" in summary


def test_release_tag_falls_back_to_the_parent_for_a_merge_without_a_trailer(
    released: dict[str, Any], tmp_path: Path
) -> None:
    """A merged release commit with no Drafted-From trailer takes the second parent's parent as the drafted commit."""
    repo: Path = released["repo"]
    _land_late_commits(repo)
    _merge_release(repo, squash=False, trailer=False)
    assert "Drafted-From" not in _git_out(repo, "log", "-1", "--format=%B", "HEAD^2")

    res, summary = _late(repo, tmp_path, "kmaudit")

    assert res.returncode == 0, res.stdout + res.stderr
    [warning] = [ln for ln in res.stdout.splitlines() if ln.startswith("::warning::")]
    assert "Late kmaudit fix" in warning
    assert released["drafted"] in warning
    assert "Late kmaudit fix" in summary


@pytest.mark.parametrize("package", ["kmctl", "kmaudit"])
def test_release_tag_leaves_out_late_bookkeeping_commits(
    released: dict[str, Any], tmp_path: Path, package: str
) -> None:
    """A late commit touching only .okf/ and uv.lock ships in no package, so neither release names it."""
    repo: Path = released["repo"]
    _change(repo, "Late bundle edit", ".okf/summary.md", "uv.lock")
    _land_late_commits(repo)
    _merge_release(repo, squash=False)

    res, summary = _late(repo, tmp_path, package)

    assert res.returncode == 0, res.stdout + res.stderr
    [warning] = [ln for ln in res.stdout.splitlines() if ln.startswith("::warning::")]
    assert f"Late {package} fix" in warning
    assert "Late bundle edit" not in warning + summary


def test_release_tag_asks_release_paths_who_owns_a_path() -> None:
    """The late-commit step pipes paths to release_paths.py and keeps no copy of the rule."""
    run = _step(RELEASE_TAG, "tag", LATE)["run"]

    assert "scripts/release_paths.py" in run
    assert "awk" not in run.split("LATE=()")[1].split("done")[0]
    assert "packages/kmaudit" not in run


def test_release_kmaudit_bump_stages_what_set_writes() -> None:
    """The kmaudit bump stages every file set --package kmaudit writes, the commands reference and the claude sub-package included."""
    [line] = [
        ln.strip()
        for ln in _runs(RELEASE, "bump").splitlines()
        if ln.strip().startswith("git add") and "packages/kmaudit" in ln
    ]

    for rel in (KMAUDIT_MANIFEST, KMAUDIT_CLAUDE, KMAUDIT_README, KMAUDIT_DOCS):
        assert rel.as_posix() in line.split()


def test_knowledge_audit_runs_when_ready_on_a_comment_or_by_hand() -> None:
    """Marked ready, a /audit comment, or a dispatch with a required pr input; the audit job holds no token."""
    data = _load(KNOWLEDGE_AUDIT)
    jobs = data["jobs"]

    assert set(data["on"]) == {"pull_request", "issue_comment", "workflow_dispatch"}
    assert data["on"]["pull_request"] == {"types": ["ready_for_review"]}
    assert data["on"]["issue_comment"] == {"types": ["created"]}
    assert data["on"]["workflow_dispatch"]["inputs"]["pr"]["required"] is True
    assert data["permissions"] == {"contents": "read"}
    assert "LANGFUSE" not in KNOWLEDGE_AUDIT.read_text()
    assert "head.repo.full_name" not in KNOWLEDGE_AUDIT.read_text()
    assert jobs["previous"]["outputs"] == {
        name: f"${{{{ steps.fetch.outputs.{name} }}}}"
        for name in ("pr", "base", "head")
    }
    assert jobs["publish"]["permissions"] == {
        "contents": "read",
        "pull-requests": "write",
        "statuses": "write",
    }
    assert jobs["audit"]["permissions"] == {"contents": "read", "id-token": "write"}
    assert "secrets." not in yaml.safe_dump(jobs["publish"])
    for step in jobs["audit"]["steps"]:
        text = yaml.safe_dump(step)
        assert "GH_TOKEN" not in text and "github.token" not in text, step


AUDIT_IF = (
    "${{ !cancelled() && (needs.previous.result == 'failure'"
    " || needs.previous.outputs.head != '') }}"
)
PUBLISH_IF = "${{ !cancelled() && needs.previous.outputs.head != '' }}"


def test_knowledge_audit_refusal_fails_the_audit_check(tmp_path: Path) -> None:
    """A refusal fails the audit job; a skip, with no head, skips it; publish waits for a resolved head."""
    jobs = _load(KNOWLEDGE_AUDIT)["jobs"]
    audit, publish = jobs["audit"], jobs["publish"]

    assert audit["if"] == AUDIT_IF
    assert audit["needs"] == "previous"
    assert publish["needs"] == ["previous", "audit"]
    assert publish["if"] == PUBLISH_IF
    gate = audit["steps"][0]
    assert gate["env"]["RESULT"] == "${{ needs.previous.result }}"
    for result, code in (
        ("success", 0),
        ("failure", 1),
        ("skipped", 1),
        ("cancelled", 1),
    ):
        proc = subprocess.run(
            ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", gate["run"]],
            env={**os.environ, "RESULT": result},
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == code, (result, proc.stderr)


def _agent_module() -> Any:
    """Load action/agent.py as a module."""
    spec = importlib.util.spec_from_file_location(
        "wf_agent", ROOT / "action" / "agent.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["wf_agent"] = module
    spec.loader.exec_module(module)
    return module


#: The values a pull request run would give the expressions the workflow uses.
EXPRESSIONS = {
    "inputs.pr": "12",
    "github.sha": "abc123",
    "needs.previous.outputs.pr": "12",
    "needs.previous.outputs.base": "main",
    "needs.previous.outputs.head": "abc123",
}


def _agent_args(step: dict, tmp_path: Path, **env: str) -> list[str]:
    """Run a workflow step in bash with a stub uv; return the arguments after agent.py."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(parents=True)
    calls = tmp_path / "uv-args.json"
    (bin_dir / "uv").write_text(
        f"#!{sys.executable}\nimport json, sys\n"
        f"json.dump(sys.argv[1:], open({str(calls)!r}, 'w'))\n"
    )
    (bin_dir / "uv").chmod(0o755)
    runner = tmp_path / "runner"
    script = re.sub(
        r"\$\{\{ *([^}]*?) *\}\}",
        lambda m: (
            EXPRESSIONS.get(m.group(1), str(runner))
            if m.group(1) != "runner.temp"
            else str(runner)
        ),
        step["run"],
    )
    step_env = {
        k: re.sub(r"\$\{\{ *runner.temp *\}\}", str(runner), str(v))
        for k, v in (step.get("env") or {}).items()
        if "secrets." not in str(v) and "github.token" not in str(v)
    }
    subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script],
        cwd=tmp_path,
        env={
            **os.environ,
            **step_env,
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
            **env,
        },
        check=True,
    )
    words = json.loads(calls.read_text())
    return words[words.index("action/agent.py") + 1 :]


def test_knowledge_audit_commands_parse_with_the_agent(tmp_path: Path) -> None:
    """The previous, agent and publish commands parse with the real script; the checkout keeps no token."""
    parser = _agent_module().parser()
    audit = _steps(KNOWLEDGE_AUDIT, "audit")
    publish = _steps(KNOWLEDGE_AUDIT, "publish")
    previous = _steps(KNOWLEDGE_AUDIT, "previous")
    [checkout] = [s for s in audit if s.get("name") == "Check out the pull request"]
    [agent] = [s for s in audit if "agent.py" in str(s.get("run", ""))]
    [post] = [s for s in publish if "agent.py publish" in str(s.get("run", ""))]
    [fetch] = [s for s in previous if "agent.py previous" in str(s.get("run", ""))]

    assert checkout["with"]["persist-credentials"] is False
    assert checkout["with"]["fetch-depth"] == 0
    for step in (agent, post, fetch):
        assert "uv run --no-config --script action/agent.py" in step["run"]
    parsed = parser.parse_args(
        _agent_args(agent, tmp_path / "run", GITHUB_WORKSPACE="/w")
    )
    assert parsed.command == "run" and parsed.base == "origin/main"
    assert parsed.repo == "/w/pr"
    assert parsed.head == "abc123" and parsed.previous is None
    assert agent["env"]["AUDIT_API_KEY"] == "${{ steps.gateway.outputs.token }}"
    assert agent["env"]["OPENAI_CUSTOM_HEADERS"] == (
        "x-session-id: github-${{ github.run_id }}-${{ github.run_attempt }}"
    )
    report = tmp_path / "with" / "runner" / "previous-report" / "report.json"
    report.parent.mkdir(parents=True)
    report.write_text("{}")
    parsed = parser.parse_args(
        _agent_args(agent, tmp_path / "with", GITHUB_WORKSPACE="/w")
    )
    assert parsed.previous == str(report)
    parsed = parser.parse_args(_agent_args(post, tmp_path / "publish"))
    assert parsed.command == "publish" and parsed.pr == 12
    assert parsed.min_severity == "low", "the comment lists every finding but notes"
    assert post["env"]["GH_TOKEN"] == "${{ github.token }}"
    parsed = parser.parse_args(
        _agent_args(fetch, tmp_path / "previous", PR="12", HEAD_SHA="abc123")
    )
    assert parsed.command == "previous" and parsed.pr == 12
    assert parsed.resolve == "abc123"
    parsed = parser.parse_args(
        _agent_args(fetch, tmp_path / "comment", PR="12", HEAD_SHA="")
    )
    assert parsed.resolve == "", "a comment's run compares no head"


def test_knowledge_audit_fetches_the_previous_report() -> None:
    """A previous job with read access hands the report on; the audit job needs it and holds no GitHub token."""
    data = _load(KNOWLEDGE_AUDIT)
    previous, audit = data["jobs"]["previous"], data["jobs"]["audit"]

    assert previous["permissions"] == {
        "contents": "read",
        "pull-requests": "read",
        "actions": "read",
    }
    [hand] = [
        s
        for s in previous["steps"]
        if str(s.get("uses", "")).startswith("actions/upload-artifact")
    ]
    assert hand["with"]["name"] == "previous-report"
    assert audit["needs"] == "previous"
    assert "write" not in {
        v for k, v in audit["permissions"].items() if k != "id-token"
    }
    [download] = [
        s
        for s in audit["steps"]
        if str(s.get("uses", "")).startswith("actions/download-artifact")
    ]
    assert download["with"]["name"] == "previous-report"
    assert download["continue-on-error"] is True
    for step in audit["steps"]:
        text = yaml.safe_dump(step)
        assert "GH_TOKEN" not in text and "github.token" not in text, step


AUDIT_COMMENT_IF = (
    "github.event_name == 'issue_comment' &&"
    " github.event.issue.pull_request &&"
    ' contains(fromJSON(\'["OWNER","MEMBER","COLLABORATOR"]\'),'
    " github.event.comment.author_association) &&"
    " contains(github.event.comment.body, '/audit')"
)


def _read_command(job: dict, body: str, tmp_path: Path) -> str:
    """Run the comment job's Read the command step on ``body``; return its run output."""
    [read] = [s for s in job["steps"] if s.get("id") == "read"]
    assert read["env"]["BODY"] == "${{ github.event.comment.body }}"
    tmp_path.mkdir(parents=True, exist_ok=True)
    out = tmp_path / "output"
    out.write_text("")
    subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", read["run"]],
        env={**os.environ, "BODY": body, "GITHUB_OUTPUT": str(out)},
        check=True,
    )
    return out.read_text()


@pytest.mark.parametrize(
    ("body", "run"),
    [
        ("/audit", True),
        ("  /audit\n", True),
        ("/audit please", True),
        ("\n/audit again\n", True),
        ("/auditing", False),
        ("please /audit", False),
        ("/Audit", False),
        ("/audit\nmore", True),
        ("/audit please\r\nthanks", True),
        ("hi\n/audit", False),
    ],
)
def test_knowledge_audit_comment_runs_only_on_slash_audit(
    tmp_path: Path, body: str, run: bool
) -> None:
    """A member's comment on a pull request whose first line, trimmed, is /audit or starts with "/audit " starts the audit."""
    job = _load(KNOWLEDGE_AUDIT)["jobs"]["comment"]

    assert job["if"] == AUDIT_COMMENT_IF
    assert job["permissions"] == {"pull-requests": "write"}
    assert job["outputs"] == {"run": "${{ steps.read.outputs.run }}"}
    assert "actions/checkout" not in yaml.safe_dump(job)
    assert "secrets." not in yaml.safe_dump(job)
    assert _read_command(job, body, tmp_path) == f"run={str(run).lower()}\n"


def test_knowledge_audit_comment_gets_an_eyes_reaction(tmp_path: Path) -> None:
    """A /audit comment gets an eyes reaction, and a failed reaction never stops the audit."""
    job = _load(KNOWLEDGE_AUDIT)["jobs"]["comment"]
    [react] = [s for s in job["steps"] if s.get("name") == "React to the comment"]

    assert react["if"] == "steps.read.outputs.run == 'true'"
    assert react["continue-on-error"] is True
    assert react["env"]["ID"] == "${{ github.event.comment.id }}"
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    calls = tmp_path / "gh.json"
    (bin_dir / "gh").write_text(
        f"#!{sys.executable}\nimport json, sys\njson.dump(sys.argv[1:], open({str(calls)!r}, 'w'))\n"
    )
    (bin_dir / "gh").chmod(0o755)
    script = react["run"].replace("${{ github.repository }}", "o/r")
    subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script],
        env={**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "ID": "77"},
        check=True,
    )
    assert json.loads(calls.read_text()) == [
        "api",
        "-X",
        "POST",
        "repos/o/r/issues/comments/77/reactions",
        "-f",
        "content=eyes",
    ]


def test_knowledge_audit_comment_gets_the_outcome_as_a_reaction(
    tmp_path: Path,
) -> None:
    """A /audit comment's run ends with rocket when the audit and publish succeeded, confused otherwise; no checkout, no secrets."""
    job = _load(KNOWLEDGE_AUDIT)["jobs"]["outcome"]
    [step] = job["steps"]

    assert job["needs"] == ["comment", "audit", "publish"]
    assert job["if"] == (
        "${{ always() && github.event_name == 'issue_comment'"
        " && needs.comment.outputs.run == 'true' }}"
    )
    assert job["permissions"] == {"pull-requests": "write"}
    text = yaml.safe_dump(job)
    assert "actions/checkout" not in text and "secrets." not in text
    assert step["env"] == {
        "GH_TOKEN": "${{ github.token }}",
        "ID": "${{ github.event.comment.id }}",
        "AUDIT": "${{ needs.audit.result }}",
        "PUBLISH": "${{ needs.publish.result }}",
    }
    assert "github.event.comment" not in step["run"], "the id comes through env"
    for audit, publish, content in (
        ("success", "success", "rocket"),
        ("failure", "skipped", "confused"),
        ("success", "failure", "confused"),
        ("cancelled", "skipped", "confused"),
    ):
        bin_dir = tmp_path / audit / publish / "bin"
        bin_dir.mkdir(parents=True)
        calls = bin_dir.parent / "gh.json"
        (bin_dir / "gh").write_text(
            f"#!{sys.executable}\nimport json, sys\njson.dump(sys.argv[1:], open({str(calls)!r}, 'w'))\n"
        )
        (bin_dir / "gh").chmod(0o755)
        subprocess.run(
            [
                "bash",
                "--noprofile",
                "--norc",
                "-eo",
                "pipefail",
                "-c",
                step["run"].replace("${{ github.repository }}", "o/r"),
            ],
            env={
                **os.environ,
                "PATH": f"{bin_dir}:{os.environ['PATH']}",
                "ID": "77",
                "AUDIT": audit,
                "PUBLISH": publish,
            },
            check=True,
        )
        assert json.loads(calls.read_text()) == [
            "api",
            "-X",
            "POST",
            "repos/o/r/issues/comments/77/reactions",
            "-f",
            f"content={content}",
        ], (audit, publish)


def test_knowledge_audit_previous_runs_per_event() -> None:
    """Previous runs on ready_for_review and dispatch, and on a comment only after the comment job says run."""
    previous = _load(KNOWLEDGE_AUDIT)["jobs"]["previous"]

    assert previous["needs"] == "comment"
    assert previous["if"] == (
        "${{ !cancelled() && (github.event_name != 'issue_comment'"
        " || needs.comment.outputs.run == 'true') }}"
    )


def test_knowledge_audit_resolves_the_pull_request_per_event() -> None:
    """The number comes from the event or the input; the head to compare is the dispatch's commit, the event's head, or none for a comment."""
    [fetch] = [
        s
        for s in _steps(KNOWLEDGE_AUDIT, "previous")
        if "agent.py previous" in str(s.get("run", ""))
    ]

    assert fetch["env"]["PR"] == (
        "${{ inputs.pr || github.event.pull_request.number"
        " || github.event.issue.number }}"
    )
    assert fetch["env"]["HEAD_SHA"] == (
        "${{ github.event_name == 'workflow_dispatch' && github.sha"
        " || github.event.pull_request.head.sha }}"
    )
    assert '--pr "$PR"' in fetch["run"] and '--resolve "$HEAD_SHA"' in fetch["run"]
    assert "${{ inputs.pr }}" not in fetch["run"]


def test_knowledge_audit_checks_out_the_resolved_head() -> None:
    """The audit job checks out the head previous resolved into pr/, since a comment's run sits on the default branch; it is not named audit."""
    audit = _load(KNOWLEDGE_AUDIT)["jobs"]["audit"]
    checkouts = {
        s.get("name"): s["with"]
        for s in audit["steps"]
        if str(s.get("uses", "")).startswith("actions/checkout")
    }

    assert set(checkouts) == {"Check out the agent", "Check out the pull request"}
    assert checkouts["Check out the pull request"] == {
        "ref": "${{ needs.previous.outputs.head }}",
        "path": "pr",
        "fetch-depth": 0,
        "persist-credentials": False,
    }
    assert audit["name"] != "audit", "its check run would count for the required check"


def test_knowledge_audit_never_runs_the_pull_request_s_code() -> None:
    """The agent comes from the workflow's own commit in trusted/, and runs there; the pull request's checkout is only read."""
    audit = _load(KNOWLEDGE_AUDIT)["jobs"]["audit"]
    [trusted] = [s for s in audit["steps"] if s.get("name") == "Check out the agent"]
    agent = _step(KNOWLEDGE_AUDIT, "audit", "Run the agent")
    names = [s.get("name") for s in audit["steps"]]

    assert trusted["with"] == {
        "ref": "${{ github.event_name == 'pull_request'"
        " && github.event.pull_request.base.sha || github.sha }}",
        "path": "trusted",
        "sparse-checkout": "action",
        "persist-credentials": False,
    }
    assert agent["working-directory"] == "trusted"
    assert "uv run --no-config --script action/agent.py" in agent["run"]
    assert '--repo "$GITHUB_WORKSPACE/pr"' in agent["run"]
    # Only steps in trusted/ run uv, and no step names a file under pr/.
    for step in audit["steps"]:
        run = str(step.get("run", ""))
        assert "pr/" not in run.replace('"$GITHUB_WORKSPACE/pr"', ""), step
        if "uv run" in run:
            assert step.get("working-directory") == "trusted", step
    assert names.index("Check out the agent") < names.index("Run the agent")


def test_knowledge_audit_runs_one_at_a_time_per_pull_request() -> None:
    """Runs on one pull request queue in one group, never cancelled; a comment that is not /audit gets its own."""
    data = _load(KNOWLEDGE_AUDIT)

    assert data["concurrency"] == {
        "group": "knowledge-audit-${{ (github.event_name != 'issue_comment'"
        " || startsWith(github.event.comment.body, '/audit'))"
        " && (inputs.pr || github.event.pull_request.number"
        " || github.event.issue.number)"
        " || format('comment-{0}', github.event.comment.id) }}",
        "cancel-in-progress": False,
    }


def test_pending_workflow_posts_audit_pending(tmp_path: Path) -> None:
    """Each push marks audit pending on the head, linking to the run button; nothing else."""
    data = _load(AUDIT_PENDING)
    jobs = data["jobs"]
    [(key, job)] = list(jobs.items())
    text = AUDIT_PENDING.read_text()

    assert set(data["on"]) == {"pull_request"}
    assert data["permissions"] == {"contents": "read", "statuses": "write"}
    assert key != "audit" and job.get("name", key) != "audit", (
        "a job named audit would pass the check"
    )
    assert job["if"] == (
        "github.event.pull_request.head.repo.full_name == github.repository"
        " && !github.event.pull_request.draft"
    )
    assert "secrets." not in text
    [step] = [s for s in job["steps"] if s.get("name") == "Mark the audit pending"]
    assert step["env"]["SHA"] == "${{ github.event.pull_request.head.sha }}"
    assert step["env"]["URL"].endswith("/actions/workflows/knowledge-audit.yml")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    calls = tmp_path / "gh.json"
    (bin_dir / "gh").write_text(
        f"#!{sys.executable}\nimport json, sys\njson.dump(sys.argv[1:], open({str(calls)!r}, 'w'))\n"
    )
    (bin_dir / "gh").chmod(0o755)
    script = step["run"].replace("${{ github.repository }}", "o/r")
    subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script],
        env={
            **os.environ,
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
            "SHA": "abc123",
            "URL": "https://x/wf",
        },
        check=True,
    )
    call = json.loads(calls.read_text())
    assert call[:4] == ["api", "-X", "POST", "repos/o/r/statuses/abc123"]
    fields = dict(call[i + 1].split("=", 1) for i, a in enumerate(call) if a == "-f")
    assert fields["state"] == "pending" and fields["context"] == "audit"
    assert fields["target_url"] == "https://x/wf"


def test_pending_workflow_skips_a_draft_and_runs_when_ready() -> None:
    """A draft pull request gets no pending status until ready_for_review runs the job."""
    data = _load(AUDIT_PENDING)
    [job] = data["jobs"].values()

    assert "ready_for_review" in data["on"]["pull_request"]["types"]
    assert job["if"].endswith(" && !github.event.pull_request.draft")


def test_knowledge_audit_settles_the_audit_status(tmp_path: Path) -> None:
    """Publish sets audit to success when the audit job ran, failure otherwise, on the resolved head."""
    publish = _load(KNOWLEDGE_AUDIT)["jobs"]["publish"]
    [settle] = [
        s for s in publish["steps"] if "agent.py status" in str(s.get("run", ""))
    ]
    parser = _agent_module().parser()

    assert publish["permissions"]["statuses"] == "write"
    assert settle["if"] == "always()"
    assert settle["env"]["RESULT"] == "${{ needs.audit.result }}"
    for result, state in (
        ("success", "success"),
        ("failure", "failure"),
        ("cancelled", "failure"),
    ):
        args = _agent_args(settle, tmp_path / result, RESULT=result)
        parsed = parser.parse_args(args)
        assert parsed.command == "status" and parsed.sha == "abc123"
        assert parsed.state == state, result


@pytest.mark.parametrize(
    ("workflow", "job", "role"),
    [
        (KNOWLEDGE_AUDIT, "audit", "kmctl-knowledge-audit"),
        (RELEASE, "notes", "kmctl-release"),
    ],
)
def test_the_gateway_token_is_minted_masked_and_replaces_the_secret(
    workflow: Path, job: str, role: str
) -> None:
    """Each job logs in as its own Vault role, mints its gateway token in the next step and masks it; no job reads a stored key (ADR 0089)."""
    names = [s.get("name") for s in _load(workflow)["jobs"][job]["steps"]]
    join = _step(workflow, job, "Join the lab tailnet")
    token = _step(workflow, job, "Get a gateway token")
    run = token["run"]

    assert join["with"] == {"vault-role": role}
    # The Vault token lasts five minutes, so the token step follows at once.
    assert names.index("Get a gateway token") == names.index("Join the lab tailnet") + 1
    assert token["id"] == "gateway"
    assert token["env"] == {"ROLE": f"agentgateway-{role}"}
    assert run.index("::add-mask::") < run.index("GITHUB_OUTPUT")
    assert "GITHUB_ENV" not in run
    text = workflow.read_text()
    assert "secrets.AUDIT_API_KEY" not in text
    assert "mlflow" not in text.lower()


LAB_AUTH = "JasperHG90/localstack/.github/actions/lab-auth@4c20286a6fdabedd354cd882b953d14e8346ace1"


def test_knowledge_audit_reaches_agentgateway_over_the_lab_tailnet() -> None:
    """The audit job joins the tailnet and logs in to Vault only for the gateway token, then calls agentgateway; the agent holds no OIDC or Vault token (ADR 0064, ADR 0089)."""
    audit = _load(KNOWLEDGE_AUDIT)["jobs"]["audit"]
    names = [s.get("name") for s in audit["steps"]]
    [join] = [s for s in audit["steps"] if s.get("name") == "Join the lab tailnet"]
    run = _step(KNOWLEDGE_AUDIT, "audit", "Run the agent")["run"]

    assert audit["environment"] == "lab"
    assert audit["permissions"]["id-token"] == "write"
    assert join["uses"] == LAB_AUTH
    assert names.index("Join the lab tailnet") < names.index("Run the agent")
    assert "--model ollama/deepseek-v4.1-flash:1214" in run
    assert "--base-url https://agentgateway.lab.orangecluster.nl/v1" in run
    assert run.index(
        "unset ACTIONS_ID_TOKEN_REQUEST_TOKEN ACTIONS_ID_TOKEN_REQUEST_URL VAULT_TOKEN"
    ) < run.index("uv run")


def test_ci_suggest_job_posts_suggestions_on_a_pull_request() -> None:
    """ci.yml's suggest job runs the action's suggest mode on a pull request, with pull-requests: write and no stored credentials."""
    data = _load(CI)
    job = data["jobs"]["suggest"]
    checkout, action = job["steps"]

    assert data["permissions"] == {"contents": "read"}
    assert job["if"] == (
        "github.event_name == 'pull_request' && needs.decide.outputs.skip != 'true'"
    )
    assert job["permissions"] == {"contents": "read", "pull-requests": "write"}
    assert job["needs"] == "decide", "it posts before the knowledge check fails"
    assert checkout["uses"].startswith("actions/checkout@")
    assert checkout["with"] == {"fetch-depth": 0, "persist-credentials": False}
    assert action == {"uses": "./", "with": {"mode": "suggest"}}
    assert "secrets." not in yaml.safe_dump(job)


# A version pull request skips CI (ADR 0081): release.yml checks the bumped
# tree and posts the four required statuses itself, CI's push run on main
# skips a version pull request's merge, and a notes-only push to the release
# branch keeps the statuses without a CI run.

#: The commit statuses main's ruleset requires.
REQUIRED = ["audit", "knowledge", "prek", "tests"]
POST_STATUSES = "Post the required statuses"
OPEN_PR = "Commit the version and the notes, and open the pull request"
DECIDE = "Decide whether this run checks anything"
SKIP_IF = "needs.decide.outputs.skip != 'true'"


def _uses_index(steps: list[dict[str, Any]], action: str) -> int:
    """The index of the first step whose ``uses`` is ``action`` or starts with ``action@``."""
    for i, step in enumerate(steps):
        uses = step.get("uses", "")
        if uses == action or uses.startswith(f"{action}@"):
            return i
    raise AssertionError(f"no step uses {action!r}")


def test_bumped_tree_checks_run_after_the_bump_in_dry_runs_too() -> None:
    """release.yml's test job applies set (and apm install for kmctl), then prek, kmctl check and pytest, in every run."""
    job = _load(RELEASE)["jobs"]["test"]
    steps = job["steps"]
    bump = steps[_index(steps, 'uv run scripts/release.py --package "$PACKAGE" set')]
    pinned = re.search(r"prek@([\d.]+)", (ROOT / "justfile").read_text())

    assert "if" not in job, "the checks run in dry runs too"
    assert job["needs"] == "resolve"
    assert pinned
    run = bump["run"]
    assert (
        run.index("set")
        < run.index("apm install --no-frozen")
        < run.index("git add -A")
        < run.index("git write-tree")
    )
    assert '[ "$PACKAGE" = kmctl ]' in run
    assert bump["env"]["VERSION"] == "${{ needs.resolve.outputs.version }}"
    order = [
        steps.index(bump),
        _index(steps, f"uvx prek@{pinned.group(1)} run --all-files"),
        _uses_index(steps, "./"),
        _index(steps, "uv run pytest"),
    ]
    assert order == sorted(order)
    assert job["outputs"]["tree"] == f"${{{{ steps.{bump['id']}.outputs.tree }}}}"
    [checkout] = [s for s in steps if "actions/checkout" in s.get("uses", "")]
    assert checkout["with"]["fetch-depth"] == 0


def test_bumped_tree_is_what_the_status_step_waits_on() -> None:
    """bump, the one job that posts statuses, needs the check job, so a failed check posts nothing."""
    jobs = _load(RELEASE)["jobs"]

    assert "test" in jobs["bump"]["needs"]
    posting = [
        name
        for name, job in jobs.items()
        if any("/statuses/" in s.get("run", "") for s in job["steps"])
    ]
    assert posting == ["bump"]


def test_release_posts_statuses_with_statuses_write_after_the_checks() -> None:
    """bump asks for statuses: write and posts the four statuses in a step after the commit step."""
    job = _load(RELEASE)["jobs"]["bump"]
    steps = job["steps"]
    names = [s.get("name") for s in steps]

    assert job["permissions"]["statuses"] == "write"
    assert names.index(OPEN_PR) < names.index(POST_STATUSES)
    post = steps[names.index(POST_STATUSES)]
    opened = steps[names.index(OPEN_PR)]
    assert post["env"]["SHA"] == f"${{{{ steps.{opened['id']}.outputs.sha }}}}"
    assert "if" not in post


def test_release_posts_statuses_only_on_the_tested_tree_and_after_the_shared_check() -> (
    None
):
    """The commit step compares git write-tree with the tested tree, then runs the shared check, before it pushes."""
    opened = _step(RELEASE, "bump", OPEN_PR)
    run = opened["run"]

    assert opened["env"]["TESTED"] == "${{ needs.test.outputs.tree }}"
    assert (
        run.index('"$(git write-tree)"')
        < run.index('git add "$NOTES"')
        < run.index('uv run scripts/release.py check-range "$DRAFTED" HEAD')
        < run.index('git push origin "$BRANCH"')
    )
    assert run.index('[ "$TREE" != "$TESTED" ]') < run.index(
        'git push origin "$BRANCH"'
    )


def _post_calls(tmp_path: Path, script: str, env: dict[str, str]) -> list[list[str]]:
    """Run a status-posting step with a ``gh`` that records each call; return the calls."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    calls = tmp_path / "gh-calls"
    (bin_dir / "gh").write_text(
        f"#!{sys.executable}\nimport json, sys\n"
        f"open({str(calls)!r}, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n"
    )
    (bin_dir / "gh").chmod(0o755)
    subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script],
        env={**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", **env},
        check=True,
    )
    return [json.loads(line) for line in calls.read_text().splitlines()]


def _posted(calls: list[list[str]], sha: str) -> dict[str, dict[str, str]]:
    """Each posted status's fields by context, checking every call posts on ``sha``."""
    posted = {}
    for call in calls:
        assert call[:4] == ["api", "-X", "POST", f"repos/o/r/statuses/{sha}"], call
        fields = dict(
            call[i + 1].split("=", 1) for i, a in enumerate(call) if a == "-f"
        )
        posted[fields["context"]] = fields
    return posted


def test_release_posts_statuses_success_for_the_four_required_checks(
    tmp_path: Path,
) -> None:
    """Run in bash, the step posts audit, knowledge, prek and tests as success on the version commit."""
    post = _step(RELEASE, "bump", POST_STATUSES)

    calls = _post_calls(
        tmp_path,
        post["run"],
        {"SHA": "abc123", "GITHUB_REPOSITORY": "o/r", "URL": "https://x/run"},
    )

    posted = _posted(calls, "abc123")
    assert sorted(posted) == REQUIRED
    assert all(f["state"] == "success" for f in posted.values())
    assert all(f["target_url"] == "https://x/run" for f in posted.values())


def _tree_after_set(tmp_path: Path, repo: Path) -> str:
    """The tree a kmaudit 0.2.0 bump of ``repo`` gives, made in a clone."""
    clone = tmp_path / "clone"
    _git_out(tmp_path, "clone", "-q", str(repo), str(clone))
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/release.py"), "--package", "kmaudit"]
        + ["set", "0.2.0", "--repo", str(clone)],
        check=True,
        capture_output=True,
    )
    _git_out(clone, "add", "-A")
    return _git_out(clone, "write-tree")


def test_release_posts_statuses_never_on_a_tree_the_checks_did_not_test(
    tmp_path: Path,
) -> None:
    """Run in bash, the commit step refuses and pushes nothing when its tree is not the tested one."""
    res, origin, _, _ = _run_bump(tmp_path, "## What changed\n", tested="0" * 40)

    assert res.returncode == 1
    assert "not the tree the checks tested" in res.stdout + res.stderr
    assert _git_out(origin, "branch", "--list", "release/*") == ""


CI_JOBS = ["decide", "prek", "knowledge", "suggest", "kmctl", "kmaudit", "repo"]


def _decide_run(
    tmp_path: Path, path: Path, job: str, env: dict[str, str], statuses: str = "[]"
) -> str:
    """Run the deciding step of ``job`` in ``path`` with stub ``uv`` and ``gh``; return its skip output."""
    [step] = [s for s in _steps(path, job) if s.get("name") == DECIDE]
    bin_dir = tmp_path / "decide-bin"
    bin_dir.mkdir(exist_ok=True)
    (bin_dir / "uv").write_text(
        f'#!/bin/sh\nshift\nf="$1"; shift\nexec {sys.executable} "{ROOT}/$f" "$@"\n'
    )
    (bin_dir / "gh").write_text(f"#!/bin/sh\ncat <<'JSON'\n{statuses}\nJSON\n")
    for f in bin_dir.iterdir():
        f.chmod(0o755)
    out = tmp_path / "output"
    out.write_text("")
    subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", step["run"]],
        cwd=env.pop("CWD"),
        env={
            "PATH": f"{bin_dir}:/usr/bin:/bin",
            "HOME": str(tmp_path),
            "PYTHONDONTWRITEBYTECODE": "1",
            "GITHUB_OUTPUT": str(out),
            "GITHUB_REPOSITORY": "o/r",
            "GH_TOKEN": "x",
            **env,
        },
        check=True,
        capture_output=True,
        text=True,
    )
    [line] = [x for x in out.read_text().splitlines() if x.startswith("skip=")]
    return line.removeprefix("skip=")


@pytest.fixture
def bumped(tmp_path: Path) -> dict[str, str]:
    """A repository with kmaudit's files, then a kmaudit-v0.2.0 bump with its notes, then a notes edit."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git_out(repo, "init", "-q", "-b", "main")
    for rel in (KMAUDIT_MANIFEST, KMAUDIT_CLAUDE, KMAUDIT_README, KMAUDIT_DOCS):
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_bytes((ROOT / rel).read_bytes())
    (repo / "README.md").write_text("start\n")
    _git_out(repo, "add", ".")
    _git_out(repo, "commit", "-q", "-m", "start")
    start = _git_out(repo, "rev-parse", "HEAD")
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/release.py"), "--package", "kmaudit"]
        + ["set", "0.2.0", "--repo", str(repo)],
        check=True,
        capture_output=True,
    )
    _git_out(repo, "add", "-A")
    bump = _change(repo, "release: kmaudit-v0.2.0", NOTES_FILE)
    edit = _change(repo, "release: edit the notes", NOTES_FILE)
    code = _change(repo, "a code change", "README.md")
    return {"repo": str(repo), "start": start, "bump": bump, "edit": edit, "code": code}


NOTES_FILE = ".github/release-notes/kmaudit-v0.2.0.md"
FOUR = json.dumps(
    [
        {"context": c, "state": "success", "creator": {"login": "github-actions[bot]"}}
        for c in REQUIRED
    ]
)


def _push_env(bumped: dict[str, str], before: str, after: str) -> dict[str, str]:
    """The deciding step's environment for a push to main from ``before`` to ``after``."""
    return {
        "CWD": bumped["repo"],
        "EVENT": "push",
        "ACTION": "",
        "HEAD_REF": "",
        "HEAD_REPO": "",
        "BEFORE": bumped[before],
        "PUSHED": bumped[after],
        "PR_HEAD": "",
    }


def test_main_push_skips_ci_jobs_behind_one_deciding_job() -> None:
    """decide comes first; every other job waits on its answer, the tests aggregate included."""
    jobs = _load(CI)["jobs"]

    assert next(iter(jobs)) == "decide"
    assert "needs" not in jobs["decide"] and "if" not in jobs["decide"]
    assert jobs["decide"]["outputs"]["skip"] == "${{ steps.decide.outputs.skip }}"
    for name in ("prek", "suggest", "changes"):
        assert jobs[name]["needs"] == "decide", name
        assert SKIP_IF in jobs[name]["if"], name
    assert jobs["knowledge"]["needs"] == "prek"
    for name in ("repo", "starter"):
        assert jobs[name]["needs"] == "knowledge", name
    for name in ("kmctl", "kmaudit"):
        assert jobs[name]["needs"] == ["knowledge", "changes"], name
    assert "decide" in jobs["tests"]["needs"]
    assert jobs["tests"]["if"] == f"always() && {SKIP_IF}"


def test_main_push_skips_on_a_version_bump_merge(
    tmp_path: Path, bumped: dict[str, str]
) -> None:
    """On a push to main whose range only bumps a version, decide answers skip."""
    assert _decide_run(tmp_path, CI, "decide", _push_env(bumped, "start", "edit")) == (
        "true"
    )


def test_main_push_skips_nothing_on_any_other_push(
    tmp_path: Path, bumped: dict[str, str]
) -> None:
    """On a push to main whose range also changes code, decide answers no skip."""
    assert _decide_run(tmp_path, CI, "decide", _push_env(bumped, "start", "code")) == (
        "false"
    )


def test_main_push_skips_nothing_on_a_feature_pull_request(
    tmp_path: Path, bumped: dict[str, str]
) -> None:
    """A pull request run on any other branch answers no skip without asking GitHub or the check."""
    env = {**_pr_env(bumped, "bump", "edit"), "HEAD_REF": "feature/x"}

    assert _decide_run(tmp_path, CI, "decide", env, statuses=FOUR) == "false"


def test_main_push_skips_set_up_only_for_a_push_or_a_release_push() -> None:
    """decide checks out the full history and installs uv only for a push or a synchronize on release/."""
    steps = _steps(CI, "decide")
    [checkout] = [s for s in steps if "actions/checkout" in s.get("uses", "")]
    [uv] = [s for s in steps if "setup-uv" in s.get("uses", "")]

    assert checkout["with"]["fetch-depth"] == 0
    for step in (checkout, uv):
        assert "github.event_name == 'push'" in step["if"]
        assert "startsWith(github.head_ref, 'release/')" in step["if"]
        assert "github.event.action == 'synchronize'" in step["if"]


def _pr_env(bumped: dict[str, str], before: str, head: str) -> dict[str, str]:
    """The deciding step's environment for a synchronize push to release/kmaudit-v0.2.0."""
    return {
        "CWD": bumped["repo"],
        "EVENT": "pull_request",
        "ACTION": "synchronize",
        "HEAD_REF": "release/kmaudit-v0.2.0",
        "HEAD_REPO": "o/r",
        "BEFORE": bumped[before],
        "PUSHED": "",
        "PR_HEAD": bumped[head],
    }


DECIDERS = [(CI, "decide"), (AUDIT_PENDING, "mark")]


@pytest.mark.parametrize(("path", "job"), DECIDERS, ids=["ci", "pending"])
def test_notes_edit_skips_on_a_notes_push_from_a_commit_with_the_statuses(
    tmp_path: Path, bumped: dict[str, str], path: Path, job: str
) -> None:
    """A synchronize push editing only the tag's notes, from a commit with the four statuses, answers skip."""
    env = _pr_env(bumped, "bump", "edit")

    assert _decide_run(tmp_path, path, job, env, statuses=FOUR) == "true"


@pytest.mark.parametrize(("path", "job"), DECIDERS, ids=["ci", "pending"])
@pytest.mark.parametrize(
    ("change", "statuses"),
    [
        ({}, "[]"),
        ({}, json.dumps(json.loads(FOUR)[1:])),
        ({"ACTION": "opened"}, FOUR),
        ({"ACTION": "reopened"}, FOUR),
        ({"HEAD_REPO": "fork/r"}, FOUR),
        ({"HEAD_REF": "release/kmaudit-v0.3.0"}, FOUR),
        ({"BEFORE": "code", "PR_HEAD": "edit"}, FOUR),
        ({"BEFORE": "bump", "PR_HEAD": "code"}, FOUR),
    ],
    ids=[
        "no-statuses",
        "three-statuses",
        "opened",
        "reopened",
        "fork",
        "other-tag",
        "not-an-ancestor",
        "code-change",
    ],
)
def test_notes_edit_skips_nothing_otherwise(
    tmp_path: Path,
    bumped: dict[str, str],
    path: Path,
    job: str,
    change: dict[str, str],
    statuses: str,
) -> None:
    """Without the statuses, the ancestor, a synchronize, this repository, the tag's notes alone, it answers no skip."""
    env = _pr_env(bumped, "bump", "edit")
    env.update(
        {k: bumped[v] if k in ("BEFORE", "PR_HEAD") else v for k, v in change.items()}
    )

    assert _decide_run(tmp_path, path, job, env, statuses=statuses) == "false"


@pytest.mark.parametrize(("path", "job"), DECIDERS, ids=["ci", "pending"])
def test_notes_edit_skips_reads_the_event(path: Path, job: str) -> None:
    """The deciding step reads the push's before commit, the pull request head and the branch name from the event."""
    [step] = [s for s in _steps(path, job) if s.get("name") == DECIDE]

    assert step["id"] == "decide"
    assert step["env"]["BEFORE"] == "${{ github.event.before }}"
    assert step["env"]["PR_HEAD"] == "${{ github.event.pull_request.head.sha }}"
    assert step["env"]["HEAD_REF"] == "${{ github.head_ref }}"
    assert step["env"]["ACTION"] == "${{ github.event.action }}"
    assert step["env"]["HEAD_REPO"] == (
        "${{ github.event.pull_request.head.repo.full_name }}"
    )


def test_notes_edit_skips_then_posts_the_four_statuses_on_the_new_head(
    tmp_path: Path,
) -> None:
    """ci.yml's statuses job, only on a skipped pull request run, posts the four successes on its head."""
    job = _load(CI)["jobs"]["statuses"]
    [step] = job["steps"]

    assert job["needs"] == "decide"
    assert job["if"] == (
        "github.event_name == 'pull_request' && needs.decide.outputs.skip == 'true'"
    )
    assert job["permissions"] == {"statuses": "write"}
    assert step["env"]["SHA"] == "${{ github.event.pull_request.head.sha }}"
    calls = _post_calls(
        tmp_path,
        step["run"],
        {"SHA": "def456", "GITHUB_REPOSITORY": "o/r", "URL": "https://x/run"},
    )
    posted = _posted(calls, "def456")
    assert sorted(posted) == REQUIRED
    assert all(f["state"] == "success" for f in posted.values())


def test_notes_edit_skips_the_pending_audit() -> None:
    """knowledge-audit-pending reads the repository to decide, and marks audit pending only when it does not skip."""
    data = _load(AUDIT_PENDING)
    steps = data["jobs"]["mark"]["steps"]
    [checkout] = [s for s in steps if "actions/checkout" in s.get("uses", "")]
    [mark] = [s for s in steps if s.get("name") == "Mark the audit pending"]

    assert data["permissions"] == {"contents": "read", "statuses": "write"}
    assert checkout["with"]["fetch-depth"] == 0
    assert mark["if"] == "steps.decide.outputs.skip != 'true'"
    names = [s.get("name") for s in steps]
    assert names.index(DECIDE) < names.index("Mark the audit pending")


def test_openviking_sync_runs_only_on_main_pushes_to_the_knowledge_or_by_hand() -> None:
    """openviking-sync.yaml runs on a push to main touching docs/ or .okf/, or by hand; never on a pull request."""
    on = _load(OPENVIKING_SYNC)["on"]

    assert set(on) == {"push", "workflow_dispatch"}
    assert on["push"] == {"branches": ["main"], "paths": ["docs/**", ".okf/**"]}


def test_openviking_sync_logs_in_to_the_lab_as_its_own_role_then_syncs() -> None:
    """The one job runs in the lab environment, one run at a time, and syncs after lab-auth logs in as kmctl-openviking-sync."""
    data = _load(OPENVIKING_SYNC)
    [job] = data["jobs"].values()
    uses = [step.get("uses", "") for step in job["steps"]]
    [auth] = [i for i, u in enumerate(uses) if "/.github/actions/lab-auth@" in u]
    [sync] = [i for i, u in enumerate(uses) if "/.github/actions/openviking-sync@" in u]

    assert data["permissions"] == {"id-token": "write", "contents": "read"}
    assert data["concurrency"] == {
        "group": "openviking-sync",
        "cancel-in-progress": False,
    }
    assert "permissions" not in job
    assert job["environment"] == "lab"
    assert job["steps"][auth]["with"]["vault-role"] == "kmctl-openviking-sync"
    assert auth < sync
    assert job["steps"][sync]["with"] == {"push-manifest": "true"}
