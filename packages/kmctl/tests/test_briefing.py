import json
import os
import re
import shutil
import subprocess
import sys
import time
from importlib.metadata import version
from pathlib import Path

import pytest
from helpers import ROOT, plain
from typer.testing import CliRunner, Result

from kmctl import app, plugin
from kmctl.briefing import ROUTING, RULES, TOKEN_BUDGET, estimate_tokens
from kmctl.concepts import new_concept
from kmctl.docs import new_doc
from kmctl.review_due import review_due
from kmctl.scaffold import scaffold


@pytest.fixture(autouse=True)
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A scratch HOME and Claude config folder, so the user's own install never shows in a briefing."""
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home / ".claude"))
    return home


def _invoke(*args: str) -> Result:
    return CliRunner().invoke(app, list(args))


def _repo(root: Path) -> Path:
    """A repository with a bundle."""
    scaffold(root)
    return root


def _briefing(root: Path, *args: str) -> Result:
    return _invoke("briefing", "--path", str(root), *args)


def test_briefing_has_three_parts(tmp_path: Path) -> None:
    out = _briefing(_repo(tmp_path)).stdout

    assert "Knowledge in this repository" in out
    assert "Verbs:" in out
    assert "due-is-a-lead" in out


#: The briefing's rules line before consumer-surfaces, which named Claude Code's folder alone.
OLD_RULES_LINE = "- Skills do repeatable tasks; .claude/rules/ holds the rules for writing knowledge."


def test_briefing_rules_line_names_no_one_harness_folder(tmp_path: Path) -> None:
    """The rules line names no harness's folder, and is no longer than the line it replaced (#23, I3)."""
    out = _briefing(_repo(tmp_path)).stdout
    [line] = [
        x for x in out.splitlines() if x.startswith("- Skills do repeatable tasks")
    ]

    assert ".claude/rules/ holds" not in out
    for folder in (".claude/rules/", ".agents/rules/", ".opencode/rules/"):
        assert folder not in line, folder
    assert "rules" in line
    assert len(line) <= len(OLD_RULES_LINE)


def test_briefing_says_how_to_renumber(tmp_path: Path) -> None:
    """The briefing maps "Renumber this to NNNN" and CI's clash comment to check with fix and base, or mv."""
    flat = " ".join(_briefing(_repo(tmp_path)).stdout.split())

    assert '"Renumber this to NNNN"' in flat
    assert "check with fix and base" in flat
    assert "mv to the number the person names" in flat


def test_briefing_routes_decisions_by_the_decision_bar(tmp_path: Path) -> None:
    """The briefing's decisions/ line names the bar, not one record per choice."""
    out = _briefing(_repo(tmp_path)).stdout
    flat = " ".join(out.split())

    assert (
        "decisions/ records choices on how the team builds that no lint enforces"
        in flat
    )
    assert "records each choice" not in flat


def test_briefing_new_tool_writes_a_draft_unasked(tmp_path: Path) -> None:
    """The briefing's Verbs line says to write a draft decision with new, unasked, when a choice meets the bar."""
    flat = " ".join(_briefing(_repo(tmp_path)).stdout.split())

    assert (
        "write with kmctl's tools new (a draft decision unasked when a choice"
        " meets the bar;" in flat
    )


def test_briefing_lead_rule_follows_review_due() -> None:
    """The lead rule names what review due lists, not a missing verified entry (ADR 0067)."""
    name, text = RULES[0]

    assert name == "due-is-a-lead"
    assert "review_due tool" in text and "lead to check, not a fact" in text
    assert "unverified" not in name and "no verified entry" not in text


def test_briefing_superseded_rule_names_the_top_line(tmp_path: Path) -> None:
    """The briefing says a deprecated record is replaced and to act on the one its top line names, in 80 characters."""
    [text] = [text for name, text in RULES if name == "superseded"]
    line = f"- superseded: {text}"

    assert "deprecated" in text and "top line" in text
    assert len(line) <= 80, len(line)
    assert line in _briefing(_repo(tmp_path)).stdout.splitlines()
    assert TOKEN_BUDGET == 500


def test_briefing_token_budget(tmp_path: Path) -> None:
    out = _briefing(_repo(tmp_path)).stdout

    assert estimate_tokens(out) < TOKEN_BUDGET, estimate_tokens(out)


def test_briefing_token_budget_worst_case(tmp_path: Path) -> None:
    """Setup first with the docs note, every skill and the full routing still fit TOKEN_BUDGET."""
    repo = _repo(tmp_path)
    new_concept(repo, "practice", "Retry flaky calls", "Retry them.")

    out = _briefing(repo).stdout

    assert out.splitlines()[1].startswith("Setup first:")
    assert "no page in docs/ yet" in out
    assert estimate_tokens(out) < TOKEN_BUDGET, estimate_tokens(out)


def test_briefing_verbs_name_new_kind_doc_with_its_trigger(tmp_path: Path) -> None:
    """The Verbs line names new with kind doc, the four Diataxis types and when to write one (#135, ADR 0027)."""
    flat = " ".join(_briefing(_repo(tmp_path)).stdout.split())
    verbs = flat[flat.index("Verbs:") :]

    assert "kind doc" in verbs
    for kind in ("tutorial", "how-to", "reference", "explanation"):
        assert kind in verbs, kind
    assert "when a change alters what a user sees" in verbs


def test_briefing_write_docs_line_is_its_hand_written_summary(tmp_path: Path) -> None:
    """The write-docs line is the skill's metadata.summary, whole, not a clipped description."""
    out = _briefing(_repo(tmp_path)).stdout
    [line] = [x for x in out.splitlines() if x.startswith("- write-docs:")]

    assert not line.endswith("..."), line
    assert "when a change alters what a user sees" in line


def test_skill_summary_prefers_metadata_summary(tmp_path: Path) -> None:
    from kmctl.briefing import _skill_summary

    skill = tmp_path / "SKILL.md"
    skill.write_text(
        "---\nname: x\ndescription: " + " ".join(["word"] * 30) + "\n"
        "metadata:\n  summary: Do the one thing, when it matters.\n---\n"
    )

    assert _skill_summary(skill) == "Do the one thing, when it matters."


@pytest.mark.parametrize("shape", ["grown", "fresh", "with-page"])
def test_briefing_docs_setup_note(tmp_path: Path, shape: str) -> None:
    """The setup line notes a missing docs side, softly, only once the bundle has grown past init with no Diataxis page."""
    repo = _repo(tmp_path)
    if shape != "fresh":
        new_concept(repo, "practice", "Retry flaky calls", "Retry them.")
    if shape == "with-page":
        new_doc(repo, "how-to", "Install the tool", "How to install it.")

    line = _briefing(repo).stdout.splitlines()[1]
    setup = json.loads(_briefing(repo, "--json").stdout)["setup"]

    note = (
        "Docs: no page in docs/ yet; write one when a change alters what a user sees."
    )
    assert (note in line) is (shape == "grown"), line
    assert setup["docs_unstarted"] is (shape == "grown")


def test_briefing_rules_are_not_in_the_rule_files() -> None:
    """The briefing repeats no constraint the package's rules already put in .claude/rules/."""
    instructions = (
        Path(__file__).resolve().parents[3]
        / "packages"
        / "kmctl"
        / "apm"
        / "claude"
        / ".apm"
        / "instructions"
    )
    written = " ".join(
        " ".join(p.read_text().split()) for p in sorted(instructions.glob("*.md"))
    )
    assert written
    for name, text in RULES:
        assert f'name="{name}"' not in written, name
        assert text not in written, name


def test_briefing_empty_repository(tmp_path: Path) -> None:
    result = _briefing(tmp_path)

    assert result.exit_code == 0
    assert "kmctl init" in result.stdout


def test_briefing_writes_nothing(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}

    _briefing(root)
    _briefing(root, "--json")

    assert {p: p.read_bytes() for p in root.rglob("*") if p.is_file()} == before


def test_briefing_json(tmp_path: Path) -> None:
    data = json.loads(_briefing(_repo(tmp_path), "--json").stdout)

    assert {"routing", "setup", "rules", "skills"} <= data.keys()


def _due_repo(root: Path) -> Path:
    """``_repo`` with the manifesto past its stale_after, so review_due lists it."""
    _repo(root)
    manifesto = root / ".okf/manifesto.md"
    manifesto.write_text(
        manifesto.read_text().replace(
            "\n---\n", "\nstale_after: 2020-01-01T00:00:00Z\n---\n", 1
        )
    )
    due = review_due(root)
    assert due.due, due
    return root


def test_briefing_shows_no_due_count(tmp_path: Path) -> None:
    """Review due is on demand: the briefing carries no due count, in text or JSON."""
    root = _due_repo(tmp_path)

    out = _briefing(root).stdout
    data = json.loads(_briefing(root, "--json").stdout)

    assert "State:" not in out and not re.search(r"\d+ \w* ?due", out)
    assert not [key for key in data if "due" in key or key == "state"]


def test_briefing_module_does_not_call_review_due() -> None:
    """briefing.py neither imports nor calls review_due, so a session start never runs it."""
    import ast
    import importlib

    source = importlib.import_module("kmctl.briefing").__file__
    assert source
    tree = ast.parse(Path(source).read_text())
    imports = [
        node.module
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module
    ]
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}

    assert "kmctl.review_due" not in imports
    assert "review_due" not in names


def test_briefing_help_says_nothing_due() -> None:
    """kmctl briefing --help describes the briefing without a due count."""
    out = " ".join(_invoke("briefing", "--help").stdout.split())

    assert "Print the session briefing" in out
    assert "due" not in out


def _skill_names(skills_dir: Path) -> list[str]:
    return sorted(p.name for p in skills_dir.iterdir() if p.is_dir())


def test_briefing_names_every_skill(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    out = _briefing(_repo(root)).stdout
    names = _skill_names(plugin.skills_dir())

    assert names
    assert [n for n in names if f"- {n}:" not in out] == []


def test_briefing_skills_are_read_at_run_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    copy = tmp_path / "skills"
    shutil.copytree(plugin.skills_dir(), copy)
    extra = copy / "extra-skill"
    extra.mkdir()
    (extra / "SKILL.md").write_text(
        "---\nname: extra-skill\ndescription: Do one extra thing. Use when asked.\n---\n"
    )
    monkeypatch.setattr(plugin, "skills_dir", lambda: copy)
    root = tmp_path / "repo"
    root.mkdir()

    out = _briefing(_repo(root)).stdout

    assert "- extra-skill: Do one extra thing." in out
    assert [n for n in _skill_names(copy) if f"- {n}:" not in out] == []


def test_briefing_unchanged_by_the_seeded_files(tmp_path: Path) -> None:
    """The agent-file block and first decision init writes leave the briefing's text alone."""
    seeded, plain = tmp_path / "seeded", tmp_path / "plain"
    seeded.mkdir()
    assert _invoke("init", "--path", str(seeded)).exit_code == 0
    for rel in (
        "docs/README.md",
        ".okf/index.md",
        ".okf/manifesto.md",
        ".okf/summary.md",
    ):
        (plain / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(seeded / rel, plain / rel)
    assert (seeded / "CLAUDE.md").is_file()

    with_seed = json.loads(_briefing(seeded, "--json").stdout)
    without = json.loads(_briefing(plain, "--json").stdout)

    for key in ("routing", "rules", "skills"):
        assert with_seed[key] == without[key], key
    assert [r["name"] for r in with_seed["rules"]] == ["due-is-a-lead", "superseded"]


def test_briefing_setup_after_init_puts_the_scaffold_first(tmp_path: Path) -> None:
    assert _invoke("init", "--path", str(tmp_path)).exit_code == 0

    out = _briefing(tmp_path).stdout
    setup = json.loads(_briefing(tmp_path, "--json").stdout)["setup"]

    assert out.splitlines()[1] == (
        "Setup first: manifesto not written; no architecture pages. "
        "Ask the user to fill these in with you now."
    )
    assert setup == {
        "initialized": True,
        "manifesto_written": False,
        "architecture_detailed": False,
        "docs_unstarted": False,
    }


def test_briefing_setup_done(tmp_path: Path) -> None:
    assert _invoke("init", "--path", str(tmp_path)).exit_code == 0
    manifesto = tmp_path / ".okf/manifesto.md"
    manifesto.write_text(
        manifesto.read_text().replace(
            "## What this is for\n", "## What this is for\n\nA test repository.\n"
        )
    )
    architecture = tmp_path / ".okf/architecture"
    architecture.mkdir()
    (architecture / "index.md").write_text("# Architecture\n")
    assert "no architecture pages" in _briefing(tmp_path).stdout
    (architecture / "overview.md").write_text("# Overview\n")
    new_doc(tmp_path, "how-to", "Install the tool", "How to install it.")

    out = _briefing(tmp_path).stdout

    assert out.splitlines()[1] == (
        "Setup: kmctl initialized, manifesto written, architecture detailed."
    )


def test_briefing_setup_without_init(tmp_path: Path) -> None:
    out = _briefing(tmp_path).stdout
    setup = json.loads(_briefing(tmp_path, "--json").stdout)["setup"]

    assert out.splitlines()[1] == (
        "Setup first: kmctl is not initialized. Ask the user to run kmctl "
        "init, then write the manifesto and architecture with you."
    )
    assert not any(setup.values())


def test_briefing_setup_without_a_manifesto(tmp_path: Path) -> None:
    (tmp_path / ".okf").mkdir()

    assert "manifesto not written" in _briefing(tmp_path).stdout


def test_briefing_setup_reads_crlf_front_matter(tmp_path: Path) -> None:
    assert _invoke("init", "--path", str(tmp_path)).exit_code == 0
    manifesto = tmp_path / ".okf/manifesto.md"
    manifesto.write_bytes(manifesto.read_bytes().replace(b"\n", b"\r\n"))

    assert "manifesto not written" in _briefing(tmp_path).stdout


# The summary: where to start (ADR 0027), and no freshness state (ADR 0069) ----


def _git(root: Path, *args: str) -> None:
    env = os.environ | {
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.com",
    }
    subprocess.run(["git", *args], cwd=root, env=env, check=True, capture_output=True)


def _git_repo(root: Path) -> Path:
    """``_repo`` as a git repository with everything committed."""
    _git(root, "init", "-q", "-b", "main")
    _repo(root)
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "init")
    return root


def test_briefing_starts_at_the_summary(tmp_path: Path) -> None:
    out = " ".join(_briefing(_repo(tmp_path)).stdout.split())

    assert "Start at .okf/summary.md." in out
    assert ".okf/index.md" not in out


def test_briefing_without_a_summary_starts_at_the_index(tmp_path: Path) -> None:
    """A bundle that never ran kmctl update has no summary: the briefing names the index."""
    root = _repo(tmp_path)
    (root / ".okf" / "summary.md").unlink()

    out = " ".join(_briefing(root).stdout.split())
    routing = json.loads(_briefing(root, "--json").stdout)["routing"]

    assert "Start at .okf/index.md." in out
    assert "summary.md" not in out and "summary.md" not in routing


def test_briefing_carries_no_summary_state(tmp_path: Path) -> None:
    """ADR 0069: the summary is best-effort, so the briefing says nothing of its freshness."""
    root = _git_repo(tmp_path)
    new_concept(root, "decision", "One", "One.", draft=False)

    out = _briefing(root).stdout
    data = json.loads(_briefing(root, "--json").stdout)

    assert "State:" not in out
    assert not [key for key in data if "summary" in key or key == "state"]


# The newer-release line and the not-installed notice (ADR 0026) -----------------

LATEST = "v99.0.0"
LINE = f"kmctl {LATEST} is out; this project pins"


@pytest.fixture
def update_check(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The copy on PATH (KMCTL_PINNED unset) with a fresh cache naming LATEST; returns the cache file."""
    from kmctl import pin

    monkeypatch.delenv("KMCTL_PINNED")
    monkeypatch.delenv("KMCTL_NO_UPDATE_CHECK", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    cache = pin.cache_file()
    cache.parent.mkdir(parents=True)
    cache.write_text(LATEST + "\n")
    started: list[object] = []
    monkeypatch.setattr(pin, "start_refresh", lambda: started.append(1))
    return cache


def _pinned_repo(tmp_path: Path, ref: str) -> Path:
    """A git repository whose lock pins kmctl at ``ref``."""
    from test_pin import write_lock

    root = tmp_path / "repo"
    (root / ".git").mkdir(parents=True)
    write_lock(root, ref=ref)
    return root


def _own() -> str:
    """This kmctl's own tag."""
    return plugin.package_ref()


def test_briefing_newer_release_line_in_text(
    tmp_path: Path, update_check: Path
) -> None:
    out = _briefing(_pinned_repo(tmp_path, _own())).stdout

    assert out.rstrip("\n").splitlines()[-1] == (
        f"{LINE} {_own()}. Tell the user; `just upgrade {LATEST}` moves it."
    )
    assert out.count(LINE) == 1


def test_briefing_newer_release_key_in_json(tmp_path: Path, update_check: Path) -> None:
    data = json.loads(_briefing(_pinned_repo(tmp_path, _own()), "--json").stdout)

    assert data["newer_release"] == {"latest": LATEST, "pinned": _own()}


def test_briefing_newer_release_line_in_antigravity(
    tmp_path: Path, update_check: Path
) -> None:
    out = _briefing(_pinned_repo(tmp_path, _own()), "--format", "antigravity").stdout
    text = json.loads(out)["injectSteps"][0]["systemMessage"]["systemMessage"]

    assert text.splitlines()[-1].startswith(LINE)


def test_briefing_newer_release_line_for_a_pre_release_pin(
    tmp_path: Path, update_check: Path
) -> None:
    update_check.write_text("v0.6.0\n")

    out = _briefing(_pinned_repo(tmp_path, "v0.6.0rc1")).stdout

    assert "kmctl v0.6.0 is out; this project pins v0.6.0rc1." in out


@pytest.mark.parametrize("cached", ["same", "v0.0.1"])
def test_briefing_newer_release_none_when_not_newer(
    tmp_path: Path, update_check: Path, cached: str
) -> None:
    update_check.write_text((_own() if cached == "same" else cached) + "\n")

    out = _briefing(_pinned_repo(tmp_path, _own())).stdout

    assert "is out; this project pins" not in out


@pytest.mark.parametrize("env", ["KMCTL_NO_UPDATE_CHECK", "KMCTL_PINNED"])
def test_briefing_newer_release_none_when_turned_off(
    tmp_path: Path, update_check: Path, monkeypatch: pytest.MonkeyPatch, env: str
) -> None:
    monkeypatch.setenv(env, "1")

    out = _briefing(_pinned_repo(tmp_path, _own())).stdout

    assert "is out; this project pins" not in out


def test_briefing_newer_release_none_without_a_lock(
    tmp_path: Path, update_check: Path
) -> None:
    root = tmp_path / "repo"
    (root / ".git").mkdir(parents=True)

    assert "is out; this project pins" not in _briefing(root).stdout


@pytest.mark.parametrize(
    ("args", "child"),
    [
        ((), "kmctl briefing (kmctl 0.5.1)\nold text\n"),
        (("--json",), json.dumps({"routing": "old"}) + "\n"),
        (
            ("--format", "antigravity"),
            json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": "old"}}]})
            + "\n",
        ),
    ],
)
def test_briefing_newer_release_over_a_handed_off_old_release(
    tmp_path: Path,
    update_check: Path,
    monkeypatch: pytest.MonkeyPatch,
    args: tuple[str, ...],
    child: str,
) -> None:
    """The copy on PATH adds the line once over an old pinned release's own briefing."""
    from test_pin import FAKE_UVX, kmctl

    bin_dir = tmp_path / "fakebin"
    bin_dir.mkdir()
    (bin_dir / "uvx").write_text(FAKE_UVX.format(python=sys.executable))
    (bin_dir / "uvx").chmod(0o755)
    monkeypatch.setenv("FAKE_UVX_LOG", str(tmp_path / "uvx.log"))
    monkeypatch.setenv("FAKE_UVX_OUT", child)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    root = _pinned_repo(tmp_path, "v0.5.1")

    res = kmctl(root, "briefing", *args)

    assert res.returncode == 0, res.stderr
    assert res.stdout.count(LINE) == (0 if args == ("--json",) else 1)
    if args:
        data = json.loads(res.stdout)
        if args == ("--json",):
            assert data["routing"] == "old"
            assert data["newer_release"] == {"latest": LATEST, "pinned": "v0.5.1"}
        else:
            text = data["injectSteps"][0]["systemMessage"]["systemMessage"]
            assert text.startswith("old\n")
    else:
        assert res.stdout.startswith("kmctl briefing (kmctl 0.5.1)\nold text\n")


def test_briefing_newer_release_and_not_installed_when_the_pin_is_not_cached(
    tmp_path: Path, update_check: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The offline probe misses: the copy on PATH briefs and says to run just install."""
    from test_pin import FAKE_UVX, kmctl

    bin_dir = tmp_path / "fakebin"
    bin_dir.mkdir()
    (bin_dir / "uvx").write_text(FAKE_UVX.format(python=sys.executable))
    (bin_dir / "uvx").chmod(0o755)
    monkeypatch.setenv("FAKE_UVX_LOG", str(tmp_path / "uvx.log"))
    monkeypatch.setenv("FAKE_UVX_MISS", "1")
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    root = _pinned_repo(tmp_path, "v0.5.1")

    res = kmctl(root, "briefing")

    assert res.returncode == 0, res.stderr
    assert f"kmctl briefing (kmctl {version('kmctl')})" in res.stdout
    assert "This project pins kmctl v0.5.1, which is not installed yet" in res.stdout
    assert "`just install`" in res.stdout
    assert res.stdout.count(LINE) == 1


# The refresh of the newest release -----------------------------------------------


def _record_popen(monkeypatch: pytest.MonkeyPatch) -> list[tuple[list[str], dict]]:
    """Record pin's Popen calls instead of starting a process."""
    from kmctl import pin

    started: list[tuple[list[str], dict]] = []

    def fake(cmd: list[str], **kwargs: object) -> None:
        started.append((cmd, kwargs))

    monkeypatch.setattr(pin.subprocess, "Popen", fake)
    return started


@pytest.mark.parametrize("cache", ["missing", "stale"])
def test_briefing_refresh_starts_detached_when_the_cache_is_old(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, cache: str
) -> None:
    import subprocess as sp

    from kmctl import pin

    monkeypatch.delenv("KMCTL_PINNED")
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    if cache == "stale":
        path = pin.cache_file()
        path.parent.mkdir(parents=True)
        path.write_text(LATEST + "\n")
        old = time.time() - pin.CACHE_SECONDS - 60
        os.utime(path, (old, old))
    started = _record_popen(monkeypatch)

    _briefing(_pinned_repo(tmp_path, _own()))

    [(cmd, kwargs)] = started
    assert cmd[1:] == ["-m", "kmctl.pin"]
    assert kwargs["start_new_session"] is True
    for stream in ("stdin", "stdout", "stderr"):
        assert kwargs[stream] is sp.DEVNULL


def test_briefing_refresh_not_started_when_the_cache_is_fresh(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from kmctl import pin

    monkeypatch.delenv("KMCTL_PINNED")
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    pin.cache_file().parent.mkdir(parents=True)
    pin.cache_file().write_text(LATEST + "\n")
    started = _record_popen(monkeypatch)

    _briefing(_pinned_repo(tmp_path, _own()))

    assert started == []


FAKE_GIT = """#!/bin/sh
{body}
"""
LS_REMOTE = (
    "aaa\trefs/tags/v0.5.1\n"
    "bbb\trefs/tags/v0.10.0\n"
    "ccc\trefs/tags/v0.9.2\n"
    "ddd\trefs/tags/v0.11.0rc1\n"
    "eee\trefs/tags/not-a-version\n"
)


def _fake_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, body: str) -> None:
    """Put a git first on PATH that runs the shell ``body``."""
    bin_dir = tmp_path / "gitbin"
    bin_dir.mkdir()
    (bin_dir / "git").write_text(FAKE_GIT.format(body=body))
    (bin_dir / "git").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))


def test_briefing_refresh_writes_the_newest_release(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The newest of v0.5.1, v0.10.0 and v0.9.2, skipping v0.11.0rc1."""
    from kmctl import pin

    listing = tmp_path / "ls-remote.txt"
    listing.write_text(LS_REMOTE)
    _fake_git(tmp_path, monkeypatch, f'cat "{listing}"')

    pin.refresh()

    assert pin.cache_file().read_text() == "v0.10.0\n"


@pytest.mark.parametrize("body", ["exit 128", "sleep 5"])
def test_briefing_refresh_leaves_the_cache_on_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, body: str
) -> None:
    """A failing or slow git leaves the cache as it was and raises nothing."""
    from kmctl import pin

    _fake_git(tmp_path, monkeypatch, body)
    monkeypatch.setattr(pin, "REFRESH_TIMEOUT_SECONDS", 0.5)
    pin.cache_file().parent.mkdir(parents=True)
    pin.cache_file().write_text("v0.1.0\n")

    pin.refresh()

    assert pin.cache_file().read_text() == "v0.1.0\n"


#: The tools the briefing routes to: okf's to read, kmctl's to find drafts and to write.
READ_TOOLS = ("search_concepts", "read_concept", "get_neighbors")
WRITE_TOOLS = ("new", "check", "mv", "supersede", "accept")
#: The other kmctl tools the Verbs line names, and the two CLI verbs it gives people.
OTHER_TOOLS = ("schema", "candidates", "review_due")
CLI_VERBS = ("kmctl check", "kmctl accept N")


def test_briefing_routing_names_the_read_and_write_tools(tmp_path: Path) -> None:
    """The Verbs line sends reads to okf's tools, open drafts to decisions and writes to kmctl's tools (O8)."""
    routing = json.loads(_briefing(_repo(tmp_path), "--json").stdout)["routing"]
    verbs = " ".join(routing.split("Verbs:", 1)[1].split())

    for tool in READ_TOOLS:
        assert tool in verbs, tool
    assert "okf's MCP tools" in verbs
    assert "kmctl's decisions tool" in verbs and "open drafts" in verbs
    for tool in WRITE_TOOLS:
        assert re.search(rf"\b{tool}\b", verbs), tool
    assert "accept asks the person" in verbs


def test_briefing_routing_tools_are_the_server_s(tmp_path: Path) -> None:
    """Every kmctl tool the Verbs line names is one kmctl mcp serves."""
    import asyncio

    from kmctl.mcp_server import server

    async def names() -> set[str]:
        return {t.name for t in await server.list_tools()}

    assert {"decisions", *WRITE_TOOLS} <= asyncio.run(names())


def test_briefing_routing_names_every_tool_and_only_kept_verbs(tmp_path: Path) -> None:
    """The Verbs line names the other MCP tools and, for people, only the CLI verbs kmctl keeps."""
    routing = json.loads(_briefing(_repo(tmp_path), "--json").stdout)["routing"]
    verbs = " ".join(routing.split("Verbs:", 1)[1].split())

    for tool in OTHER_TOOLS:
        assert re.search(rf"\b{tool}\b", verbs), tool
    for verb in CLI_VERBS:
        assert verb in verbs, verb
    assert not re.search(r"\bkmctl (new|mv|schema|review|decision)\b", verbs)


# apm-039-compat O6: the briefing says when okf's skills are missing --------------

#: One of kmctl's own skills, which marks a folder APM installed kmctl's package into.
OWN_SKILL = min(p.name for p in plugin.skills_dir().iterdir() if p.is_dir())


def _skills(top: Path, *names: str) -> None:
    for name in names:
        (top / "skills" / name).mkdir(parents=True, exist_ok=True)
        (top / "skills" / name / "SKILL.md").write_text(f"---\nname: {name}\n---\n")


def _agents(top: Path, *names: str) -> None:
    (top / "agents").mkdir(parents=True, exist_ok=True)
    for name in names:
        (top / "agents" / f"{name}.md").write_text(f"---\nname: {name}\n---\n")


def _okf_line(out: str) -> str | None:
    return next(
        (line for line in out.splitlines() if line.startswith("okf is missing")), None
    )


def test_okf_missing_nothing_said_where_kmctl_is_not_installed(tmp_path: Path) -> None:
    result = _briefing(_repo(tmp_path / "repo"))

    assert result.exit_code == 0
    assert _okf_line(result.stdout) is None
    assert (
        json.loads(_briefing(tmp_path / "repo", "--json").stdout)["okf_missing"] == []
    )


def test_okf_missing_nothing_said_when_every_piece_is_there(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo")
    _skills(repo / ".claude", OWN_SKILL, *plugin.OKF_SKILLS)
    _agents(repo / ".claude", *plugin.OKF_AGENTS)

    assert _okf_line(_briefing(repo).stdout) is None


def test_okf_missing_named_with_the_fix_and_exit_zero(tmp_path: Path) -> None:
    """kmctl's skills are installed in the repository, but two okf skills and one agent are not."""
    repo = _repo(tmp_path / "repo")
    _skills(repo / ".claude", OWN_SKILL, "okf", "visualize")
    _agents(repo / ".claude", "bundle-weaver")

    result = _briefing(repo)

    assert result.exit_code == 0
    assert _okf_line(result.stdout) == (
        "okf is missing here: skill validate, skill backfill, agent event-analyzer. "
        "kmctl's package depends on it; ask the user to run apm install (apm "
        "install -g for a user-scope install), then kmctl doctor."
    )
    data = json.loads(_briefing(repo, "--json").stdout)
    assert data["okf_missing"] == [
        "skill validate",
        "skill backfill",
        "agent event-analyzer",
    ]


def test_okf_missing_absent_everywhere_names_all_six(tmp_path: Path) -> None:
    """The line may push the briefing past TOKEN_BUDGET, a guideline the healthy briefing keeps; it shows only on a broken install."""
    repo = _repo(tmp_path / "repo")
    _skills(repo / ".claude", OWN_SKILL)

    out = _briefing(repo).stdout

    line = _okf_line(out)
    assert line is not None
    for name in (*plugin.OKF_SKILLS, *plugin.OKF_AGENTS):
        assert name in line, name


def test_okf_missing_counts_okf_installed_at_the_other_scope(
    tmp_path: Path, home: Path
) -> None:
    """kmctl in the repository and okf at user scope is a whole install; so is the reverse."""
    repo = _repo(tmp_path / "repo")
    _skills(repo / ".claude", OWN_SKILL)
    _skills(home / ".claude", *plugin.OKF_SKILLS)
    _agents(home / ".claude", *plugin.OKF_AGENTS)

    assert _okf_line(_briefing(repo).stdout) is None


def test_okf_missing_at_user_scope_is_named(tmp_path: Path, home: Path) -> None:
    """A user-scope install of kmctl, in CLAUDE_CONFIG_DIR, without okf is reported in any repository."""
    config = tmp_path / "config"
    _skills(config, OWN_SKILL, *plugin.OKF_SKILLS[:3])
    _agents(config, *plugin.OKF_AGENTS)
    repo = _repo(tmp_path / "repo")

    os.environ["CLAUDE_CONFIG_DIR"] = str(config)
    line = _okf_line(_briefing(repo).stdout)

    assert line is not None and line.startswith("okf is missing here: skill visualize.")


def test_okf_missing_for_antigravity_names_skills_only(tmp_path: Path) -> None:
    """Antigravity gets no agents from APM, so its briefing names only okf's missing skills."""
    repo = _repo(tmp_path / "repo")
    _skills(repo / ".agents", OWN_SKILL, "okf")
    stdin = json.dumps({"workspacePaths": [str(repo)]})

    result = CliRunner().invoke(
        app, ["briefing", "--format", "antigravity"], input=stdin
    )

    assert result.exit_code == 0, result.output
    text = json.loads(result.stdout)["injectSteps"][0]["systemMessage"]["systemMessage"]
    assert _okf_line(text) == (
        "okf is missing here: skill validate, skill backfill, skill visualize. "
        "kmctl's package depends on it; ask the user to run apm install (apm "
        "install -g for a user-scope install), then kmctl doctor."
    )


def test_briefing_push_a_draft_and_never_set_status_by_hand() -> None:
    """The briefing tells an agent to push drafts for the author to accept, and never to set status by hand."""
    flat = " ".join(ROUTING.split())

    assert "Push drafts: the author accepts each on the pull request" in flat
    assert "never set status by hand" in flat


#: The routing's first line at the repository, and two folders below it.
AT_ROOT = "Knowledge in this repository:"
TWO_BELOW = "Knowledge in the repo at ../..:"


def _subfolder(repo: Path, below: str = "a/b") -> Path:
    folder = repo / below
    folder.mkdir(parents=True)
    return folder


def _git_repo(root: Path) -> Path:
    """``_repo`` with a ``.git`` folder, as a clone has."""
    _repo(root)
    (root / ".git").mkdir()
    return root


def test_briefing_from_a_subfolder_briefs_on_the_repository_above(
    tmp_path: Path,
) -> None:
    """Only the first routing line differs from the root's briefing, which names no path."""
    repo = _git_repo(tmp_path / "repo")

    above = _briefing(repo).stdout.splitlines()
    below = _briefing(_subfolder(repo)).stdout.splitlines()

    assert AT_ROOT in above
    assert below == [TWO_BELOW if line == AT_ROOT else line for line in above]
    assert "not initialized" not in "\n".join(below)


def test_briefing_json_from_a_subfolder_matches_the_repository_above(
    tmp_path: Path,
) -> None:
    """okf's missing pieces are read from the repository found, not the subfolder."""
    repo = _git_repo(tmp_path / "repo")
    _skills(repo / ".claude", OWN_SKILL)

    above = json.loads(_briefing(repo, "--json").stdout)
    below = json.loads(_briefing(_subfolder(repo), "--json").stdout)

    assert below["setup"]["initialized"] is True
    assert below["okf_missing"]
    assert below.pop("routing").startswith(TWO_BELOW)
    above.pop("routing")
    assert below == above


def test_briefing_antigravity_subfolder_workspace_briefs_on_the_repository_above(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = _subfolder(_git_repo(tmp_path / "repo"))
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)

    result = CliRunner().invoke(
        app,
        ["briefing", "--format", "antigravity"],
        input=json.dumps({"workspacePaths": [str(folder)]}),
    )

    [step] = json.loads(result.stdout)["injectSteps"]
    text = step["systemMessage"]["systemMessage"]
    assert TWO_BELOW in text.splitlines()
    assert "not initialized" not in text


def test_briefing_without_path_in_a_subfolder_briefs_on_the_repository_above(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Claude Code's hook runs ``kmctl briefing`` in the session's folder, with no --path."""
    monkeypatch.chdir(_subfolder(_git_repo(tmp_path / "repo")))

    out = _invoke("briefing").stdout

    assert TWO_BELOW in out.splitlines()
    assert "not initialized" not in out


@pytest.mark.parametrize("kind", ["folder", "file"])
def test_briefing_lookup_stops_at_the_folder_with_git(
    tmp_path: Path, kind: str
) -> None:
    """A repository cloned inside another is not briefed on the outer one; a worktree's .git is a file."""
    inner = _subfolder(_git_repo(tmp_path / "outer"), "inner")
    src = _subfolder(inner, "src")
    git = inner / ".git"
    if kind == "folder":
        git.mkdir()
    else:
        git.write_text("gitdir: ../.git/worktrees/inner\n")

    for folder in (inner, src):
        out = _briefing(folder).stdout
        assert "kmctl is not initialized" in out
        assert "Knowledge in the repo at" not in out

    if kind == "folder":
        git.rmdir()
    else:
        git.unlink()
    assert TWO_BELOW in _briefing(src).stdout.splitlines()


def test_briefing_nearest_okf_folder_wins(tmp_path: Path) -> None:
    outer = _git_repo(tmp_path / "outer")
    src = _subfolder(_repo(outer / "inner"), "src")

    lines = _briefing(src).stdout.splitlines()

    assert "Knowledge in the repo at ..:" in lines
    assert TWO_BELOW not in lines


def test_briefing_token_budget_six_folders_deep(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The fullest briefing keeps to TOKEN_BUDGET from a subfolder; the version is fixed, since its length counts."""
    monkeypatch.setattr(sys.modules["kmctl.briefing"], "version", lambda _: "1.4.0")
    repo = _git_repo(tmp_path / "repo")
    new_concept(repo, "practice", "Retry flaky calls", "Retry them.")

    out = _briefing(_subfolder(repo, "a/b/c/d/e/f")).stdout

    assert "Knowledge in the repo at ../../../../../..:" in out.splitlines()
    assert "no page in docs/ yet" in out
    assert TOKEN_BUDGET == 500
    assert estimate_tokens(out) < TOKEN_BUDGET, estimate_tokens(out)


def test_briefing_help_says_where_it_looks() -> None:
    text = " ".join(
        re.sub(r"[│╭╮╰╯─]", " ", plain(_invoke("briefing", "--help").stdout)).split()
    )

    assert "nearest folder with .okf/" in text
    assert "stopping at the folder with .git" in text


def test_briefing_reference_says_where_it_looks() -> None:
    page = (ROOT / "docs/reference/commands.md").read_text()
    section = page.split("### `kmctl briefing`\n")[1].split("\n### ")[0]
    text = " ".join(section.replace("`", "").split())

    assert "nearest folder with .okf/" in text
    assert "stopping at the folder with .git" in text
    assert "Knowledge in the repo at" in text
