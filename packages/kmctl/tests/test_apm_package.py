"""kmctl's APM package, packages/kmctl/apm/, and the knowledge that describes it (ADR 0014, ADR 0045).

Its apm.yml names the package, carries the one release version and depends
on okf's four skill folders at a pinned commit and the two per-harness
sub-packages (ADR 0020, ADR 0079); the skills and the copies of okf's
agents sit under its .apm/, the rules, hooks and hook
scripts under its claude/ and antigravity/. The tests without a marker read
files only. The ``integration`` tests serve this tree from a local git
server and, in a scratch consumer, add kmctl's entry to apm.yml and run the
real APM 0.39.3 (which fetches okf's skills from GitHub), or fetch okf's
agents at the pinned commit.
HOME, CLAUDE_CONFIG_DIR and XDG_DATA_HOME point at scratch folders, and the
claude CLI is left off PATH, so nothing reaches the real Claude Code config.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import zipfile
from datetime import date, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Any

import httpx
import pytest
import yaml
from helpers import CORRECTION_FIX, DECISION_BAR, DECISION_LEAD, apm_install
from jsonschema import Draft202012Validator
from typer.testing import CliRunner, Result

from kmctl import antigravity, app, plugin
from kmctl.doctor import run_doctor
from kmctl.kinds import KEY_WORDS_RULE, PLAIN_RULE, schema
from kmctl.okf import front_matter
from kmctl.scaffold import BLOCK
from scripts.release import (
    APM_DOC,
    APM_FILES,
    COPIER,
    DOC_FILES,
    HOOKS,
    MANIFEST,
    SHIM,
    set_version,
)

ROOT = Path(__file__).resolve().parents[3]
PACKAGE = ROOT / "packages" / "kmctl" / "apm"
DOT_APM = PACKAGE / ".apm"
SKILLS = DOT_APM / "skills"
INSTRUCTIONS = PACKAGE / "claude" / ".apm" / "instructions"
AG_INSTRUCTIONS = PACKAGE / "antigravity" / ".apm" / "instructions"
DECISIONS = ROOT / ".okf" / "decisions"
DECISION = DECISIONS / "0014-apm-is-the-only-install-route.md"
MANIFESTO = ROOT / ".okf" / "manifesto.md"
OVERVIEW = ROOT / ".okf" / "architecture" / "overview.md"
COMMANDS = ROOT / "docs" / "reference" / "commands.md"
PAGE = ROOT / APM_DOC
INSTALL_HOW_TO = ROOT / "docs" / "how-to" / "install-the-plugin-and-the-ci-action.md"
#: The Claude Code folder of whoever runs the tests, read before any test
#: points CLAUDE_CONFIG_DIR elsewhere, to check the integration test leaves it alone.
REAL_CLAUDE = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
WATCHED = ("rules/okf-bundle.md", "agents/bundle-weaver.md", "skills/write-docs")
APM_CLI = "apm-cli==0.39.3"
#: The sha256 of okf's agents/NAME.md at plugin.OKF_COMMIT; kmctl ships copies.
OKF_AGENT_SHA256 = {
    "bundle-weaver": "69146e7ba4481c54644dbfd61ab4c68438851f9a74d2f2651216c52109a1d584",
    "event-analyzer": "c88c8bfe0ccf082407e830291e7f78e9e052683b6db19bcf27229c17ed008a77",
}
#: A shipped skill or rule naming one of okf's skills the Claude Code plugin way.
OKF_PLUGIN_NAME = re.compile(r"\bokf:([a-z-]+)")
OKF_SKILLS = ("okf", "validate", "backfill", "visualize")
FENCE = re.compile(r"^```[^\n]*\n(.*?)^```", re.MULTILINE | re.DOTALL)
SKILL_NAMES = ("decision-gaps", "write-docs")
#: The skills and agent kmctl 2.0 stopped shipping.
REMOVED = (
    "skills/architecture-review",
    "skills/audit",
    "skills/continue",
    "skills/decision-log-review",
    "skills/handoff",
    "skills/practices-review",
    "agents/kmctl-auditor.md",
)
#: kmaudit's skills and agents, which moved to kmaudit's own package.
KMAUDIT_SKILLS = ("extract-claims", "write-checks")
KMAUDIT_AGENTS = ("kmctl-claims-extractor.md", "kmctl-check-writer.md")
#: Each rule's ``paths:`` globs and the sha256 of its body as they were in
#: src/kmctl/repo_rules/ before the move into the package, or since a change
#: an ADR names (docs-layout: ADR 0022, and ADR 0032, review due lists a page
#: by commit order and when it is edited after verification; okf-bundle: ADR
#: 0031, a decision record may be draft until it is accepted;
#: diagrams-stay-current, docs-layout and okf-bundle: ADR 0011's last
#: 2026-10-19 correction, rules named by name, not a .claude/ path;
#: okf-bundle: ADR 0034, rename a concept with kmctl mv; okf-bundle: ADR 0049,
#: the log records lifecycle events only; okf-bundle: ADR 0050, drafts are
#: settled before review; okf-bundle: ADR 0055 and ADR 0056, one verify for
#: the pages a branch made due, and CI fails on a summary behind; okf-bundle:
#: ADR 0058, a draft decision does not put the summary behind; okf-bundle:
#: ADR 0059, kmctl verify takes a folder the person read in full; okf-bundle:
#: ADR 0066, kmctl writes no log; ticket kmctl-okf-indexes, kmctl check --fix
#: writes the section indexes and the clash check names its kmctl mv;
#: docs-layout and okf-bundle: ADR 0067, no kmctl verify and review due
#: compares a page with its own last commit, and ADR 0068, accept writes a
#: verified entry; okf-bundle: ADR 0069, the summary is best-effort, with no
#: ack and no freshness check; okf-bundle: ADR 0071, the decision bar and
#: accepted records keep their text; okf-bundle: ADR 0072, list the drafts a
#: pull request adds with --base, and accept one by Commit suggestion;
#: okf-bundle: ADR 0073, records are short and plain, held to length caps, and
#: a stale fact gets a dated line under one Corrections section;
#: docs-layout and okf-bundle: ADR 0075, the bookkeeping verbs are MCP
#: tools and a person accepts with kmctl accept; okf-bundle: ticket
#: decision-recall-under-the-bar, the Decisions section opens by telling an
#: agent to write a choice's draft record unasked, ahead of ADR 0071's
#: unchanged bar; okf-bundle: ADR 0079, okf's validate skill by its plain
#: name, and kmctl init, not update, writes a missing summary; docs-layout
#: and okf-bundle: ticket drop-handoffs, kmctl 2.1.0 has no handoffs, so
#: neither rule names .okf/handoffs/ or a handoff note; okf-bundle: ticket
#: decision-record-template, records follow a template with Consequences
#: subsections and Revisit when, RFC 2119 key words, a related front matter
#: field and a 500-word target; okf-bundle: ticket stable-needs-a-human-accept,
#: a draft may be pushed and is accepted on the pull request, never by a
#: hand-set status, and with no dialog the agent runs kmctl accept once the
#: author says accept in chat; docs-layout: ticket docs-duty, a change to what
#: a user sees adds or updates its docs page in the same change, #135;
#: okf-bundle: ticket superseded-records-stand-out, supersede and check --fix
#: put the superseded-by line under the title and in the description).
OLD_RULES = {
    "diagrams-stay-current": (
        [".okf/**", "src/**", "lib/**", "app/**", "pkg/**", "cmd/**"],
        "5159f6f290a95875444d035d48f5d21a5fcb37ca72f2ec1b97c68a0c05dfb073",
    ),
    "docs-layout": (
        ["docs/**", ".okf/**", "README.md"],
        "39a7b71022453813dc851992397bee0cde850f2c0bd10a8193180fcb2a5956d3",
    ),
    "manifesto-invariants": (
        [".okf/manifesto.md", "tests/**", "test/**"],
        "d887d1cfcd72f0ca7126d91a1a4bc550cdf3db9ac47f66727edebb9b207bb5a1",
    ),
    "okf-bundle": (
        [".okf/**"],
        "3aeb3fb1f2328de47b630001b6cdf8ae98000a9f9b87d41ec69ba13e3585e171",
    ),
}


def _load(path: Path) -> dict[str, Any]:
    """The YAML mapping in ``path``."""
    return yaml.safe_load(path.read_text())


def _split(text: str) -> tuple[dict[str, Any], str]:
    """The front matter and the body of a markdown file; no front matter reads as empty."""
    if not text.startswith("---\n"):
        return {}, text
    end = text.index("\n---\n", 4)
    return yaml.safe_load(text[4:end]) or {}, text[end + 5 :]


def _dev_items() -> list[str]:
    """The names of the dev rules and skills the root apm.yml installs here.

    A local entry (``./packages/kmctl/apm``) is kmctl's own package, which a
    consumer gets too, so it is not a dev item.
    """
    names = []
    for entry in _load(ROOT / "apm.yml")["dependencies"]["apm"]:
        if entry.startswith("./"):
            continue
        path = entry.partition("#")[0]
        names.append(path.rsplit("/", 1)[1].removesuffix(".instructions.md"))
    return names


# r1: the package --------------------------------------------------------------


def test_package_names_itself_and_has_a_version() -> None:
    """packages/kmctl/apm/apm.yml has a name and a version, both of which APM requires."""
    data = _load(PACKAGE / "apm.yml")

    assert data["name"] == "kmctl"
    assert isinstance(data["version"], str) and data["version"]


def test_package_depends_on_the_okf_folders_at_the_pin() -> None:
    """The dependencies are okf's four skill folders at plugin.OKF_COMMIT and the two sub-packages; not the whole okf-skills repository, and no git: parent."""
    deps = _load(PACKAGE / "apm.yml")["dependencies"]

    assert sorted(deps) == ["apm", "mcp"]
    assert deps["apm"] == [
        *(
            f"{plugin.OKF_REPO}/skills/{name}#{plugin.OKF_COMMIT}"
            for name in plugin.OKF_SKILLS
        ),
        "./claude",
        "./antigravity",
    ]
    assert plugin.OKF_SKILLS == OKF_SKILLS
    assert "parent" not in (PACKAGE / "apm.yml").read_text()


@pytest.mark.parametrize("name", plugin.OKF_AGENTS)
def test_okf_folders_agent_copies_equal_okf_at_the_pin(name: str) -> None:
    """Each copy of okf's agents in kmctl's package is byte-equal to okf's file at plugin.OKF_COMMIT, by its pinned sha256."""
    copy = DOT_APM / "agents" / f"{name}.md"

    assert hashlib.sha256(copy.read_bytes()).hexdigest() == OKF_AGENT_SHA256[name]


@pytest.mark.integration
@pytest.mark.parametrize("name", plugin.OKF_AGENTS)
def test_okf_folders_agent_pins_are_okfs_files_at_the_pin(name: str) -> None:
    """OKF_AGENT_SHA256 is the sha256 of okf's own agents/NAME.md at plugin.OKF_COMMIT, fetched from GitHub."""
    url = (
        f"https://raw.githubusercontent.com/{plugin.OKF_REPO}/{plugin.OKF_COMMIT}"
        f"/agents/{name}.md"
    )
    response = httpx.get(url, follow_redirects=True, timeout=30)

    assert response.status_code == 200, url
    assert hashlib.sha256(response.content).hexdigest() == OKF_AGENT_SHA256[name]


def test_okf_skill_names_are_the_folders_the_package_installs() -> None:
    """Shipped skills and rules name okf's skills as they install, never the plugin way (okf:NAME)."""
    shipped = [
        *SKILLS.rglob("*.md"),
        *INSTRUCTIONS.glob("*.md"),
        *AG_INSTRUCTIONS.glob("*.md"),
    ]
    found = [
        f"{p.relative_to(ROOT)}: okf:{m}"
        for p in shipped
        for m in OKF_PLUGIN_NAME.findall(p.read_text())
    ]

    assert found == []
    rule = _flat((INSTRUCTIONS / "okf-bundle.instructions.md").read_text())
    assert "okf's `validate` skill passes against it with `--strict`" in rule
    assert "validate" in plugin.OKF_SKILLS


def test_package_holds_the_skills_and_okfs_agents() -> None:
    """decision-gaps, write-docs and the copies of okf's agents sit under packages/kmctl/apm/.apm/, nothing else beside them; kmaudit's skills and the skills and agent kmctl 2.0 dropped are gone."""
    assert not [rel for rel in REMOVED if (DOT_APM / rel).exists()]
    assert sorted(p.name for p in SKILLS.iterdir()) == list(SKILL_NAMES)
    assert all((SKILLS / name / "SKILL.md").is_file() for name in SKILL_NAMES)
    assert not set(KMAUDIT_SKILLS) & {p.name for p in SKILLS.iterdir()}
    assert sorted(p.name for p in (DOT_APM / "agents").iterdir()) == sorted(
        [f"{n}.md" for n in plugin.OKF_AGENTS]
    )
    assert sorted(p.name for p in DOT_APM.iterdir()) == ["agents", "skills"]


def test_package_rules_apply_to_the_old_globs_with_the_old_bodies() -> None:
    """Each rule's applyTo is its old paths, comma-joined, and its body is unchanged."""
    found = sorted(p.name for p in INSTRUCTIONS.iterdir())
    assert found == sorted(f"{name}.instructions.md" for name in OLD_RULES)
    for name, (globs, body_sha) in OLD_RULES.items():
        meta, body = _split((INSTRUCTIONS / f"{name}.instructions.md").read_text())
        assert meta == {"applyTo": ", ".join(globs)}, name
        assert hashlib.sha256(body.encode()).hexdigest() == body_sha, name


def test_okf_bundle_rule_allows_draft_status() -> None:
    """Every okf-bundle rule copy names draft, stable and deprecated (ADR 0031)."""
    copies = (
        INSTRUCTIONS / "okf-bundle.instructions.md",
        AG_INSTRUCTIONS / "okf-bundle.instructions.md",
        ROOT / ".claude" / "rules" / "okf-bundle.md",
    )
    for path in copies:
        text = " ".join(path.read_text().split())
        assert "`status` is `stable` or `deprecated`" not in text, path
        assert "`status` is `draft`, `stable` or `deprecated`" in text, path


def test_okf_bundle_rule_says_kmctl_writes_no_log() -> None:
    """Every okf-bundle rule copy drops the lifecycle-log constraint for one saying kmctl writes no log (ADR 0066)."""
    copies = (
        INSTRUCTIONS / "okf-bundle.instructions.md",
        AG_INSTRUCTIONS / "okf-bundle.instructions.md",
        ROOT / ".claude" / "rules" / "okf-bundle.md",
    )
    for path in copies:
        text = path.read_text()
        flat = " ".join(text.split())
        assert "the-log-records-lifecycle-events-only" not in text, path
        assert "records lifecycle events" not in flat, path
        assert '<constraint name="kmctl-writes-no-log">' in text, path
        assert "No kmctl verb adds a line to `log.md`" in flat, path
        assert "Git history is the record" in flat, path
        assert "an existing `log.md` is left alone" in flat, path


#: The surfaces kmctl ships to agents and CI: the rules (Claude Code and
#: Antigravity copies), the skills and agent, the briefing, the CI script, the
#: agent's prompt and the PR comment it renders.
SHIPPED = (
    *sorted(INSTRUCTIONS.glob("*.md")),
    *sorted(AG_INSTRUCTIONS.glob("*.md")),
    *sorted(p for p in DOT_APM.rglob("*.md") if "evals" not in p.parts),
    PACKAGE.parent / "src" / "kmctl" / "briefing.py",
    ROOT / "action" / "knowledge-ci.sh",
    ROOT / "action" / "prompt.md",
    ROOT / "action" / "agent.py",
)


@pytest.mark.parametrize("path", SHIPPED, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_no_shipped_surface_names_kmctl_verify(path: Path) -> None:
    """kmctl verify is gone (ADR 0067), so nothing kmctl ships tells anyone to run it."""
    assert "kmctl verify" not in " ".join(path.read_text().split()), path


#: What named the summary ack, gone with it (ADR 0069).
SUMMARY_ACK = re.compile(r"summary ack|\.okf/\.acks|summary-current|summary behind")


@pytest.mark.parametrize("path", SHIPPED, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_no_shipped_surface_names_the_summary_ack(path: Path) -> None:
    """The summary is best-effort (ADR 0069), so nothing kmctl ships names its ack."""
    flat = " ".join(path.read_text().split())

    assert not SUMMARY_ACK.search(flat), SUMMARY_ACK.search(flat)


def test_claude_md_block_names_no_summary_ack() -> None:
    """The block kmctl init writes still asks for the summary to be kept right, with no ack."""
    flat = " ".join(BLOCK.split())

    assert not SUMMARY_ACK.search(flat), SUMMARY_ACK.search(flat)
    assert "update `.okf/summary.md` when a change makes it wrong" in flat.lower()


def test_okf_bundle_rules_say_the_summary_is_best_effort() -> None:
    """Every okf-bundle copy says to update the summary when a change makes it wrong, and nothing checks it (ADR 0069)."""
    for path in (
        INSTRUCTIONS / "okf-bundle.instructions.md",
        AG_INSTRUCTIONS / "okf-bundle.instructions.md",
        ROOT / ".claude" / "rules" / "okf-bundle.md",
    ):
        flat = " ".join(path.read_text().split())
        assert "When a change makes `.okf/summary.md` wrong, update it" in flat, path
        assert "nothing checks that it is current" in flat, path
        assert "puts the summary behind" not in flat, path
        assert "put the summary behind" not in flat, path
        assert not SUMMARY_ACK.search(flat), path


def test_okf_bundle_rules_say_accept_writes_verified() -> None:
    """Every okf-bundle copy says accept writes verified; every okf-bundle and docs-layout copy compares a page with its own last commit."""
    for folder in (INSTRUCTIONS, AG_INSTRUCTIONS):
        bundle = " ".join((folder / "okf-bundle.instructions.md").read_text().split())
        docs = " ".join((folder / "docs-layout.instructions.md").read_text().split())
        assert "leaves the concept unverified" not in bundle, folder
        assert "is written when a person accepts a decision" in bundle, folder
        assert "makes a draft `stable` and adds a `verified` entry" in bundle, folder
        assert "after the page's own last commit" in bundle, folder
        assert "after the page's own last commit changes a source" in docs, folder
        assert "newest `verified` entry" not in docs, folder


#: Every copy of the okf-bundle rule: Claude Code's, Antigravity's and this repository's.
OKF_BUNDLE_COPIES = (
    INSTRUCTIONS / "okf-bundle.instructions.md",
    AG_INSTRUCTIONS / "okf-bundle.instructions.md",
    ROOT / ".claude" / "rules" / "okf-bundle.md",
)
#: The how-to that states the decision bar for people.
BAR_HOW_TO = (
    ROOT / "docs" / "how-to" / "decide-whether-a-choice-needs-a-decision-record.md"
)
#: The decision-gaps skill and the reference its judge reads, which state the bar.
BAR_JUDGE = (
    SKILLS / "decision-gaps" / "SKILL.md",
    SKILLS / "decision-gaps" / "references" / "judging.md",
)
#: The surfaces outside the rules that say how to fix a drifted stable decision.
DRIFT_FIXES = (
    ROOT / "action" / "prompt.md",
    ROOT / "docs" / "tutorials" / "audit-your-repository-with-the-agent.md",
    INSTALL_HOW_TO,
    COMMANDS,
)


def test_okf_bundle_rules_state_the_decision_bar() -> None:
    """Every okf-bundle copy states the decision bar word for word, and OLD_RULES pins the shipped body."""
    for path in OKF_BUNDLE_COPIES:
        assert DECISION_BAR in _flat(path.read_text()), path
    _, body = _split((INSTRUCTIONS / "okf-bundle.instructions.md").read_text())
    assert hashlib.sha256(body.encode()).hexdigest() == OLD_RULES["okf-bundle"][1]


def test_okf_bundle_decisions_section_writes_the_draft_unasked() -> None:
    """Every okf-bundle copy's Decisions section opens with the lead sentence on its own line, then the bar."""
    for path in OKF_BUNDLE_COPIES:
        text = path.read_text()
        section = text[text.index("## Decisions\n\n") + len("## Decisions\n\n") :]
        assert section.splitlines()[0] == DECISION_LEAD, path
        assert _flat(section).startswith(f"{DECISION_LEAD} {DECISION_BAR}"), path


def test_okf_bundle_rules_give_the_correction_rule() -> None:
    """Every okf-bundle copy limits a Correction to one dated line per stale fact, sends a changed decision to a superseding record, and forbids rewriting."""
    for path in OKF_BUNDLE_COPIES:
        flat = _flat(path.read_text())
        assert CORRECTION_FIX in flat, path
        assert "a changed decision gets a superseding record" in flat, path
        assert "existing text is never rewritten" in flat, path


@pytest.mark.parametrize(
    "path", DRIFT_FIXES, ids=lambda p: p.relative_to(ROOT).as_posix()
)
def test_drift_fix_is_a_one_line_correction_or_a_superseding_record(
    path: Path,
) -> None:
    """The audit prompt and the docs give the rules' fix for a drifted stable decision."""
    flat = _flat(path.read_text())

    assert CORRECTION_FIX in flat, path
    assert "superseding record" in flat, path
    assert "a dated Correction section appended to it" not in flat, path
    assert "is a dated Correction section, a new draft" not in flat, path


def test_same_bar_sentence_in_the_rules_the_init_block_and_the_how_to() -> None:
    """The rules, the CLAUDE.md block kmctl init writes, the decision-gaps skill and its judge, and the how-to state one bar; none says to record each choice."""
    texts = {
        str(p): p.read_text() for p in (*OKF_BUNDLE_COPIES, *BAR_JUDGE, BAR_HOW_TO)
    }
    texts["BLOCK"] = BLOCK

    for name, text in texts.items():
        flat = _flat(text)
        assert DECISION_BAR in flat, name
        assert "record each choice" not in flat.lower(), name


def test_package_old_layout_is_gone() -> None:
    """plugin/, the marketplace file and src/kmctl/repo_rules/ no longer exist."""
    for rel in ("plugin", ".claude-plugin/marketplace.json", "src/kmctl/repo_rules"):
        assert not (ROOT / rel).exists(), rel


# r2: the one version source -----------------------------------------------------


def test_version_copies_equal_the_package() -> None:
    """The root apm.yml, the two sub-packages and the Hermes plugin.yaml carry the package's version, the one release version."""
    versions = {rel.as_posix(): str(_load(ROOT / rel)["version"]) for rel in APM_FILES}

    assert MANIFEST.as_posix() == "packages/kmctl/apm/apm.yml"
    assert versions == dict.fromkeys(
        (
            "apm.yml",
            "packages/kmctl/apm/apm.yml",
            "packages/kmctl/apm/claude/apm.yml",
            "packages/kmctl/apm/antigravity/apm.yml",
            "packages/kmctl/apm/plugin.yaml",
        ),
        versions["packages/kmctl/apm/apm.yml"],
    )


def test_version_installed_cli_matches_the_package() -> None:
    """The kmctl this tree builds reports its apm.yml's version."""
    assert version("kmctl") == str(_load(PACKAGE / "apm.yml")["version"])


def test_wheel_reports_the_set_version_and_carries_the_skills(tmp_path: Path) -> None:
    """After ``set 9.8.7`` the built wheel is 9.8.7 and holds every skill file."""
    project = tmp_path / "project"
    project.mkdir()
    for name in ("README.md", str(COPIER), str(SHIM), *map(str, APM_FILES)):
        (project / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, project / name)
    for folder in ("packages/kmctl", "docs"):
        shutil.copytree(
            ROOT / folder,
            project / folder,
            ignore=shutil.ignore_patterns("__pycache__", "tests"),
            dirs_exist_ok=True,
        )
    set_version(project, "9.8.7")
    assert {str(_load(project / rel)["version"]) for rel in APM_FILES} == {"9.8.7"}

    build = subprocess.run(
        [
            *("uv", "build", "-q", "--wheel", "-o", str(tmp_path / "dist")),
            str(project / "packages" / "kmctl"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert build.returncode == 0, build.stderr
    [wheel] = (tmp_path / "dist").glob("*.whl")
    assert wheel.name == "kmctl-9.8.7-py3-none-any.whl"
    names = set(zipfile.ZipFile(wheel).namelist())
    want = {
        f"kmctl/_skills/{p.relative_to(SKILLS).as_posix()}"
        for p in SKILLS.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    }
    assert want <= names
    assert "kmctl/_skills/write-docs/SKILL.md" in names
    dropped = tuple(
        f"kmctl/_{kind}/{name.removesuffix('.md')}"
        for kind, name in (rel.split("/") for rel in REMOVED)
    )
    assert not [n for n in names if n.startswith(dropped)]
    # kmaudit's skills and agents ship with kmaudit's package, not kmctl's wheel.
    assert not [
        n
        for n in names
        if any(f"/{s}/" in n for s in KMAUDIT_SKILLS)
        or any(n.endswith(a) for a in KMAUDIT_AGENTS)
        or "kmaudit-" in n
    ]
    # The rules travel in the wheel beside the skills and the agent.
    rules = sorted(INSTRUCTIONS.glob("*.md"))
    assert len(rules) == 4
    for path in rules:
        assert f"kmctl/_rules/{path.name}" in names
    assert not [n for n in names if "_plugin" in n or "marketplace" in n]


# r10: the repository's own rules ------------------------------------------------


def test_rule_paths_scope_to_the_apm_package() -> None:
    """No rule here scopes to plugin/ or the old apm/; the ones that did scope to packages/kmctl/apm/ instead."""
    rules = ROOT / ".claude" / "rules"
    paths = {p.stem: _split(p.read_text())[0].get("paths") for p in rules.glob("*.md")}

    assert [
        n for n, globs in paths.items() if any("plugin/" in g for g in globs or [])
    ] == []
    assert [
        n
        for n, globs in paths.items()
        if any(g.startswith("apm/") for g in globs or [])
    ] == []
    for name in (
        "skills-are-thin",
        "skills-via-skill-creator",
        "adversarial-reviews",
        "cli-version-floor",
        "diagrams-stay-current",
    ):
        assert any(g.startswith("packages/kmctl/apm/") for g in paths[name]), name
        assert "plugin/" not in (rules / f"{name}.md").read_text(), name


# r11: the decision, the manifesto and the docs ---------------------------------


def _json_ready(value: Any) -> Any:
    """``value`` as JSON carries it: PyYAML's dates and datetimes as ISO strings."""
    if isinstance(value, datetime | date):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _json_ready(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_json_ready(v) for v in value]
    return value


def _sections(text: str) -> dict[str, str]:
    """The ``##`` headings of ``text`` outside code fences, heading to body, in order."""
    found: dict[str, list[str]] = {}
    body: list[str] = []
    fence = False
    for line in text.splitlines():
        if line.startswith("```"):
            fence = not fence
        elif not fence and line.startswith("## "):
            body = found.setdefault(line[3:].strip(), [])
            continue
        body.append(line)
    return {heading: "\n".join(lines) for heading, lines in found.items()}


def _flat(text: str) -> str:
    """``text`` with every run of whitespace made one space."""
    return " ".join(text.split())


def test_docs_decision_matches_the_decision_schema() -> None:
    """The decision's front matter validates and its sections are the three-section shape it was written in, then dated corrections."""
    validator = Draft202012Validator(schema("decision"))

    errors = [
        e.message for e in validator.iter_errors(_json_ready(front_matter(DECISION)))
    ]

    assert errors == []
    sections = list(_sections(DECISION.read_text()))
    assert sections[:3] == ["Context", "Decision", "Consequences"]
    assert all(
        re.fullmatch(r"Correction, \d{4}-\d{2}-\d{2}", s) or s == "Corrections"
        for s in sections[3:]
    )
    assert front_matter(DECISION)["status"] == "stable"


def test_docs_decision_records_each_choice() -> None:
    """The record names the route, the hook, the rules, --source, --force and the old installs."""
    sections = {k: _flat(v) for k, v in _sections(DECISION.read_text()).items()}
    decision = sections["Decision"]

    for words in (
        "kmctl plugin install --harness",
        "apm install",
        "settings.json",
        "apm/.apm/instructions",
        "--source",
        "--force",
        "kmctl@kmctl",
        "apm uninstall",
        "Rejected",
    ):
        assert words in decision, words
    text = _flat(DECISION.read_text())
    for adr in ("0001", "0003", "0011", "0012", "0013"):
        assert f"ADR {adr}" in text, adr


def test_docs_superseded_records_point_at_the_new_one() -> None:
    """ADR 0013 and ADR 0003 are deprecated, with a Correction naming the new record."""
    for old in (
        "0013-kmctl-installs-through-apm-too.md",
        "0003-claude-code-plugin-first-depends-on-okf.md",
    ):
        path = DECISIONS / old
        assert front_matter(path)["status"] == "deprecated", old
        corrections = [
            body
            for heading, body in _sections(path.read_text()).items()
            if heading.startswith("Correction, ")
        ]
        assert any(DECISION.name in body for body in corrections), old


@pytest.mark.parametrize(
    ("record", "words"),
    [
        ("0001-standalone-cli-installs-its-plugin.md", "apm/apm.yml"),
        (
            "0011-kmctl-init-writes-knowledge-rules-and-a-claude-md-block-for-claude-code.md",
            "kmctl plugin install",
        ),
        ("0012-releases-come-from-ci.md", "apm/apm.yml"),
    ],
)
def test_docs_changed_records_name_what_changed(record: str, words: str) -> None:
    """ADR 0001, 0011 and 0012 each carry a 2026-10-16 Correction that names the new record."""
    path = DECISIONS / record
    sections = _sections(path.read_text())
    heading = next(
        (h for h in sections if h.startswith("Correction, 2026-10-16")), None
    )

    assert heading is not None, record
    assert DECISION.name in sections[heading], record
    assert words in _flat(sections[heading]), record
    assert front_matter(path)["status"] == "stable", record


def test_docs_manifesto_parts_name_the_apm_route() -> None:
    """The manifesto's Parts describe the APM package APM installs, then kmctl init."""
    sections = _sections(MANIFESTO.read_text())
    parts = _flat(sections["Parts"])

    assert "apm install" in parts and "kmctl init" in parts
    assert "kmctl update" not in parts
    assert "plugin patch" not in parts
    assert "APM" in parts and "ADR 0014" in parts
    assert "test_hook_scripts.py" in sections["Invariants"]


@pytest.mark.parametrize(
    "page",
    [MANIFESTO, OVERVIEW, COMMANDS, PAGE, INSTALL_HOW_TO],
    ids=lambda p: p.name,
)
def test_docs_pages_drop_the_marketplace_route(page: Path) -> None:
    """None of these pages still describes plugin/ or the claude marketplace route."""
    text = page.read_text()

    for old in (
        "plugin/",
        "marketplace.json",
        "/reload-plugins",
        "scaccogatto marketplace",
        "XDG_DATA_HOME/kmctl",
        "claude plugin install",
    ):
        assert old not in text, old


def test_docs_overview_names_the_package_and_the_hook_writer() -> None:
    """The architecture overview shows packages/kmctl/apm/.apm, settings.json and plugin.py."""
    text = OVERVIEW.read_text()
    depicts = _sections(text)["Depicts"]

    assert "packages/kmctl/apm/.apm" in text
    assert "settings.json" in text
    assert "packages/kmctl/src/kmctl/plugin.py" in depicts


def test_docs_commands_reference_names_the_install_options() -> None:
    """The commands reference documents kmctl init after apm install, and kmctl doctor, and no kmctl update."""
    text = _flat(COMMANDS.read_text())

    assert "### `kmctl update`" not in COMMANDS.read_text()
    for words in ("### `kmctl init`", "apm install", "--json", "--scope"):
        assert words in COMMANDS.read_text() or words in text, words
    assert "kmctl doctor" in text
    assert "plugin patch" not in text and "--undo" not in text


def test_docs_install_how_to_uses_the_harness_option() -> None:
    """The install how-to installs with apm install --target claude, then kmctl init, and links the APM page."""
    text = INSTALL_HOW_TO.read_text()
    commands = "\n".join(FENCE.findall(text))

    assert "apm install --target claude" in commands
    assert "kmctl init" in commands and "kmctl update" not in commands
    assert commands.index("apm install --target claude") < commands.index("kmctl init")
    assert "(install-kmctl-with-apm.md" in text


def test_docs_apm_page_says_what_a_hand_added_entry_gets() -> None:
    """The APM how-to says a hand entry gets the hook and okf's server from APM, and what it leaves out (ADR 0020)."""
    text = _flat(PAGE.read_text())
    commands = "\n".join(FENCE.findall(PAGE.read_text()))

    assert "`bundle`" in text
    assert "SessionStart" in text
    assert "kmctl update" not in text and "plugin patch" not in text
    assert "scaccogatto/okf-skills" not in commands
    assert "--trust-transitive-mcp" not in commands
    cli = commands.index("uv tool install git+https://github.com/JasperHG90/kmctl")
    assert cli < commands.index("apm install")


def test_docs_release_set_moves_the_page_cli_pin(tmp_path: Path) -> None:
    """``scripts/release.py set`` points the page's CLI line at the new tag."""
    for rel in (*APM_FILES, APM_DOC, *DOC_FILES, SHIM, COPIER, HOOKS):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, tmp_path / rel)

    set_version(tmp_path, "9.8.7")

    text = (tmp_path / APM_DOC).read_text()
    assert "JasperHG90/kmctl@v9.8.7#subdirectory=packages/kmctl\n" in text


# r9: a real consumer ----------------------------------------------------------


def _kmctl(*args: str) -> Result:
    """Run kmctl in-process with ``args``."""
    return CliRunner().invoke(app, list(args))


def _same_tree(want: Path, got: Path) -> None:
    """Assert ``got`` holds exactly the files of ``want``, byte for byte."""
    want_files = sorted(p.relative_to(want) for p in want.rglob("*") if p.is_file())
    got_files = sorted(p.relative_to(got) for p in got.rglob("*") if p.is_file())
    assert got_files == want_files, got
    for rel in want_files:
        assert (got / rel).read_bytes() == (want / rel).read_bytes(), rel


@pytest.mark.integration
def test_apm_039_consumer_gets_the_package_hook_script_and_okf_but_no_dev_items(
    consumer: Path, served: str, tmp_path: Path
) -> None:
    """APM 0.39.3 installs kmctl's entry for both harnesses, twice, then kmctl init: everything lands once, okf as four skills, and doctor passes."""
    before = {rel: (REAL_CLAUDE / rel).exists() for rel in WATCHED}

    apm_install(consumer, served, "claude,antigravity")
    apm_install(consumer, served, "claude,antigravity")

    claude, agents = consumer / ".claude", consumer / ".agents"
    for name in SKILL_NAMES:
        _same_tree(SKILLS / name, claude / "skills" / name)
    for name in plugin.OKF_AGENTS:
        assert (claude / "agents" / f"{name}.md").read_bytes() == (
            DOT_APM / "agents" / f"{name}.md"
        ).read_bytes(), name
    for name, (globs, _) in OLD_RULES.items():
        meta, body = _split((claude / "rules" / f"{name}.md").read_text())
        assert meta == {"paths": globs}, name
        assert body.lstrip("\n") == _split(
            (INSTRUCTIONS / f"{name}.instructions.md").read_text()
        )[1].lstrip("\n"), name
    for top in (claude, agents):
        assert all((top / "skills" / s / "SKILL.md").is_file() for s in OKF_SKILLS)
    assert not (agents / "plugins").exists()
    assert "enabledPlugins" not in (claude / "settings.json").read_text()
    settings = json.loads((claude / "settings.json").read_text())
    commands = [
        hook["command"]
        for group in settings["hooks"]["SessionStart"]
        for hook in group["hooks"]
    ]
    assert [c for c in commands if plugin.is_script_hook(c)] == [
        'sh "${CLAUDE_PROJECT_DIR}/.claude/hooks/claude/kmctl-briefing.sh"'
    ]
    assert not [c for c in commands if plugin.is_inline_hook(c)]
    assert (claude / "hooks" / "claude" / plugin.HOOK_SCRIPT).is_file()
    assert antigravity.kmctl_start_commands(consumer) == [
        'sh "./hooks/antigravity/kmctl-briefing.sh"'
    ]
    assert (agents / "hooks" / "antigravity" / plugin.HOOK_SCRIPT).is_file()
    assert "Stop" not in (agents / "hooks.json").read_text()
    servers = json.loads((consumer / ".mcp.json").read_text())["mcpServers"]
    assert list(servers) == ["bundle", "kmctl"]
    assert plugin.kmctl_server_current(servers["kmctl"])
    dev = set(_dev_items())
    assert len(dev) == 14  # 13 rules and the frontend-design skill
    written = [p.relative_to(consumer).parts for p in consumer.rglob("*")]
    assert [
        "/".join(parts)
        for parts in written
        if parts[0] not in {".git", "apm_modules"}
        and (set(parts[:-1]) & dev or parts[-1].split(".")[0] in dev)
    ] == []
    assert "jasperhg90/skills" not in (consumer / "apm.lock.yaml").read_text().lower()
    checks = {c.id: c for c in run_doctor(consumer).checks}
    for cid in (
        "claude.lock",
        "claude.files",
        "claude.okf-skills",
        "claude.hook",
        "claude.okf-agents",
        "claude.okf-mcp",
        "claude.kmctl-mcp",
        "antigravity.files",
        "antigravity.okf-skills",
        "antigravity.hook",
        "antigravity.okf-stop",
        "antigravity.okf-mcp",
    ):
        assert checks[cid].ok, checks[cid]
    # kmctl init ran: doctor finds its files, and nothing fails anywhere.
    assert checks["init.okf"].ok and checks["init.docs"].ok
    assert [c.id for c in checks.values() if c.status == "fail"] == []
    after = {rel: (REAL_CLAUDE / rel).exists() for rel in WATCHED}
    assert after == before, f"the install wrote into {REAL_CLAUDE}"


# apm-hands-back r1: the package split by harness --------------------------------


def _hooks(harness: str) -> dict:
    return json.loads((PACKAGE / harness / ".apm" / "hooks" / "hooks.json").read_text())


def test_split_package_declares_okf_mcp_at_the_pin() -> None:
    [server] = [
        s
        for s in _load(PACKAGE / "apm.yml")["dependencies"]["mcp"]
        if s["name"] == plugin.MCP_NAME
    ]

    # okf-skills declares its own server as bundle; one direct server of that
    # name keeps apm audit's config-consistency check passing (issue #28).
    assert plugin.MCP_NAME == "bundle"
    assert server == {
        "name": plugin.MCP_NAME,
        "registry": False,
        "transport": "stdio",
        "command": "sh",
        "args": ["-c", plugin.okf_mcp_launcher()],
    }
    okf = _load(PACKAGE / "apm.yml")["dependencies"]["apm"][0]
    assert plugin.OKF_COMMIT in okf
    assert plugin.OKF_COMMIT in server["args"][1]


def test_shared_package_declares_the_kmctl_mcp_server_at_its_release() -> None:
    """The shared package, not a harness sub-package, runs kmctl mcp by uvx at the tag of its own version."""
    data = _load(PACKAGE / "apm.yml")
    [server] = [s for s in data["dependencies"]["mcp"] if s["name"] == "kmctl"]

    assert server == {
        "name": plugin.KMCTL_MCP_NAME,
        "registry": False,
        "transport": "stdio",
        **plugin.kmctl_mcp_server(f"v{data['version']}"),
    }
    assert server["args"][1].endswith(
        f"@v{data['version']}#subdirectory=packages/kmctl"
    )
    assert server["args"][2:] == ["kmctl", "mcp"]
    for harness in ("claude", "antigravity"):
        assert "mcp" not in _load(PACKAGE / harness / "apm.yml").get("dependencies", {})


def test_hook_script_is_the_one_command_each_hooks_json_runs() -> None:
    """Invariant I1: kmctl's own hook is one SessionStart entry per harness, and it runs only the shipped script, as APM 0.39 accepts."""
    for harness in ("claude", "antigravity"):
        hooks = _hooks(harness)["hooks"]
        [group] = hooks["SessionStart"]
        [start] = group["hooks"]
        assert start["command"] == 'sh "${CLAUDE_PLUGIN_ROOT}/kmctl-briefing.sh"'
        assert start["command"] == plugin.HOOK_COMMAND
        assert "$(" not in start["command"] and "{" not in start["command"].replace(
            "${CLAUDE_PLUGIN_ROOT}", ""
        ), harness
        assert "kmctl mcp" not in json.dumps(hooks), harness
    # Neither harness gets a Stop hook from kmctl (ADR 0075).
    assert set(_hooks("claude")["hooks"]) == {"SessionStart"}
    assert set(_hooks("antigravity")["hooks"]) == {"SessionStart"}


def test_split_package_shared_part_has_no_rules_and_claude_rules_keep_their_globs() -> (
    None
):
    assert not (DOT_APM / "instructions").exists()
    for name, (globs, _) in OLD_RULES.items():
        meta, _ = _split((INSTRUCTIONS / f"{name}.instructions.md").read_text())
        assert meta == {"applyTo": ", ".join(globs)}, name


@pytest.mark.parametrize("harness", ["claude", "antigravity"])
def test_split_package_sub_package_targets_and_folders(harness: str) -> None:
    data = _load(PACKAGE / harness / "apm.yml")

    assert data["name"] == f"kmctl-{harness}"
    assert data["targets"] == [harness]
    assert sorted(p.name for p in (PACKAGE / harness / ".apm").iterdir()) == [
        "hooks",
        "instructions",
    ]
    assert sorted(
        p.name for p in (PACKAGE / harness / ".apm" / "instructions").iterdir()
    ) == sorted(f"{name}.instructions.md" for name in OLD_RULES)


def test_split_package_hooks_ship_kmctls_commands() -> None:
    claude, ag = _hooks("claude"), _hooks("antigravity")

    assert claude == antigravity.package_hooks("claude")
    [[start]] = [g["hooks"] for g in claude["hooks"]["SessionStart"]]
    assert start == plugin.hook_entry()
    assert ag == antigravity.package_hooks("antigravity")
    [[ag_start]] = [g["hooks"] for g in ag["hooks"]["SessionStart"]]
    assert ag_start["command"] == plugin.HOOK_COMMAND
    assert "Stop" not in ag["hooks"]


# apm-hands-back r2: the Antigravity rules are generated ---------------------------


def test_antigravity_rules_equal_the_generated_copies() -> None:
    from scripts import sync_antigravity_rules as sync

    assert sync.stale() == []
    for name in OLD_RULES:
        source = (INSTRUCTIONS / f"{name}.instructions.md").read_text()
        copy = (AG_INSTRUCTIONS / f"{name}.instructions.md").read_text()
        meta, body = _split(copy)
        assert body == _split(source)[1], name
        globs = meta["applyTo"].split("\\, ")
        assert globs == [f"**/{g}" for g in OLD_RULES[name][0]], name
        assert "\\," in copy or len(globs) == 1, name


def test_installed_rules_have_no_maintainer_comment_and_ask_not_to_be_edited() -> None:
    """No rule the package installs asks the user to edit it or names the script that writes it (#21, #22)."""
    rules = sorted(PACKAGE.glob("*/.apm/instructions/*.instructions.md"))

    assert len(rules) == 2 * len(OLD_RULES)
    for rule in rules:
        text = rule.read_text()
        for needle in (
            "change them to where",
            "sync_antigravity_rules",
            "Generated by",
        ):
            assert needle not in text, (rule.relative_to(ROOT), needle)


def test_antigravity_rules_check_names_a_stale_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from scripts import sync_antigravity_rules as sync

    target = tmp_path / "ag"
    shutil.copytree(AG_INSTRUCTIONS, target)
    (target / "docs-layout.instructions.md").write_text("stale\n")
    monkeypatch.setattr(sync, "TARGET", target)
    monkeypatch.setattr(sync, "ROOT", tmp_path)

    assert sync.stale() == ["docs-layout.instructions.md"]
    assert sync.main(["--check"]) == 1


# apm-hands-back r7: the decision and the docs -------------------------------------


HANDS_BACK = DECISIONS / (
    "0020-apm-installs-the-hooks-mcp-server-and-rules-kmctl-patches-the-rest.md"
)


def test_hands_back_docs_decision_lists_each_gap() -> None:
    text = " ".join(HANDS_BACK.read_text().split())

    for gap in (
        "#2990",
        'bash ".agents/hooks/okf-skills/hooks/okf-stop-check.sh"',
        "apm uninstall -g",
        "allowExecutables",
        "okf server under another name",
    ):
        assert gap in text, gap
    assert "Drop it when" in text


def test_hands_back_docs_supersede_and_amend_links() -> None:
    old = next(DECISIONS.glob("0016-*.md"))
    assert front_matter(old)["status"] == "deprecated"
    assert HANDS_BACK.name in old.read_text()
    for number in ("0014", "0015", "0018"):
        page = next(DECISIONS.glob(f"{number}-*.md"))
        assert HANDS_BACK.name in page.read_text(), number


@pytest.mark.parametrize("page", [COMMANDS, PAGE, INSTALL_HOW_TO, OVERVIEW])
def test_hands_back_docs_pages_say_apm_writes_them(page: Path) -> None:
    text = " ".join(page.read_text().split())

    for stale in (
        "Merges one SessionStart hook",
        "merges one SessionStart hook",
        "plugins/kmctl/rules",
        "kmctl-okf-stop",
        "declares `okf-bundle` in `.mcp.json`",
    ):
        assert stale not in text, (page.name, stale)


def test_antigravity_rules_pre_commit_hook_regenerates_them() -> None:
    """A pre-commit hook runs the generator when a rule under packages/kmctl/apm/ or the script is staged."""
    config = yaml.safe_load((ROOT / ".pre-commit-config.yaml").read_text())
    hooks = [h for repo in config["repos"] for h in repo["hooks"]]
    [hook] = [h for h in hooks if h["id"] == "sync-antigravity-rules"]

    assert hook["entry"] == "uv run python -m scripts.sync_antigravity_rules"
    assert hook["pass_filenames"] is False
    pattern = re.compile(hook["files"])
    for path in (
        "packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md",
        "packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md",
        "scripts/sync_antigravity_rules.py",
    ):
        assert pattern.search(path), path
    for path in (
        "packages/kmctl/apm/.apm/skills/audit/SKILL.md",
        "apm/claude/.apm/instructions/okf-bundle.instructions.md",
    ):
        assert not pattern.search(path), path


def test_antigravity_rules_sync_reads_and_writes_the_moved_package() -> None:
    """The generator reads the Claude rules and writes the copies under packages/kmctl/apm/, not apm/."""
    from scripts import sync_antigravity_rules as sync

    assert sync.SOURCE == INSTRUCTIONS
    assert sync.TARGET == AG_INSTRUCTIONS
    assert sync.SOURCE.is_dir() and sync.TARGET.is_dir()


# drop-summary-nudge r1: kmctl ships no hook after a tool call --------------------


@pytest.mark.parametrize("harness", ["claude", "antigravity"])
def test_package_ships_no_post_tool_use_hook(harness: str) -> None:
    hooks = json.loads(
        (PACKAGE / harness / ".apm" / "hooks" / "hooks.json").read_text()
    )["hooks"]
    assert "PostToolUse" not in hooks
    assert "SessionStart" in hooks


# Short decisions: one plain-language rule, one Corrections section -----------


def _new_decision_text(tmp_path: Path) -> str:
    """The text of a decision the new tool's writer puts into a fresh bundle."""
    from kmctl.concepts import new_concept

    assert CliRunner().invoke(app, ["init", "--path", str(tmp_path)]).exit_code == 0
    made = new_concept(tmp_path, "decision", "Use a queue", "Why.", draft=False)
    return (tmp_path / made.path).read_text()


def test_plain_language_rule_in_every_okf_bundle_copy_and_the_template(
    tmp_path: Path,
) -> None:
    """Every okf-bundle copy and the decision template carry the same plain-language rule sentences and the shape."""
    template = _flat(_new_decision_text(tmp_path))

    assert PLAIN_RULE in template
    for path in OKF_BUNDLE_COPIES:
        flat = _flat(path.read_text())
        assert '<constraint name="records-follow-the-template">' in path.read_text()
        assert PLAIN_RULE in flat, path
        assert KEY_WORDS_RULE in flat, path
        assert "The title is the decision as a sentence." in flat, path
        assert "Its front matter's `related` lists the ADRs" in flat, path
        assert (
            "`### What becomes easier`, `### What becomes harder` and "
            "`### Risks we accept`" in flat
        ), path
        assert "Revisit when holds one to three bullets" in flat, path
        assert "Aim for 500 words in the body, a target and not a limit" in flat, path
        assert "`## Supersedes` and `## Corrections` do not count" in flat, path
        assert "its `### Who this affects` names" in flat, path
        assert "body over 500 words or a `description` over 25" in flat, path
        assert "and again over 700 or 40, failing only with `--strict`" in flat, path
        assert "an edit to an existing record is never checked" in flat, path


#: The surfaces that tell a reader how to fix a stale fact in an accepted record.
CORRECTION_SURFACES = (*OKF_BUNDLE_COPIES, *DRIFT_FIXES, BAR_HOW_TO)


@pytest.mark.parametrize(
    "path", CORRECTION_SURFACES, ids=lambda p: p.relative_to(ROOT).as_posix()
)
def test_corrections_section_is_a_dated_line_on_every_surface(path: Path) -> None:
    """The rules, the audit prompt and the docs give a stale fact a dated line under ## Corrections, never a new dated heading."""
    flat = _flat(path.read_text())

    assert CORRECTION_FIX in flat, path
    assert "`## Correction, YYYY-MM-DD` section" not in flat, path
    assert "dated Correction section" not in flat, path


def test_corrections_section_order_in_the_rules() -> None:
    """Every okf-bundle copy puts Supersedes, then Corrections, after the template's sections, with the dated line form."""
    for path in OKF_BUNDLE_COPIES:
        flat = _flat(path.read_text())
        assert (
            "Decision (with the rejected alternatives), Consequences and Revisit "
            "when, then, only when needed, `## Supersedes` and `## Corrections`, "
            "in that order" in flat
        ), path
        assert "`- YYYY-MM-DD: <fact>.`" in flat, path


def test_corrections_section_in_the_init_block_and_the_template(tmp_path: Path) -> None:
    """The CLAUDE.md block and the decision template name ## Corrections, not a dated Correction heading."""
    block, template = _flat(BLOCK), _flat(_new_decision_text(tmp_path))

    assert "a dated line under `## Corrections`" in block
    assert "Correction, YYYY-MM-DD" not in block
    assert "a dated line under ## Corrections: - YYYY-MM-DD: <fact>." in template


# kmctl-mcp-server: the rules route agents to the MCP tools -------------------------

#: okf's tools that search and read knowledge, and kmctl's that write it.
OKF_READ_TOOLS = ("search_concepts", "read_concept", "get_neighbors")
KMCTL_WRITE_TOOLS = ("new", "check", "mv", "supersede")


@pytest.mark.parametrize(
    "path", OKF_BUNDLE_COPIES, ids=lambda p: p.relative_to(ROOT).as_posix()
)
def test_okf_bundle_routing_names_the_read_and_write_tools(path: Path) -> None:
    """Every okf-bundle copy sends reads to okf's tools, open drafts to decisions, writes and accepts to kmctl's tools."""
    flat = _flat(path.read_text())

    for tool in (*OKF_READ_TOOLS, "decisions", *KMCTL_WRITE_TOOLS, "accept"):
        assert f"`{tool}`" in flat, (path, tool)
    assert "okf's MCP tools" in flat and "kmctl's MCP tools" in flat
    assert "call kmctl's `accept` tool" in flat
    assert "commit suggestion" in flat.lower()


@pytest.mark.parametrize(
    "path", OKF_BUNDLE_COPIES, ids=lambda p: p.relative_to(ROOT).as_posix()
)
def test_okf_bundle_rule_push_a_draft_no_dialog(path: Path) -> None:
    """Each okf-bundle copy says a draft may be pushed and is accepted on the pull request, never by a hand-set status, and gives the no-dialog CLI fallback."""
    flat = _flat(path.read_text())

    assert "You may push a draft and open the pull request" in flat, path
    assert "fails only once the pull request is ready for review" in flat, path
    assert "Never set `status` by hand" in flat, path
    assert (
        "run `kmctl accept <number>` yourself, but only once the author has said accept in chat"
        in flat
    ), path
    assert "Never run `kmctl accept` for them" not in flat, path


def test_okf_bundle_routing_is_the_same_in_both_shipped_copies() -> None:
    """The Antigravity copy carries the Claude copy's routing word for word, since sync writes it."""
    claude = _split((INSTRUCTIONS / "okf-bundle.instructions.md").read_text())[1]
    ag = _split((AG_INSTRUCTIONS / "okf-bundle.instructions.md").read_text())[1]

    assert claude == ag
    assert "## Tools" in claude


def test_hook_script_package_folders_each_carry_the_license() -> None:
    """Each package folder and skill folder ships the repository's LICENSE, so APM 0.39.3 writes none.

    APM copies the repository's LICENSE into a folder package or skill that
    lacks one after it records the package's content hash, so every later
    apm install of kmctl from git failed with a content hash mismatch.
    """
    license_text = (ROOT / "LICENSE").read_bytes()
    folders = [
        PACKAGE,
        PACKAGE / "claude",
        PACKAGE / "antigravity",
        *(p for p in SKILLS.iterdir() if p.is_dir()),
    ]

    assert [f for f in folders if (f / "LICENSE").read_bytes() != license_text] == []


#: The write-docs skill as the package ships it.
WRITE_DOCS = PACKAGE / ".apm" / "skills" / "write-docs"


def test_write_docs_trigger_leads_with_a_user_facing_change() -> None:
    """write-docs fires on a change to what a user sees before it fires on a request, and an eval tests that case (#135)."""
    meta, _ = _split((WRITE_DOCS / "SKILL.md").read_text())
    description = " ".join(meta["description"].split())

    proactive = description.find(
        "when a change alters what someone using the project sees"
    )
    request = description.find("whenever someone asks")
    assert proactive != -1, description
    assert request == -1 or proactive < request, description
    evals = json.loads((WRITE_DOCS / "evals" / "evals.json").read_text())["evals"]
    unasked = [e for e in evals if e.get("trigger") == "proactive"]
    assert unasked, "no eval is a code change with no docs request"
    for case in unasked:
        assert "doc" not in case["prompt"].lower(), case["prompt"]


def test_docs_layout_names_both_failures() -> None:
    """Both copies of docs-layout's same-change constraint name a page with no feature and a feature with no page (#135)."""
    for folder in (INSTRUCTIONS, AG_INSTRUCTIONS):
        flat = _flat((folder / "docs-layout.instructions.md").read_text())
        assert "a user page about a feature that does not exist yet" in flat, folder
        assert "a feature a user can see with no page" in flat, folder
