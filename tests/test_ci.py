"""The CI workflow for this repository: kmctl's own check, prek (ruff, kmctl check, OKF validation) and pytest on every pull request."""

import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
CI = WORKFLOWS / "ci.yml"
HOWTO = ROOT / "docs" / "how-to" / "install-the-plugin-and-the-ci-action.md"


def _ci() -> dict[Any, Any]:
    """Parse ci.yml; PyYAML reads the ``on:`` key as True, so put it back under ``on``."""
    data: dict[Any, Any] = yaml.safe_load(CI.read_text())
    data["on"] = data.pop(True)
    return data


def _steps() -> list[dict[str, Any]]:
    """Every step of every job in ci.yml."""
    return [step for job in _ci()["jobs"].values() for step in job["steps"]]


def test_ci_triggers_on_pull_request_and_push_to_main() -> None:
    on = _ci()["on"]

    assert "pull_request" in on
    assert on["push"]["branches"] == ["main"]


# Each CI test job and the directory its pytest step runs.
TEST_JOBS = {
    "kmctl": "packages/kmctl/tests",
    "kmaudit": "packages/kmaudit/tests",
    "repo": "tests",
}


def test_ci_per_package_jobs_run_prek_then_knowledge_then_the_tests() -> None:
    ci = _ci()
    jobs = ci["jobs"]

    assert ci["name"] == "CI"
    assert list(jobs) == [
        "decide",
        "statuses",
        "changes",
        "prek",
        "knowledge",
        "suggest",
        "kmctl",
        "kmaudit",
        "repo",
        "starter",
        "tests",
    ]
    assert "needs" not in jobs["decide"]
    assert jobs["prek"]["needs"] == "decide"
    assert jobs["suggest"]["needs"] == "decide"
    assert jobs["knowledge"]["needs"] == "prek"
    assert jobs["changes"]["needs"] == "decide"
    assert jobs["kmaudit"]["needs"] == ["knowledge", "changes"]
    assert jobs["kmctl"]["needs"] == ["knowledge", "changes"]
    for name in ["repo", "starter"]:
        assert jobs[name]["needs"] == "knowledge", name


def test_ci_knowledge_job_runs_own_check_with_full_history() -> None:
    [job] = [j for j in _ci()["jobs"].values() if {"uses": "./"} in j["steps"]]
    [checkout] = [s for s in job["steps"] if "checkout" in s.get("uses", "")]

    assert checkout["with"]["fetch-depth"] == 0


def _job_steps(name: str) -> list[dict[str, Any]]:
    """The steps of job ``name`` in ci.yml."""
    steps: list[dict[str, Any]] = _ci()["jobs"][name]["steps"]
    return steps


def _uses(steps: list[dict[str, Any]], action: str) -> int:
    """The index of the step in ``steps`` that uses ``action`` at a pinned ref."""
    [index] = [
        i for i, s in enumerate(steps) if s.get("uses", "").startswith(f"{action}@")
    ]
    return index


def test_ci_prek_job_runs_justfile_version_after_uv() -> None:
    pinned = re.search(r"prek@([\d.]+)", (ROOT / "justfile").read_text())
    steps = _job_steps("prek")
    hooks = _uses(steps, "JasperHG90/toiminnot/actions/prek")

    assert pinned
    assert _uses(steps, "astral-sh/setup-uv") < hooks
    assert steps[hooks]["with"] == {
        "prek_version": pinned.group(1),
        "python_version": "3.12",
    }


def test_ci_per_package_test_jobs_run_the_default_tier_in_their_own_directory() -> None:
    for name, directory in TEST_JOBS.items():
        steps = _job_steps(name)
        tests = steps[_uses(steps, "JasperHG90/toiminnot/actions/pytest")]

        assert tests["with"] == {
            "directory": directory,
            "markers": "not integration",
            "python_version": "3.12",
        }, name


def test_ci_aggregate_tests_job_needs_every_test_job_and_always_runs() -> None:
    """main's ruleset requires prek, knowledge and tests; a check takes its job's name, so none has a name:.

    tests runs always(), unless decide skipped the run (ADR 0081).
    """
    jobs = _ci()["jobs"]
    tests = jobs["tests"]

    assert sorted(tests["needs"]) == sorted(["decide", "changes", *TEST_JOBS])
    assert tests["if"] == "always() && needs.decide.outputs.skip != 'true'"
    for name in ["prek", "knowledge", "tests"]:
        assert "name" not in jobs[name], name


def _aggregate_exit(
    results: dict[str, str],
    changes: str = "success",
    kmaudit_changed: str = "true",
    kmctl_changed: str = "true",
) -> int:
    """Run the tests job's step with each needed job's result and the changes job's answer; return its exit code."""
    [step] = _job_steps("tests")
    env = {key: str(value) for key, value in step["env"].items()}
    assert env == {
        **{name.upper(): f"${{{{ needs.{name}.result }}}}" for name in TEST_JOBS},
        "CHANGES": "${{ needs.changes.result }}",
        "KMAUDIT_CHANGED": "${{ needs.changes.outputs.kmaudit }}",
        "KMCTL_CHANGED": "${{ needs.changes.outputs.kmctl }}",
    }
    env = {
        **{name.upper(): results[name] for name in TEST_JOBS},
        "CHANGES": changes,
        "KMAUDIT_CHANGED": kmaudit_changed,
        "KMCTL_CHANGED": kmctl_changed,
    }
    return subprocess.run(
        ["bash", "-e", "-c", step["run"]],
        env=env,
        capture_output=True,
        check=False,
    ).returncode


@pytest.mark.parametrize("result", ["failure", "skipped", "cancelled"])
@pytest.mark.parametrize("job", list(TEST_JOBS))
def test_ci_aggregate_tests_job_fails_unless_every_test_job_succeeded(
    job: str, result: str
) -> None:
    passed = dict.fromkeys(TEST_JOBS, "success")

    assert _aggregate_exit(passed) == 0
    assert _aggregate_exit({**passed, job: result}) != 0


#: What kmaudit's tests read: the package, the workspace's lock and manifest,
#: this workflow, and the two files outside the package its tests open.
KMAUDIT_PATHS = [
    "packages/kmaudit/**",
    "pyproject.toml",
    "uv.lock",
    ".github/workflows/ci.yml",
    "docs/reference/kmaudit-commands.md",
    ".okf/decisions/0043-*.md",
]


def test_ci_paths_filter_job_says_whether_kmaudit_changed() -> None:
    job = _ci()["jobs"]["changes"]
    steps = job["steps"]
    checkout = steps[_uses(steps, "actions/checkout")]
    [flt, _] = [s for s in steps if s.get("uses", "").startswith("dorny/paths-filter@")]

    assert job["needs"] == "decide"
    assert job["if"] == "needs.decide.outputs.skip != 'true'"
    assert job["permissions"] == {"contents": "read", "pull-requests": "read"}
    assert job["outputs"] == {
        "kmaudit": "${{ steps.filter.outputs.kmaudit }}",
        "kmctl": "${{ steps.kmctl.outputs.kmctl }}",
    }
    assert checkout["if"] == "github.event_name == 'push'"
    assert checkout["with"]["fetch-depth"] == 0
    assert steps.index(checkout) < steps.index(flt)
    assert flt["id"] == "filter"
    assert yaml.safe_load(flt["with"]["filters"]) == {"kmaudit": KMAUDIT_PATHS}


def test_ci_paths_filter_names_files_that_exist() -> None:
    """The two files outside the package that kmaudit's tests open (test_mcp.py, test_cli_slim.py) still exist."""
    assert ROOT.joinpath("docs/reference/kmaudit-commands.md").is_file()
    assert list(ROOT.glob(".okf/decisions/0043-*.md"))


#: The kmaudit files kmctl's tests never read: a change that touches only
#: these skips kmctl's tests. Anything else, kmaudit's pyproject.toml, apm/
#: and README.md included, runs them.
KMCTL_SKIPS = [
    "packages/kmaudit/src/**",
    "packages/kmaudit/tests/**",
    "packages/kmaudit/LICENSE",
]


def test_ci_paths_filter_kmctl_runs_unless_only_kmaudit_code_changed() -> None:
    steps = _ci()["jobs"]["changes"]["steps"]
    [_, kmctl] = [
        s for s in steps if s.get("uses", "").startswith("dorny/paths-filter@")
    ]

    assert kmctl["id"] == "kmctl"
    assert kmctl["with"]["predicate-quantifier"] == "every"
    assert yaml.safe_load(kmctl["with"]["filters"]) == {
        "kmctl": ["**", *(f"!{p}" for p in KMCTL_SKIPS)]
    }


def test_ci_kmctl_gate_runs_kmctl_only_when_its_paths_changed() -> None:
    assert _ci()["jobs"]["kmctl"]["if"] == "needs.changes.outputs.kmctl == 'true'"


@pytest.mark.parametrize(
    ("changes", "changed", "passes"),
    [
        ("success", "false", True),
        ("success", "true", False),
        ("failure", "", False),
        ("skipped", "", False),
        ("cancelled", "", False),
    ],
)
def test_ci_kmctl_gate_tests_job_passes_a_skipped_kmctl_only_when_nothing_changed(
    changes: str, changed: str, passes: bool
) -> None:
    results = {**dict.fromkeys(TEST_JOBS, "success"), "kmctl": "skipped"}

    assert (_aggregate_exit(results, changes, kmctl_changed=changed) == 0) is passes


def test_ci_both_packages_skipped_passes_only_when_neither_changed() -> None:
    results = {
        **dict.fromkeys(TEST_JOBS, "success"),
        "kmctl": "skipped",
        "kmaudit": "skipped",
    }

    assert _aggregate_exit(results, "success", "false", "false") == 0
    assert _aggregate_exit(results, "success", "true", "false") != 0
    assert _aggregate_exit(results, "success", "false", "true") != 0


def test_ci_kmaudit_gate_runs_kmaudit_only_when_its_paths_changed() -> None:
    assert _ci()["jobs"]["kmaudit"]["if"] == "needs.changes.outputs.kmaudit == 'true'"


@pytest.mark.parametrize(
    ("changes", "changed", "passes"),
    [
        ("success", "false", True),
        ("success", "true", False),
        ("failure", "", False),
        ("skipped", "", False),
        ("cancelled", "", False),
    ],
)
def test_ci_kmaudit_gate_tests_job_passes_a_skipped_kmaudit_only_when_nothing_changed(
    changes: str, changed: str, passes: bool
) -> None:
    results = {**dict.fromkeys(TEST_JOBS, "success"), "kmaudit": "skipped"}

    assert (_aggregate_exit(results, changes, changed) == 0) is passes


def _collected(*args: str) -> list[str]:
    """The test ids ``pytest --collect-only`` finds with ``args``, from the root."""
    out = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [line for line in out.splitlines() if "::" in line]


def test_ci_test_jobs_partition_what_the_gate_collects() -> None:
    """just test runs pytest at the root; CI's test jobs must split that, no more, no less."""
    recipe = re.search(
        r"^test:\n\s+(.+)$", (ROOT / "justfile").read_text(), re.MULTILINE
    )
    assert recipe and recipe[1] == "uv run pytest"

    whole = _collected()
    per_job = {}
    for name in TEST_JOBS:
        steps = _job_steps(name)
        directory = steps[_uses(steps, "JasperHG90/toiminnot/actions/pytest")]["with"][
            "directory"
        ]
        per_job[name] = _collected(directory)

    assert all(per_job.values()), {k: len(v) for k, v in per_job.items()}
    assert sum(len(ids) for ids in per_job.values()) == len(whole)
    union = [i for ids in per_job.values() for i in ids]
    assert len(set(union)) == len(union)
    assert set(union) == set(whole)
    assert any(i.startswith("packages/kmctl/") for i in whole)
    assert any(i.startswith("packages/kmaudit/") for i in whole)


def test_ci_actions_pinned_and_uv_cache_off() -> None:
    uses = [s["uses"] for s in _steps() if "uses" in s and s["uses"] != "./"]
    setup_uv = [s for s in _steps() if "setup-uv" in s.get("uses", "")]

    assert uses
    assert all(
        re.fullmatch(r"[\w-]+/[\w-]+(/[\w-]+)*@[0-9a-f]{40}", u) for u in uses
    ), uses
    assert setup_uv
    assert all(s["with"]["enable-cache"] is False for s in setup_uv)


def test_ci_knowledge_yml_gone() -> None:
    assert not (WORKFLOWS / "knowledge.yml").exists()


def test_ci_howto_quoted_workflows_exist() -> None:
    text = " ".join(HOWTO.read_text().split())
    note = re.search(r"The workflow files are quoted from (.+?)\.\s", text)
    shipped = re.search(r"This is (.+?):\s", text)

    assert note and shipped
    cited = re.findall(r"`(\.github/workflows/[\w.-]+)`", note[1] + shipped[1])
    assert cited
    assert [c for c in cited if not (ROOT / c).exists()] == []


def test_ci_prek_hooks_cover_the_gates_and_the_bundle() -> None:
    """prek, which CI runs on every tracked file, lints, formats and checks docs/ and .okf/."""
    config = yaml.safe_load((ROOT / ".pre-commit-config.yaml").read_text())
    hooks = {h["id"]: h for repo in config["repos"] for h in repo["hooks"]}

    assert hooks["ruff-check"]["entry"] == "uv run ruff check --fix"
    assert hooks["ruff-format"]["entry"] == "uv run ruff format"
    assert hooks["kmctl-check"]["entry"] == "uv run kmctl check --fix"
    assert hooks["okf-validate"]["entry"] == (
        "uv run python tests/vendor/okf/okf_validate.py .okf --strict"
    )
    assert (ROOT / "tests/vendor/okf/okf_validate.py").is_file()
