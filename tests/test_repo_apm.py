"""This repository installs its upstream rules and skills with APM.

apm.yml lists them, the rules pinned to one jasperhg90/skills commit and
each skill to its own source commit, plus kmctl's own package from its
folder here, and apm.lock.yaml records what `apm install` resolved. These
tests read those files and the installed rules; they make no network calls.
"""

import hashlib
import json
import re
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]

#: The jasperhg90/skills commit every apm.yml entry is pinned to. It must be
#: the commit that merges https://github.com/JasperHG90/skills/pull/139, which
#: adds this repository's Test tiers text to python-testing. To repin: change
#: it here and in apm.yml, then rerun `apm install`.
PINNED = "7a5e072ae8aad76caa9c13645317347c64cce729"

SOURCE = "jasperhg90/skills"

RULES = {
    "async-python",
    "dependency-choice",
    "httpx-for-http",
    "interface-audience",
    "plain-language",
    "pre-existing-issues",
    "prompts-may-code-must",
    "pydantic-boundaries",
    "python-docstrings",
    "python-testing",
    "python-type-hints",
    "uv-installer",
    "prek-code-quality",
}

#: Each skill's apm.yml path and the commit it is pinned to. To repin: change
#: it here and in apm.yml, then rerun `apm install`.
SKILLS = {
    "anthropics/skills/skills/frontend-design": "2c5958ecac7cee2b583967a2c4981d0f4a75c579",
}

#: Packages installed from a folder in this repository, so they carry no pin:
#: kmctl's own package, which brings its skills, audit agent and MCP servers.
LOCAL = {"./packages/kmctl/apm"}

#: sha256 of the AGENTS.md guidelines text as it stood between its old markers.
GUIDELINES_SHA256 = "a16a4f36531df0ecc8b4f64b6d1dcf04148dcf181bbe794ac4254faec6fb2984"


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text())


def _manifest() -> dict:
    return _load(ROOT / "apm.yml")


def _entries() -> list[str]:
    return _manifest()["dependencies"]["apm"]


def _split(entry: str) -> tuple[str, str]:
    path, _, ref = entry.partition("#")
    return path, ref


def test_manifest_lists_every_rule_and_skill() -> None:
    paths = {_split(e)[0] for e in _entries()}
    want = {f"{SOURCE}/rules/{r}.instructions.md" for r in RULES} | set(SKILLS) | LOCAL
    assert paths == want


def test_manifest_pins_every_entry() -> None:
    unpinned = [
        e
        for e in _entries()
        if e not in LOCAL and _split(e)[1] != SKILLS.get(_split(e)[0], PINNED)
    ]
    assert not unpinned, f"entries not pinned to their commit: {unpinned}"


def test_manifest_targets_claude() -> None:
    assert _manifest()["targets"] == ["claude"]


def test_manifest_lock_pins_commit_and_hashes() -> None:
    lock = yaml.safe_load((ROOT / "apm.lock.yaml").read_text())
    # A local package's own dependencies resolve under it (depth 2) and are
    # pinned by its apm.yml, not this one; the lock must hold those pins.
    top = [d for d in lock["dependencies"] if "depth" not in d]
    local = [d for d in top if d.get("source") == "local"]
    remote = [d for d in top if d.get("source") != "local"]
    assert sorted(d["local_path"] for d in local) == sorted(LOCAL)
    assert len(remote) == len(RULES) + len(SKILLS)
    for dep in remote:
        path = f"{dep['repo_url']}/{dep.get('virtual_path')}"
        assert dep["resolved_commit"] == SKILLS.get(path, PINNED), dep
        hashes = dep.get("deployed_file_hashes") or {}
        assert hashes, f"{dep.get('virtual_path')} has no file hashes"
        assert all(re.fullmatch(r"sha256:[0-9a-f]{64}", h) for h in hashes.values())
    for path in LOCAL:
        pins = dict(
            _split(e) for e in _load(ROOT / path / "apm.yml")["dependencies"]["apm"]
        )
        nested = [
            d
            for d in lock["dependencies"]
            if d.get("resolved_by") == f"_local/{Path(path).name}"
            and d.get("resolved_commit")
        ]
        assert nested, f"no pinned dependency of {path} in the lock"
        for dep in nested:
            # A folder dependency's pin is keyed by its repository and folder.
            key = "/".join(filter(None, (dep["repo_url"], dep.get("virtual_path"))))
            assert dep["resolved_commit"] == pins[key], dep


def test_mcp_json_runs_the_package_kmctl_server() -> None:
    """.mcp.json runs the kmctl MCP server kmctl's package declares, at the same tag."""
    servers = json.loads((ROOT / ".mcp.json").read_text())["mcpServers"]
    package = _load(ROOT / "packages/kmctl/apm/apm.yml")
    declared = next(
        s for s in package["dependencies"]["mcp"] if s.get("name") == "kmctl"
    )

    assert servers["kmctl"]["args"] == declared["args"]


def test_no_aim_files() -> None:
    assert not (ROOT / "aim.toml").exists()
    assert not (ROOT / "aim.lock.toml").exists()


def test_no_aim_in_agents_md() -> None:
    text = (ROOT / "AGENTS.md").read_text()
    assert "aim:" not in text
    assert "auto-generated by" not in text


def test_no_aim_guidelines_text_unchanged() -> None:
    """The guidelines block, once a marker region, keeps its text."""
    text = (ROOT / "AGENTS.md").read_text()
    start = text.index("Behavioral guidelines to reduce common LLM coding mistakes.")
    end = text.index("rather than after mistakes.\n", start) + len(
        "rather than after mistakes.\n"
    )
    digest = hashlib.sha256(text[start:end].encode()).hexdigest()
    assert digest == GUIDELINES_SHA256


def test_no_aim_named_in_tracked_files() -> None:
    """No tracked file outside .loop/ names aim as the manager of its files.

    A prototype's raw results under ``.okf/prototypes/*/results/`` are left
    out: they record the repository's history, which names the files aim
    managed before the switch to APM.
    """
    listed = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.split()
    this = Path(__file__).relative_to(ROOT).as_posix()
    pattern = re.compile(
        r"agent-integrations-manager|aim\.(lock\.)?toml|aim-managed|\baim:|by aim\b",
        re.IGNORECASE,
    )
    found = []
    for name in listed:
        path = ROOT / name
        if (
            name.startswith(".loop/")
            or re.match(r"\.okf/prototypes/[^/]+/results/", name)
            or name == this
            or not path.is_file()
        ):
            continue
        try:
            text = path.read_text()
        except UnicodeDecodeError:
            continue
        found += [f"{name}: {m.group(0)}" for m in pattern.finditer(text)]
    assert not found, found


def test_python_testing_kept_tiers() -> None:
    text = (ROOT / ".claude" / "rules" / "python-testing.md").read_text()
    assert re.search(r"^## Test tiers", text, re.MULTILINE)
    for name in (
        "measure-before-marking",
        "run-your-own-test",
        "every-tier-runs-somewhere",
    ):
        assert f'<constraint name="{name}">' in text, name


def test_rules_managed_from_apm() -> None:
    text = (ROOT / "tests" / "test_rules.py").read_text()
    assert "apm.yml" in text
    assert not re.search(r"\baim\b", text, re.IGNORECASE)
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert not re.search(r"\baim\b", pyproject, re.IGNORECASE)


#: Each folder of kmctl's local APM package and where apm install deploys it here.
DEPLOYED = [
    *(
        (f"packages/kmctl/apm/.apm/skills/{name}", f".claude/skills/{name}")
        for name in ("decision-gaps", "write-docs")
    ),
    (
        "packages/kmctl/apm/claude/.apm/instructions",
        ".claude/hooks/claude/.apm/instructions",
    ),
]


def _tree(root: Path) -> dict[str, bytes]:
    """Every file under ``root``, by its path relative to ``root``, with its bytes."""
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in sorted(root.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    }


@pytest.mark.parametrize(("source", "deployed"), DEPLOYED)
def test_deployed_copy_matches_its_source(source: str, deployed: str) -> None:
    """A change to the package's skill or rule source redeploys this repo's copy in the same change.

    The release workflow runs apm install, which refuses a deployed file that
    differs from what it last wrote; a stale copy fails the release. Fix it
    with apm install (move the stale copy aside first).
    """
    assert _tree(ROOT / deployed) == _tree(ROOT / source), (
        f"{deployed} differs from {source}: run apm install"
    )
