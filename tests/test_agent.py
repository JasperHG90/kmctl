"""The CI agent, action/agent.py, run offline with PydanticAI's function model (ADR 0060)."""

import argparse
import importlib.util
import json
import os
import re
import socket
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic_ai.messages import (
    ModelMessage,
    ModelRequest,
    ModelResponse,
    ToolCallPart,
    UserPromptPart,
)
from pydantic_ai.models.function import AgentInfo, FunctionModel

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "action" / "agent.py"

_spec = importlib.util.spec_from_file_location("ci_agent", SCRIPT)
assert _spec is not None and _spec.loader is not None
agent = importlib.util.module_from_spec(_spec)
sys.modules["ci_agent"] = agent
_spec.loader.exec_module(agent)

#: The fields of a report the run sets, not the model.
RUN_FIELDS = ("fixed", "commit", "previous_commit", "fixed_titles", "history_count")


def _model_part(report: dict) -> dict:
    """``report`` without the fields the run sets, and without each finding's ``earlier``."""
    out = {k: v for k, v in report.items() if k not in RUN_FIELDS}
    out["findings"] = [
        {k: v for k, v in f.items() if k != "earlier"} for f in out["findings"]
    ]
    return out


#: Cites only README.md, which Recorder reads before it hands the report in.
REPORT = {
    "summary": "One page drifted.",
    "checked": [
        {
            "subject": "README.md",
            "against": "itself",
            "evidence": ["README.md:1-2"],
            "added_because": "",
        }
    ],
    "findings": [
        {
            "title": "readme/greeting",
            "severity": "high",
            "path": "README.md",
            "summary": "It says hello, then world.",
            "claim": "README.md:2",
            "contradicted_by": ["README.md:1"],
            "fix": "Say hello once.",
        },
        {
            "title": "readme/style",
            "severity": "info",
            "path": "README.md",
            "summary": "Lower case.",
            "claim": "README.md:1",
            "contradicted_by": ["README.md:2"],
            "fix": "None needed.",
        },
    ],
}


class Recorder:
    """A FunctionModel body that records what the model saw and returns REPORT.

    It makes ``calls``, then reads README.md, then returns each of ``reports``
    in turn (REPORT when none are left).
    """

    def __init__(
        self,
        calls: list[tuple[str, dict]] | None = None,
        reports: list[dict] | None = None,
    ) -> None:
        self.calls = [*(calls or []), ("read_file", {"path": "README.md"})]
        self.reports = list(reports or [])
        self.instructions: str | None = None
        self.prompt: str | None = None
        self.tools: list[str] = []
        self.returns: list[str] = []
        self.retries: list[str] = []

    def __call__(self, messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        """Answer one model request: the next tool call, or the next report."""
        first = messages[0]
        assert isinstance(first, ModelRequest)
        self.instructions = first.instructions
        self.prompt = next(
            str(p.content) for p in first.parts if isinstance(p, UserPromptPart)
        )
        self.tools = [t.name for t in info.function_tools]
        last = messages[-1]
        if isinstance(last, ModelRequest):
            self.returns += [
                str(p.content) for p in last.parts if p.part_kind == "tool-return"
            ]
            self.retries += [
                p.model_response() for p in last.parts if p.part_kind == "retry-prompt"
            ]
        if self.calls:
            name, args = self.calls.pop(0)
            return ModelResponse(parts=[ToolCallPart(name, args)])
        report = self.reports.pop(0) if self.reports else REPORT
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, report)])


def _never(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
    """A FunctionModel body that fails the test if the model is called at all."""
    raise AssertionError("the model was called")


def _git(cwd: Path, *args: str) -> str:
    """Run git in ``cwd`` with a fixed author and return its output."""
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def _page(
    repo: Path, rel: str, sources: list[str], status: str | None = "stable"
) -> None:
    """Write a page at ``rel`` whose front matter names ``sources`` and ``status``."""
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    listed = "\n".join(f'  - resource: "{s}"' for s in sources)
    state = f"status: {status}\n" if status else ""
    path.write_text(f"---\n{state}sources:\n{listed}\n---\n\n# {path.stem}\n")


def _commit_change(repo: Path, *changed: str) -> None:
    """Commit the tree as branch ``base``, then change each of ``changed`` and commit."""
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "base")
    _git(repo, "branch", "base")
    for rel in changed:
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text("changed\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "change")


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository whose last commit changed src/app.py, which one docs page names."""
    path = tmp_path / "repo"
    path.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    (path / "README.md").write_text("hello\nworld\n")
    (path / "src").mkdir()
    (path / "src" / "app.py").write_text("x = 1\n")
    _page(path, "docs/how-to/run-it.md", ["src/app.py"], status=None)
    _commit_change(path, "src/app.py")
    for name in agent.TOKEN_VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    return path


def _main(repo: Path, tmp_path: Path, model, *extra: str) -> int:
    """Run ``agent.py run`` on ``repo`` against branch ``base`` with ``model``."""
    return agent.main(
        [
            "run",
            "--model",
            "unused",
            "--base",
            "base",
            "--repo",
            str(repo),
            "--out",
            str(tmp_path / "out"),
            *extra,
        ],
        model=model,
    )


# run ----------------------------------------------------------------------


def test_run_writes_report_files_and_summary(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    summary = tmp_path / "summary.md"
    summary.write_text("")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))

    assert _main(repo, tmp_path, FunctionModel(Recorder())) == 0

    out = tmp_path / "out"
    report = agent.Report.model_validate_json((out / "report.json").read_text())
    assert _model_part(report.model_dump()) == REPORT
    markdown = (out / "report.md").read_text()
    for finding in REPORT["findings"]:
        assert finding["title"] in markdown
        assert finding["fix"] in markdown
    assert markdown.index("readme/greeting") < markdown.index("readme/style")
    assert json.loads((out / "transcript.json").read_text())
    assert summary.read_text() == markdown


def test_evidence_gives_up_with_cli_test_model(repo: Path, tmp_path: Path) -> None:
    """`--model test` runs through the real command line, offline, and cites
    lines it never read, so the run stops at the retry limit with no report."""
    env = {k: v for k, v in os.environ.items() if k not in agent.TOKEN_VARS}
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "run",
            "--model",
            "test",
            "--base",
            "base",
            "--repo",
            str(repo),
            "--out",
            str(tmp_path / "out"),
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 1, proc.stderr
    assert "citations could not be checked" in proc.stderr
    assert not (tmp_path / "out" / "report.json").exists()


def test_report_shape_lists_checked_after_findings(repo: Path, tmp_path: Path) -> None:
    assert _main(repo, tmp_path, FunctionModel(Recorder())) == 0

    out = tmp_path / "out"
    report = json.loads((out / "report.json").read_text())
    assert report["checked"] == REPORT["checked"]
    for finding in report["findings"]:
        assert {"claim", "contradicted_by", "fix"} <= finding.keys()
    markdown = (out / "report.md").read_text()
    assert "- `README.md` against itself: `README.md:1-2`" in markdown
    assert markdown.index("readme/style") < markdown.index("Checked (1):")


def _citing(*cites: str) -> dict:
    """REPORT with its first finding's claim and the checked evidence replaced."""
    report = json.loads(json.dumps(REPORT))
    report["findings"][0]["claim"] = cites[0]
    report["checked"][0]["evidence"] = list(cites[1:])
    return report


def test_evidence_unread_lines_are_sent_back(repo: Path, tmp_path: Path) -> None:
    (repo / "big.md").write_text("".join(f"line {n}\n" for n in range(1, 11)))
    (repo / "other.md").write_text("never read\n")
    rec = Recorder(
        [("read_file", {"path": "big.md", "offset": 3, "limit": 2})],
        reports=[
            _citing(
                "big.md:4",
                "big.md:2",
                "other.md:1",
                "README.md:9",
                "nope",
                "big.md:9-1",
                "big.md:0",
            )
        ],
    )

    assert _main(repo, tmp_path, FunctionModel(rec)) == 0

    (retry,) = rec.retries
    assert "big.md:2: line 2 was neither read nor a search hit" in retry
    assert "other.md:1: line 1 was neither read nor a search hit" in retry
    assert "README.md:9: past the end of the file (2 lines)" in retry
    assert "nope: not path:line" in retry
    assert "big.md:9-1: lines count from 1, and a range runs first-last" in retry
    assert "big.md:0: lines count from 1" in retry
    assert "big.md:4" not in retry
    report = json.loads((tmp_path / "out" / "report.json").read_text())
    assert _model_part(report) == REPORT


def test_evidence_search_hits_count_as_seen(repo: Path, tmp_path: Path) -> None:
    (repo / "notes.md").write_text("alpha\nbeta\n")
    rec = Recorder(
        [("search_files", {"pattern": "beta"})],
        reports=[_citing("notes.md:2", "notes.md:1")],
    )

    assert _main(repo, tmp_path, FunctionModel(rec)) == 0

    (retry,) = rec.retries
    assert "notes.md:1: line 1 was neither read" in retry
    assert "notes.md:2" not in retry


def test_prompt_is_the_shipped_prompt_then_the_pages_in_scope(
    repo: Path, tmp_path: Path
) -> None:
    rec = Recorder()

    assert _main(repo, tmp_path, FunctionModel(rec)) == 0

    assert rec.prompt is not None
    assert rec.prompt.startswith(agent.PROMPT.read_text())
    assert "## Pages in scope" in rec.prompt
    assert "- docs/how-to/run-it.md (docs page): src/app.py" in rec.prompt


def test_prompt_shows_which_lines_changed_in_the_listed_files(
    repo: Path, tmp_path: Path
) -> None:
    (repo / "unlisted.py").write_text("no page names this\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "more")
    rec = Recorder()

    assert _main(repo, tmp_path, FunctionModel(rec)) == 0

    assert rec.prompt is not None
    _, changed = rec.prompt.split("## What changed")
    assert "-x = 1\n+changed\n" in changed
    assert "unlisted.py" not in changed


def test_diff_names_a_file_once_and_says_where_it_is_cut(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (repo / "src" / "app.py").write_text("y\n" * 300)
    (repo / "src" / "b.py").write_text("z\n" * 300)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "more")
    pages = [
        agent.Page("docs/a.md", "", ["src/app.py"]),
        agent.Page("docs/b.md", "", ["src/app.py", "src/b.py"]),
    ]
    assert agent.diff_text(repo, pages, "base").count("+++ b/src/app.py") == 1

    monkeypatch.setattr(agent, "DIFF_FILE_CHARS", 300)
    monkeypatch.setattr(agent, "DIFF_CHARS", 400)
    text = agent.diff_text(repo, pages, "base")
    assert "[cut: read src/app.py for the rest]" in text
    assert "[cut: read src/b.py for the rest]" in text
    assert len(text) < 800


def test_diff_takes_bytes_that_are_not_utf8_and_paths_that_are_not_ascii(
    repo: Path,
) -> None:
    (repo / "src" / "caf\u00e9.py").write_bytes(b"caf\xe9\r\n")
    _page(repo, "docs/how-to/cafe.md", ["src/caf\u00e9.py"])
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "more")

    pages = agent.changed_pages(repo, "base")

    assert ["src/caf\u00e9.py"] in [p.files for p in pages]
    assert "+caf\ufffd\r\n" in agent.diff_text(repo, pages, "base")


def test_diff_cannot_close_its_own_fence(repo: Path) -> None:
    (repo / "src" / "app.py").write_text("~~~~~~~~~~~~~~\n")
    _git(repo, "commit", "-q", "-am", "more")

    text = agent.diff_text(repo, [agent.Page("docs/a.md", "", ["src/app.py"])], "base")

    assert text.count("~" * 17) == 2


def test_diff_of_a_deleted_file_never_says_to_read_it(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (repo / "src" / "app.py").unlink()
    _git(repo, "commit", "-q", "-am", "drop")
    monkeypatch.setattr(agent, "DIFF_FILE_CHARS", 20)

    text = agent.diff_text(repo, [agent.Page("docs/a.md", "", ["src/app.py"])], "base")

    assert "[cut: the change deletes src/app.py]" in text


def test_system_prompt_names_the_repo_and_no_shell(repo: Path, tmp_path: Path) -> None:
    rec = Recorder()

    assert _main(repo, tmp_path, FunctionModel(rec)) == 0

    assert rec.instructions is not None
    assert str(repo.resolve()) in rec.instructions
    assert "You have no shell." in rec.instructions
    assert "Report only" in rec.instructions


def test_prompt_names_draft_and_no_kmctl_verify_or_summary_ack() -> None:
    """The summary is best-effort (ADR 0069), so no fix ends with an ack."""
    text = agent.PROMPT.read_text()

    assert "the `new` tool of kmctl's MCP server, with `draft` set" in text
    assert "kmctl new" not in text
    assert "kmctl verify" not in text
    assert "summary ack" not in text


def test_script_declares_the_tracing_dependencies() -> None:
    header = SCRIPT.read_text().split("# ///", 2)[1]

    assert "opentelemetry-sdk" in header
    assert "opentelemetry-exporter-otlp-proto-http" in header
    assert "langsmith" not in header, "tracing is generic OTLP, not one vendor's SDK"


# scope --------------------------------------------------------------------


def test_scope_takes_every_page_kind(repo: Path) -> None:
    _page(repo, ".okf/decisions/0001-stable.md", ["lib/core.py"])
    _page(repo, ".okf/decisions/0002-draft.md", ["lib/core.py"], status="draft")
    _page(repo, ".okf/architecture/overview.md", ["lib/core.py"])
    _page(repo, "docs/reference/core.md", ["lib/core.py"], status=None)
    _page(repo, ".okf/decisions/0003-untouched.md", ["lib/other.py"])
    (repo / "lib").mkdir()
    (repo / "lib" / "other.py").write_text("y = 1\n")
    _git(repo, "branch", "-D", "base")
    _commit_change(repo, "lib/core.py")

    pages = agent.changed_pages(repo, "base")

    assert {(p.path, p.status, tuple(p.files)) for p in pages} == {
        (".okf/decisions/0001-stable.md", "stable", ("lib/core.py",)),
        (".okf/decisions/0002-draft.md", "draft", ("lib/core.py",)),
        (".okf/architecture/overview.md", "stable", ("lib/core.py",)),
        ("docs/reference/core.md", "docs page", ("lib/core.py",)),
    }


def test_scope_leaves_out_superseded_log_and_urls(repo: Path) -> None:
    _page(repo, ".okf/decisions/0001-old.md", ["lib/core.py"], status="superseded")
    _page(repo, ".okf/decisions/0002-gone.md", ["lib/core.py"], status="deprecated")
    _page(repo, ".okf/log.md", ["lib/core.py"])
    _page(repo, ".okf/decisions/index.md", ["lib/core.py"])
    _page(repo, ".okf/decisions/0003-url.md", ["https://example.com/lib/core.py"])
    _git(repo, "branch", "-D", "base")
    _commit_change(repo, "lib/core.py")

    assert agent.changed_pages(repo, "base") == []


def test_scope_matches_folder_source_as_prefix(repo: Path) -> None:
    _page(repo, ".okf/decisions/0001-folder.md", ["pkg/lib/"])
    _page(repo, ".okf/decisions/0002-bare-folder.md", ["pkg/lib"])
    _page(repo, ".okf/decisions/0003-near-miss.md", ["pkg/li"])
    _git(repo, "branch", "-D", "base")
    _commit_change(repo, "pkg/lib/util.py")

    pages = {p.path: p.files for p in agent.changed_pages(repo, "base")}

    assert pages == {
        ".okf/decisions/0001-folder.md": ["pkg/lib/util.py"],
        ".okf/decisions/0002-bare-folder.md": ["pkg/lib/util.py"],
    }


def test_scope_takes_a_page_whose_source_was_renamed(repo: Path) -> None:
    """A page that still names a moved file's old path is the one most likely outdated."""
    (repo / "lib").mkdir()
    (repo / "lib" / "old.py").write_text("".join(f"line {n}\n" for n in range(20)))
    _page(repo, "docs/reference/old.md", ["lib/old.py"], status=None)
    _git(repo, "branch", "-D", "base")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    _git(repo, "branch", "base")
    _git(repo, "mv", "lib/old.py", "lib/new.py")
    _git(repo, "commit", "-q", "-m", "move")

    pages = {p.path: p.files for p in agent.changed_pages(repo, "base")}

    assert pages == {"docs/reference/old.md": ["lib/old.py"]}


def _plain_page(repo: Path, rel: str, sources: list[str]) -> None:
    """Write a docs page whose sources are plain paths, a form kmctl check accepts."""
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    listed = "\n".join(f"  - {s}" for s in sources)
    path.write_text(
        f"---\ndescription: A guide.\nsources:\n{listed}\n---\n\n# {path.stem}\n"
    )


def test_scope_takes_a_page_with_plain_path_sources(repo: Path) -> None:
    _plain_page(repo, "docs/how-to/upgrade.md", ["lib/core.py", "lib/other.py"])
    _git(repo, "branch", "-D", "base")
    _commit_change(repo, "lib/core.py")

    pages = {p.path: p.files for p in agent.changed_pages(repo, "base")}

    assert pages == {"docs/how-to/upgrade.md": ["lib/core.py"]}


def test_pages_touched_takes_a_page_with_plain_path_sources(repo: Path) -> None:
    _plain_page(repo, "docs/how-to/upgrade.md", ["lib/core.py"])
    _plain_page(repo, "docs/how-to/other.md", ["lib/other.py"])
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "pages")
    prev = _git(repo, "rev-parse", "HEAD").strip()
    (repo / "lib").mkdir(exist_ok=True)
    (repo / "lib" / "core.py").write_text("changed\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "change core")

    touched = agent.pages_touched(repo, prev, "HEAD")

    assert "docs/how-to/upgrade.md" in touched
    assert "docs/how-to/other.md" not in touched


def test_nothing_in_scope_calls_no_model(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    summary = tmp_path / "summary.md"
    summary.write_text("")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    _git(repo, "branch", "-D", "base")
    _commit_change(repo, "unrelated.txt")

    assert _main(repo, tmp_path, FunctionModel(_never)) == 0

    report = json.loads((tmp_path / "out" / "report.json").read_text())
    assert report["findings"] == [] and report["checked"] == []
    assert "No page under .okf/ or docs/ names a file" in report["summary"]
    assert "nothing was reread" in summary.read_text()


def test_scope_with_an_unknown_base_exits_2(
    repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = agent.main(
        ["run", "--model", "unused", "--base", "nope", "--repo", str(repo)],
        model=FunctionModel(_never),
    )

    assert code == 2
    assert "git diff" in capsys.readouterr().err


# tools --------------------------------------------------------------------


def test_tools_are_read_only(repo: Path, tmp_path: Path) -> None:
    rec = Recorder()

    assert _main(repo, tmp_path, FunctionModel(rec)) == 0

    assert rec.tools == ["read_file", "search_files", "list_files"]
    ws = agent.Workspace(repo.resolve(), [repo.resolve()])
    assert [t.__name__ for t in agent.make_tools(ws)] == rec.tools


def test_tools_read_search_and_list_the_repo(repo: Path, tmp_path: Path) -> None:
    rec = Recorder(
        [
            ("read_file", {"path": "README.md"}),
            ("search_files", {"pattern": "hello"}),
            ("list_files", {"path": "src"}),
        ]
    )

    assert _main(repo, tmp_path, FunctionModel(rec)) == 0

    readme, search, listing, _ = rec.returns
    assert "1|hello" in readme
    assert "README.md:1: hello" in search
    assert "src/app.py" in listing


def test_tools_refuse_paths_outside_the_repo(repo: Path, tmp_path: Path) -> None:
    secret = tmp_path / "secret.txt"
    secret.write_text("key\n")
    (repo / "link.txt").symlink_to(secret)
    (repo / "linkdir").symlink_to(tmp_path)
    ws = agent.Workspace(repo.resolve(), [repo.resolve()])
    read_file, search_files, list_files = agent.make_tools(ws)

    for result in (
        read_file(str(secret)),
        read_file("../secret.txt"),
        read_file("link.txt"),
        search_files("key", str(tmp_path)),
        list_files(str(tmp_path)),
    ):
        assert "error" in json.loads(result), result
    assert "secret" not in list_files(".")
    assert "no line holds" in search_files("key")


def test_tools_search_is_plain_text(repo: Path) -> None:
    (repo / "a.txt").write_text("a.b\naxb\n")
    ws = agent.Workspace(repo.resolve(), [repo.resolve()])
    _, search_files, _ = agent.make_tools(ws)

    result = search_files("a.b")

    assert "a.txt:1: a.b" in result and "axb" not in result


# model and refusals -------------------------------------------------------


def test_model_base_url_and_key(monkeypatch: pytest.MonkeyPatch) -> None:
    from pydantic_ai.models.openai import OpenAIChatModel

    monkeypatch.setenv("AUDIT_API_KEY", "sk-test")
    model = agent.build_model("qwen3", "http://localhost:9/v1", "AUDIT_API_KEY")

    assert isinstance(model, OpenAIChatModel)
    assert model.model_name == "qwen3"
    assert str(model.client.base_url).startswith("http://localhost:9/v1")
    assert model.client.api_key == "sk-test"


def test_a_model_that_hangs_is_dropped_and_ends_the_run_with_a_message(
    repo: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A server that accepts a connection and never answers."""
    monkeypatch.setenv("AUDIT_API_KEY", "sk-test")
    with socket.create_server(("127.0.0.1", 0)) as server:
        url = f"http://127.0.0.1:{server.getsockname()[1]}/v1"
        model = agent.build_model("m", url, "AUDIT_API_KEY")
        assert _main(repo, tmp_path, model, "--call-timeout", "1") == 1

    err = capsys.readouterr().err
    assert "agent: stopped; the model failed" in err
    assert "raise --call-timeout" in err
    assert not (tmp_path / "out" / "report.json").exists()


def test_model_provider_string_passes_through() -> None:
    assert agent.build_model("openai:gpt-5", "", "") == "openai:gpt-5"


def test_model_empty_key_stops_before_any_call(
    repo: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("AUDIT_API_KEY", "")
    code = agent.main(
        [
            "run",
            "--model",
            "m",
            "--base",
            "base",
            "--base-url",
            "http://localhost:9/v1",
            "--api-key-env",
            "AUDIT_API_KEY",
            "--repo",
            str(repo),
            "--out",
            str(tmp_path / "o"),
        ]
    )

    assert code == 2
    assert "AUDIT_API_KEY is empty" in capsys.readouterr().err
    assert not (tmp_path / "o").exists()


@pytest.mark.parametrize("name", ["GH_TOKEN", "GITHUB_TOKEN"])
def test_run_refuses_with_token(
    repo: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    name: str,
) -> None:
    monkeypatch.setenv(name, "t")

    assert _main(repo, tmp_path, FunctionModel(_never)) == 2
    assert f"refused: {name} is set" in capsys.readouterr().err


def test_run_refuses_a_checkout_with_a_token_header(
    repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """read_file reaches .git/config, so a checkout that kept its token is refused."""
    _git(
        repo, "config", "http.https://github.com/.extraheader", "AUTHORIZATION: basic x"
    )
    ws = agent.Workspace(repo.resolve(), [repo.resolve()])
    read_file, _, _ = agent.make_tools(ws)
    assert "AUTHORIZATION" in read_file(".git/config")

    assert _main(repo, tmp_path, FunctionModel(_never)) == 2
    assert "persist-credentials: false" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


# command line -------------------------------------------------------------


def _subparser(name: str) -> argparse.ArgumentParser:
    """Return the ``run`` or ``publish`` subparser."""
    return agent.parser()._subparsers._group_actions[0].choices[name]


def _options(name: str) -> set[str]:
    """Return the long options the ``name`` subcommand takes, --help aside."""
    return {
        opt
        for action in _subparser(name)._actions
        for opt in action.option_strings
        if opt.startswith("--") and opt != "--help"
    }


def test_run_takes_only_the_pr_options() -> None:
    assert _options("run") == {
        "--model",
        "--base-url",
        "--api-key-env",
        "--base",
        "--head",
        "--previous",
        "--repo",
        "--out",
        "--call-timeout",
        "--timeout",
        "--max-requests",
    }
    with pytest.raises(SystemExit):
        agent.parser().parse_args(["run", "--model", "m"])
    for removed in ("--audit", "--prompt", "--skills", "--context", "--no-shell"):
        with pytest.raises(SystemExit):
            agent.parser().parse_args(
                ["run", "--model", "m", "--base", "b", removed, "x"]
            )


def test_publish_takes_only_the_pr_options() -> None:
    assert _options("publish") == {"--pr", "--min-severity", "--title"}
    with pytest.raises(SystemExit):
        agent.parser().parse_args(["publish", "report.json"])


def test_help_shows_no_empty_defaults() -> None:
    text = _subparser("run").format_help()

    assert "(default: None)" not in text and "(default: [])" not in text
    options = text.split("options:", 1)[1]
    for option in (
        "--base-url",
        "--api-key-env",
        "--repo",
        "--out",
        "--timeout",
        "--max-requests",
    ):
        # The option's own line, not a mention wrapped into another's help.
        start = re.search(rf"^  {re.escape(option)}(?=[ \n])", options, re.MULTILINE)
        assert start, option
        block = options[start.end() :].split("\n  --", 1)[0]
        assert "Default" in block or "default" in block, option


# publish ------------------------------------------------------------------


def _gh(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fail: bool = False) -> Path:
    """Put a gh on PATH that records each call to calls.jsonl, and fails if asked."""
    bin_dir = tmp_path / "gh-bin"
    bin_dir.mkdir()
    calls = tmp_path / "calls.jsonl"
    (bin_dir / "gh").write_text(
        f"#!{sys.executable}\n"
        "import json, sys\n"
        f"open({str(calls)!r}, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n"
        + ("sys.exit(4)\n" if fail else "print('[]')\n")
    )
    (bin_dir / "gh").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    return calls


def _calls(calls: Path) -> list[list[str]]:
    """Return the gh calls recorded in ``calls``."""
    if not calls.exists():
        return []
    return [json.loads(line) for line in calls.read_text().splitlines()]


def _report_file(tmp_path: Path, severities: list[str]) -> Path:
    """Write a report with one finding per severity and return its path."""
    report = {
        "summary": "Audit done.",
        "findings": [
            {
                "title": f"concept/{n}",
                "severity": s,
                "path": f".okf/c{n}.md",
                "summary": f"Finding {n}.",
                "claim": f".okf/c{n}.md:1",
                "contradicted_by": [f"src/c{n}.py:1"],
                "fix": f"Fix {n}.",
            }
            for n, s in enumerate(severities)
        ],
        "checked": [],
    }
    path = tmp_path / "report.json"
    path.write_text(json.dumps(report))
    return path


def _publish(report: Path, *extra: str) -> int:
    """Run ``agent.py publish`` on ``report`` for pull request 12."""
    return agent.main(["publish", str(report), "--pr", "12", *extra])


def _pr_gh(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Put a gh on PATH that keeps a pull request's comments in comments.json."""
    bin_dir = tmp_path / "pr-gh-bin"
    bin_dir.mkdir()
    store = tmp_path / "comments.json"
    store.write_text("[]")
    (bin_dir / "gh").write_text(
        f"#!{sys.executable}\n"
        "import json, sys\n"
        "args = sys.argv[1:]\n"
        f"store = {str(store)!r}\n"
        "comments = json.load(open(store))\n"
        "def body_of(flag, prefix=''):\n"
        "    value = args[args.index(flag) + 1]\n"
        "    return open(value[len(prefix):]).read()\n"
        "if args[:2] == ['pr', 'comment']:\n"
        "    n = len(comments) + 1\n"
        "    comments.append({'id': n, 'node_id': f'IC_{n}', 'created_at': f'2026-01-01T00:00:{n:02d}Z',\n"
        "                     'user': {'login': 'github-actions[bot]', 'type': 'Bot'},\n"
        "                     'body': body_of('--body-file'), 'minimized': None})\n"
        "elif args[:2] == ['api', 'graphql']:\n"
        "    import os\n"
        "    if os.environ.get('FAKE_GH_MINIMIZE_FAILS'):\n"
        "        sys.stderr.write('minimize refused')\n"
        "        sys.exit(1)\n"
        "    node = next(a for a in args if a.startswith('id=')).split('=', 1)[1]\n"
        "    query = next(a for a in args if a.startswith('query='))\n"
        "    for c in comments:\n"
        "        if c['node_id'] == node:\n"
        "            c['minimized'] = c['minimized'] or []\n"
        "            c['minimized'].append('OUTDATED' if 'OUTDATED' in query else 'OTHER')\n"
        "elif args[0] == 'api' and '-X' in args and args[args.index('-X') + 1] == 'PATCH':\n"
        "    sys.stderr.write('edits are not expected')\n"
        "    sys.exit(1)\n"
        "elif args[0] == 'api':\n"
        "    print(json.dumps([comments]))\n"
        "json.dump(comments, open(store, 'w'))\n"
    )
    (bin_dir / "gh").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    return store


def test_publish_posts_a_new_comment_and_hides_the_old(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Each run posts a new comment and hides only its predecessor as outdated."""
    store = _pr_gh(tmp_path, monkeypatch)
    first = _report_file(tmp_path, ["high"])

    assert _publish(first) == 0
    (one,) = json.loads(store.read_text())
    assert "concept/0" in one["body"] and one["minimized"] is None

    for title in ("concept/second", "concept/third"):
        report = json.loads(first.read_text())
        report["findings"][0]["title"] = title
        first.write_text(json.dumps(report))
        assert _publish(first) == 0

    comments = json.loads(store.read_text())
    assert [c["minimized"] for c in comments] == [["OUTDATED"], ["OUTDATED"], None]
    assert "concept/third" in comments[2]["body"]
    assert "concept/0" in comments[0]["body"], "earlier reports are kept, not edited"

    monkeypatch.setenv("FAKE_GH_MINIMIZE_FAILS", "1")
    assert _publish(first) == 0, "a failed hide warns and exits 0"
    assert len(json.loads(store.read_text())) == 4


def test_publish_default_threshold_posts_low_findings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With no --min-severity, a report of only low findings is posted, every finding listed."""
    store = _pr_gh(tmp_path, monkeypatch)

    assert _publish(_report_file(tmp_path, ["low", "low"])) == 0

    (comment,) = json.loads(store.read_text())
    assert "concept/0" in comment["body"] and "concept/1" in comment["body"]


def test_system_prompt_rates_a_contradicted_claim_high() -> None:
    """The rubric rates a claim the code contradicts high, and keeps medium for probably wrong."""
    rubric = " ".join(agent.SYSTEM_PROMPT.split())

    assert (
        "high for a claim the code contradicts that would lead a reader to act wrongly"
        in rubric
    )
    assert (
        "low for a claim that is wrong but would still leave a reader acting correctly"
        in rubric
    )
    assert (
        "medium for a claim that is probably wrong, or that you could not check"
        in rubric
    )
    assert "something wrong that someone must fix" not in rubric


FIXTURE = ROOT / "tests" / "fixtures" / "agent-report-46024647635.json"


def _visible(markdown: str) -> str:
    """The part of a rendered report above its folded evidence."""
    return markdown.split("<details>", 1)[0]


def test_render_is_compact_on_a_live_report() -> None:
    """The live run that posted a 14 KB comment renders to a short one, with nothing lost."""
    report = agent.Report.model_validate_json(FIXTURE.read_text())

    markdown = agent.render(report)
    visible = _visible(markdown)

    assert len(visible.encode()) < 3000
    assert visible.startswith("**4 of 9 pages need a look** · 3 medium · 3 low\n")
    assert "##" not in markdown
    bullets = [line for line in visible.splitlines() if line.startswith("- ")]
    assert len(bullets) == len(report.findings)
    assert "(ADR 0060:33-34)" in bullets[0]
    assert visible.count("Still hold: ") == 1
    assert "ADR 0025" in visible.split("Still hold: ")[1]
    folded = markdown.split("<details>", 1)[1]
    for finding in report.findings:
        assert f"Fix: {finding.fix}" in folded
        assert finding.fix not in visible
        for cite in finding.contradicted_by:
            assert f"`{cite}`" in folded and cite not in visible
    assert "kmctl verify" not in markdown


def test_render_names_pages_short() -> None:
    """A decision is ADR NNNN:line, another page its file name; a checked note is dropped."""
    assert agent.short_name(".okf/decisions/0060-x-y.md:18-20") == "ADR 0060:18-20"
    assert agent.short_name("docs/how-to/run-it.md:3") == "run-it:3"
    assert agent.short_name(".okf/architecture/overview.md") == "overview"
    assert agent.page_path("docs/how-to/run-it.md (added: the change rewrites it)") == (
        "docs/how-to/run-it.md"
    )
    report = agent.Report(
        summary="One page.",
        checked=[
            agent.Checked(
                subject="docs/how-to/run-it.md (added: why)",
                against="src/app.py",
                evidence=["docs/how-to/run-it.md:1"],
            ),
            agent.Checked(subject="src/app.py", against="itself", evidence=[]),
        ],
        findings=[],
    )

    visible = _visible(agent.render(report))

    assert "Still hold: run-it." in visible
    assert "added: why" not in visible and "app" not in visible


def test_render_counts_pages_only() -> None:
    """The page count leaves out a checked file that is not a page and adds a finding's page."""
    finding = agent.Finding(
        title="t",
        severity="high",
        path="docs/how-to/x.md",
        summary="S.",
        claim="docs/how-to/x.md:1",
        contradicted_by=["src/x.py:1"],
        fix="F.",
    )
    held = agent.render(
        agent.Report(
            summary="S.",
            checked=[
                agent.Checked(subject=s, against="x", evidence=[])
                for s in ("README.md", "docs/how-to/a.md", "docs/how-to/b.md")
            ],
            findings=[],
        )
    )
    assert held.startswith("**All 2 pages hold**")

    unchecked = agent.render(agent.Report(summary="S.", checked=[], findings=[finding]))
    assert unchecked.startswith("**1 of 1 pages need a look**")


def test_render_short_names_keep_abbreviations_and_folders() -> None:
    """A sentence does not end after "e.g.", and two pages with one file name keep their folders."""
    assert agent.first_sentence("Say e.g. `x` here. Then more.") == "Say e.g. `x` here."
    held = agent.render(
        agent.Report(
            summary="S.",
            checked=[
                agent.Checked(subject=s, against="x", evidence=[])
                for s in ("docs/how-to/run.md", "docs/reference/run.md")
            ],
            findings=[],
        )
    )
    assert "Still hold: how-to/run, reference/run." in held


def test_render_empty_and_all_hold_reports() -> None:
    """An empty report has no holds line; an all-hold one names them all and offers no kmctl verify."""
    empty = agent.render(
        agent.Report(summary="Nothing in scope.", checked=[], findings=[])
    )
    assert empty == "**No page in scope**\n\nNothing in scope.\n"

    held = agent.render(
        agent.Report(
            summary="Both hold.",
            checked=[
                agent.Checked(subject=p, against="src/app.py", evidence=[])
                for p in (".okf/decisions/0001-a.md", "docs/how-to/b.md")
            ],
            findings=[],
        )
    )
    assert held.startswith("**All 2 pages hold**\n")
    assert "Still hold: ADR 0001, b." in held
    assert "kmctl verify" not in held
    assert "\n\n\n" not in held


def test_prompt_asks_for_short_fields() -> None:
    """The prompt asks for one-sentence fields, a bare path, and no holds list in the summary."""
    text = " ".join(agent.PROMPT.read_text().split())

    assert "summary in one sentence, fix in one sentence" in text
    assert "summary: one or two sentences" in text
    assert "Do not list the pages that hold or a command" in text
    assert "subject is the page's path and nothing else" in text
    assert "added_because says why the change affects it" in text
    assert "End the summary with the pages that still hold" not in text


def test_tutorial_quotes_the_empty_report(repo: Path, tmp_path: Path) -> None:
    """The tutorial's empty-report output is what the agent prints today."""
    page = (
        ROOT / "docs" / "tutorials" / "audit-your-repository-with-the-agent.md"
    ).read_text()
    empty = agent.render(
        agent.Report(
            summary=(
                "No page under .okf/ or docs/ names a file this change touched "
                "(compared with main) in its sources, so nothing was reread."
            ),
            checked=[],
            findings=[],
        )
    )

    assert f"```\n{empty}" in page
    assert "## Agent report" not in page


def test_publish_lists_only_findings_at_or_above_the_threshold(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Under --min-severity medium the low finding, its page and its count stay out."""
    store = _pr_gh(tmp_path, monkeypatch)
    report = {
        "summary": "Two pages drifted.",
        "checked": [
            {"subject": ".okf/decisions/0001-a.md", "against": "x", "evidence": []},
            {"subject": ".okf/decisions/0002-b.md", "against": "x", "evidence": []},
            {"subject": ".okf/decisions/0003-c.md", "against": "x", "evidence": []},
        ],
        "findings": [
            {
                "title": f"t-{s}",
                "severity": s,
                "path": f".okf/decisions/{n}.md",
                "summary": f"S {s}.",
                "claim": f".okf/decisions/{n}.md:1",
                "contradicted_by": ["src/x.py:1"],
                "fix": f"F {s}.",
            }
            for s, n in (("medium", "0001-a"), ("low", "0002-b"))
        ],
    }
    path = tmp_path / "r.json"
    path.write_text(json.dumps(report))

    assert _publish(path, "--min-severity", "medium") == 0

    (comment,) = json.loads(store.read_text())
    body = comment["body"]
    assert "t-medium" in body and "t-low" not in body and "F low." not in body
    assert "**1 of 3 pages need a look** · 1 medium\n" in body
    assert "1 finding(s) below medium left out." in body
    assert "Still hold: ADR 0003." in body
    assert "ADR 0002" not in body

    report["findings"] = [report["findings"][1]]
    path.write_text(json.dumps(report))
    assert _publish(path, "--min-severity", "medium") == 0
    follow_up = json.loads(store.read_text())[-1]
    assert "**No finding at or above medium**" in follow_up["body"]
    assert "1 finding(s) below medium left out." in follow_up["body"]


def test_publish_below_threshold_posts_nothing_new(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    store = _pr_gh(tmp_path, monkeypatch)

    assert _publish(_report_file(tmp_path, ["medium"]), "--min-severity", "high") == 0
    assert json.loads(store.read_text()) == []
    assert "no comment was written" in capsys.readouterr().err


def test_publish_follow_up_shows_the_compact_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With nothing at the threshold, a follow-up posts the compact report, delta and trail included."""
    store = _pr_gh(tmp_path, monkeypatch)
    assert _publish(_report_file(tmp_path, ["high"])) == 0
    path = tmp_path / "report.json"
    report = json.loads(path.read_text())
    report["findings"] = []
    report["previous_commit"] = "abc"
    report["fixed_titles"] = ["concept/0"]
    report["history_count"] = 1
    path.write_text(json.dumps(report))

    assert _publish(path, "--min-severity", "high") == 0

    comments = json.loads(store.read_text())
    assert len(comments) == 2 and comments[0]["minimized"] == ["OUTDATED"]
    body = comments[1]["body"]
    assert "Since the last run: 1 fixed · 0 still open · 0 new" in body
    assert "Fixed: concept/0." in body
    assert "Trail: 1 earlier run(s)" in body
    assert "found nothing" not in body


def test_publish_custom_title_marks_the_comment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = _pr_gh(tmp_path, monkeypatch)

    assert _publish(_report_file(tmp_path, ["high"]), "--title", "Docs reread") == 0

    (comment,) = json.loads(store.read_text())
    assert comment["body"].startswith(
        agent.COMMENT_MARK.format(title="Docs reread") + "\n## Docs reread"
    )


def test_publish_never_hides_a_quoting_comment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A person's comment quoting the marker is neither followed nor hidden."""
    store = _pr_gh(tmp_path, monkeypatch)
    mark = agent.COMMENT_MARK.format(title="Knowledge audit")
    quoted = f"> {mark}\n> ## Knowledge audit\n\nIs this finding right?"
    person = {
        "id": 1,
        "node_id": "IC_1",
        "created_at": "2026-01-01T00:00:01Z",
        "user": {"login": "someone", "type": "User"},
        "body": quoted,
        "minimized": None,
    }
    store.write_text(json.dumps([person]))
    report = _report_file(tmp_path, ["high"])

    assert _publish(report) == 0
    assert _publish(report) == 0

    comments = json.loads(store.read_text())
    assert comments[0] == person
    assert [c["minimized"] for c in comments[1:]] == [["OUTDATED"], None]
    assert comments[2]["body"].startswith(mark)


def test_publish_fails_when_gh_fails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls = _gh(tmp_path, monkeypatch, fail=True)

    assert _publish(_report_file(tmp_path, ["high"])) == 1
    assert not any(c[:2] == ["pr", "comment"] for c in _calls(calls))
    assert "gh" in capsys.readouterr().err


def test_publish_without_report_posts_nothing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls = _gh(tmp_path, monkeypatch)

    assert _publish(tmp_path / "missing" / "report.json") == 0
    assert _calls(calls) == []
    assert "no report" in capsys.readouterr().err


@pytest.mark.parametrize("content", ["not json", '{"summary": "x"}'])
def test_publish_fails_on_bad_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    content: str,
) -> None:
    calls = _gh(tmp_path, monkeypatch)
    report = tmp_path / "report.json"
    report.write_text(content)

    assert _publish(report) == 2
    assert "report" in capsys.readouterr().err
    assert _calls(calls) == []


# state: the previous report -------------------------------------------------


def _finding(title: str, page: str, earlier: str | None = None) -> dict:
    """A finding on ``page``'s line 1, contradicted by README.md:1, which runs read."""
    return {
        "title": title,
        "severity": "medium",
        "path": page,
        "summary": f"{title} is wrong.",
        "claim": f"{page}:1",
        "contradicted_by": ["README.md:1"],
        "fix": "Fix it.",
        "earlier": earlier,
    }


@pytest.fixture
def stateful(repo: Path) -> tuple[Path, str]:
    """A repo with two docs pages; the last commit touched only run-it.md's source."""
    _page(repo, "docs/how-to/other.md", ["src/other.py"], status=None)
    (repo / "src" / "other.py").write_text("y = 1\n")
    _git(repo, "branch", "-D", "base")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    _git(repo, "branch", "base")
    (repo / "src" / "other.py").write_text("y = 2\n")
    _git(repo, "commit", "-qam", "touch other")
    previous_head = _git(repo, "rev-parse", "HEAD").strip()
    (repo / "src" / "app.py").write_text("x = 3\n")
    _git(repo, "commit", "-qam", "touch app")
    return repo, previous_head


#: The fake model reads both docs pages first, so findings may cite their line 1.
READ_PAGES = [
    ("read_file", {"path": "docs/how-to/run-it.md"}),
    ("read_file", {"path": "docs/how-to/other.md"}),
]


def _previous_file(tmp_path: Path, commit: str, findings: list[dict]) -> Path:
    """Write a previous report.json made at ``commit`` and return its path."""
    path = tmp_path / "previous.json"
    path.write_text(
        json.dumps(
            {
                "summary": "Before.",
                "checked": [],
                "findings": findings,
                "commit": commit,
            }
        )
    )
    return path


def _report(findings: list[dict], fixed: list[str]) -> dict:
    """A model report citing README.md, with ``findings`` and ``fixed`` ids."""
    return {
        "summary": "After.",
        "checked": [
            {"subject": "README.md", "against": "x", "evidence": ["README.md:1"]}
        ],
        "findings": findings,
        "fixed": fixed,
    }


def test_previous_report_goes_into_the_prompt(
    stateful: tuple[Path, str], tmp_path: Path
) -> None:
    repo, prev = stateful
    previous = _previous_file(
        tmp_path, prev, [_finding("old one", "docs/how-to/run-it.md")]
    )
    rec = Recorder(READ_PAGES, reports=[_report([], ["e1"])])

    assert _main(repo, tmp_path, FunctionModel(rec), "--previous", str(previous)) == 0

    assert rec.prompt is not None
    assert "## Earlier findings" in rec.prompt
    assert f"at commit {prev}" in rec.prompt
    assert "- e1 [medium] old one (docs/how-to/run-it.md:1)" in rec.prompt
    assert "Pages changed since that commit: docs/how-to/run-it.md" in rec.prompt


def test_validator_requires_every_earlier_finding_answered(
    stateful: tuple[Path, str], tmp_path: Path
) -> None:
    repo, prev = stateful
    previous = _previous_file(
        tmp_path,
        prev,
        [
            _finding("a", "docs/how-to/run-it.md"),
            _finding("b", "docs/how-to/run-it.md"),
        ],
    )
    rec = Recorder(
        READ_PAGES,
        reports=[
            _report([], ["e1"]),
            _report([_finding("b", "docs/how-to/run-it.md", earlier="e2")], ["e1"]),
        ],
    )

    assert _main(repo, tmp_path, FunctionModel(rec), "--previous", str(previous)) == 0

    (retry,) = rec.retries
    assert "e2 (b): neither kept as a finding's earlier nor listed in fixed" in retry
    report = json.loads((tmp_path / "out" / "report.json").read_text())
    assert report["fixed"] == ["e1"] and report["fixed_titles"] == ["a"]


def test_validator_drops_new_findings_on_unchanged_pages(
    stateful: tuple[Path, str], tmp_path: Path
) -> None:
    repo, prev = stateful
    previous = _previous_file(tmp_path, prev, [])
    rec = Recorder(
        READ_PAGES,
        reports=[
            _report(
                [
                    _finding("on unchanged", "docs/how-to/other.md"),
                    _finding("on changed", "docs/how-to/run-it.md"),
                ],
                [],
            ),
            _report([_finding("on changed", "docs/how-to/run-it.md")], []),
        ],
    )

    assert _main(repo, tmp_path, FunctionModel(rec), "--previous", str(previous)) == 0

    (retry,) = rec.retries
    assert "on unchanged: a new finding on docs/how-to/other.md" in retry
    assert "on changed" not in retry
    report = json.loads((tmp_path / "out" / "report.json").read_text())
    assert [f["title"] for f in report["findings"]] == ["on changed"]


@pytest.mark.parametrize("commit", ["", "0" * 40])
def test_previous_commit_missing_from_history_is_ignored(
    repo: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    commit: str,
) -> None:
    previous = _previous_file(
        tmp_path, commit, [_finding("x", "docs/how-to/run-it.md")]
    )
    rec = Recorder()

    assert _main(repo, tmp_path, FunctionModel(rec), "--previous", str(previous)) == 0

    assert rec.prompt is not None and "Earlier findings" not in rec.prompt
    assert "ignored the previous report" in capsys.readouterr().err
    report = json.loads((tmp_path / "out" / "report.json").read_text())
    assert "ignored the previous report" in report["summary"]
    assert report["previous_commit"] == ""


def test_report_records_commit_and_renders_the_delta(
    stateful: tuple[Path, str], tmp_path: Path
) -> None:
    repo, prev = stateful
    head = _git(repo, "rev-parse", "HEAD").strip()
    previous = _previous_file(
        tmp_path,
        prev,
        [
            _finding("gone", "docs/how-to/run-it.md"),
            _finding("stays", "docs/how-to/run-it.md"),
        ],
    )
    rec = Recorder(
        READ_PAGES,
        reports=[
            _report(
                [
                    _finding("stays", "docs/how-to/run-it.md", earlier="e2"),
                    _finding("fresh", "docs/how-to/run-it.md"),
                ],
                ["e1"],
            )
        ],
    )

    assert (
        _main(
            repo,
            tmp_path,
            FunctionModel(rec),
            "--previous",
            str(previous),
            "--head",
            head,
        )
        == 0
    )

    report = json.loads((tmp_path / "out" / "report.json").read_text())
    assert report["commit"] == head != prev
    assert report["previous_commit"] == prev and report["fixed"] == ["e1"]
    markdown = (tmp_path / "out" / "report.md").read_text()
    assert "Since the last run: 1 fixed · 1 still open · 1 new" in markdown
    assert "Fixed: gone." in markdown
    assert "**stays** (still open)" in markdown
    assert "**fresh** (" in markdown


def test_run_without_previous_renders_as_before(repo: Path, tmp_path: Path) -> None:
    head = _git(repo, "rev-parse", "HEAD").strip()

    assert _main(repo, tmp_path, FunctionModel(Recorder())) == 0

    report = json.loads((tmp_path / "out" / "report.json").read_text())
    assert report["commit"] == head and report["previous_commit"] == ""
    assert "Since the last run" not in (tmp_path / "out" / "report.md").read_text()

    base = _git(repo, "rev-parse", "base").strip()
    assert _main(repo, tmp_path, FunctionModel(Recorder()), "--head", base) == 0
    report = json.loads((tmp_path / "out" / "report.json").read_text())
    assert report["commit"] == base != head


#: The author GitHub gives a comment the workflow token posts.
BOT = {"login": "github-actions[bot]", "type": "Bot"}


def _prev_gh(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, comments: list) -> Path:
    """Put a gh on PATH that lists ``comments`` and fakes ``run download``."""
    bin_dir = tmp_path / "prev-gh-bin"
    bin_dir.mkdir()
    calls = tmp_path / "prev-calls.jsonl"
    comments = [{"user": BOT, **c} for c in comments]
    (bin_dir / "gh").write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        "args = sys.argv[1:]\n"
        f"open({str(calls)!r}, 'a').write(json.dumps(args) + '\\n')\n"
        "if args[0] == 'api':\n"
        f"    print(json.dumps([{json.dumps(comments)}]))\n"
        "elif args[:2] == ['run', 'download']:\n"
        "    out = args[args.index('-D') + 1]\n"
        "    os.makedirs(out, exist_ok=True)\n"
        "    open(os.path.join(out, 'report.json'), 'w').write(json.dumps({'run': args[2]}))\n"
    )
    (bin_dir / "gh").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    return calls


def test_previous_downloads_the_linked_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mark = agent.COMMENT_MARK.format(title="Knowledge audit")
    body = f"{mark}\n## Knowledge audit\n\nRun and its report artifact: https://github.com/o/r/actions/runs/4242\n"
    calls = _prev_gh(tmp_path, monkeypatch, [{"id": 1, "body": body}])
    out = tmp_path / "prev"

    assert agent.main(["previous", "--pr", "12", "--out", str(out)]) == 0

    assert json.loads((out / "report.json").read_text()) == {"run": "4242"}
    assert ["run", "download", "4242", "-n", "agent-report", "-D", str(out)] in [
        json.loads(line) for line in calls.read_text().splitlines()
    ]


@pytest.mark.parametrize(
    "comments",
    [[], [{"id": 1, "body": "<!-- kmctl-audit: Knowledge audit -->\nno link here"}]],
)
def test_previous_writes_nothing_without_a_comment_or_link(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, comments: list
) -> None:
    calls = _prev_gh(tmp_path, monkeypatch, comments)
    out = tmp_path / "prev"

    assert agent.main(["previous", "--pr", "12", "--out", str(out)]) == 0

    assert not out.exists()
    assert not any(
        json.loads(line)[:2] == ["run", "download"]
        for line in calls.read_text().splitlines()
    )


def test_blank_earlier_counts_as_new(
    stateful: tuple[Path, str], tmp_path: Path
) -> None:
    """An empty earlier is no earlier finding, so the unchanged-page rule holds it."""
    repo, prev = stateful
    previous = _previous_file(tmp_path, prev, [])
    blank = _finding("blank", "docs/how-to/other.md", earlier="")
    rec = Recorder(READ_PAGES, reports=[_report([blank], []), _report([], [])])

    assert _main(repo, tmp_path, FunctionModel(rec), "--previous", str(previous)) == 0

    (retry,) = rec.retries
    assert "blank: a new finding on docs/how-to/other.md" in retry
    assert agent.Finding.model_validate(blank).earlier is None


def test_validator_refuses_an_id_both_kept_and_fixed_or_repeated(
    stateful: tuple[Path, str], tmp_path: Path
) -> None:
    repo, prev = stateful
    previous = _previous_file(
        tmp_path, prev, [_finding("old", "docs/how-to/run-it.md")]
    )
    kept = _finding("old", "docs/how-to/run-it.md", earlier="e1")
    rec = Recorder(
        READ_PAGES,
        reports=[_report([kept, kept], ["e1", "e1"]), _report([kept], [])],
    )

    assert _main(repo, tmp_path, FunctionModel(rec), "--previous", str(previous)) == 0

    (retry,) = rec.retries
    assert "e1: both kept as a finding's earlier and listed in fixed" in retry
    assert "e1: kept by more than one finding" in retry
    assert "e1: listed in fixed more than once" in retry


def test_new_finding_on_a_changed_index_page_is_kept(
    repo: Path, tmp_path: Path
) -> None:
    """A changed index.md or the log counts as changed, though no page lists them as sources."""
    (repo / ".okf" / "decisions").mkdir(parents=True)
    (repo / ".okf" / "decisions" / "index.md").write_text("# index\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "index")
    prev = _git(repo, "rev-parse", "HEAD").strip()
    (repo / ".okf" / "decisions" / "index.md").write_text("# index\nmore\n")
    _git(repo, "commit", "-qam", "edit index")

    assert ".okf/decisions/index.md" in agent.pages_touched(repo, prev, "HEAD")


def test_previous_starts_fresh_when_gh_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A failed comments call exits 0, so the audit job still runs, without a previous report."""
    bin_dir = tmp_path / "fail-gh"
    bin_dir.mkdir()
    (bin_dir / "gh").write_text("#!/bin/sh\nexit 4\n")
    (bin_dir / "gh").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    out = tmp_path / "prev"

    assert agent.main(["previous", "--pr", "12", "--out", str(out)]) == 0

    assert not out.exists()
    assert "starting without a previous report" in capsys.readouterr().err


def test_previous_takes_the_last_run_link(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A run link the model quoted earlier in the comment does not win over publish's own."""
    mark = agent.COMMENT_MARK.format(title="Knowledge audit")
    body = (
        f"{mark}\nSee https://github.com/o/r/actions/runs/111 in the text.\n"
        "Run and its report artifact: https://github.com/o/r/actions/runs/222\n"
    )
    _prev_gh(tmp_path, monkeypatch, [{"id": 1, "body": body}])
    out = tmp_path / "prev"

    assert agent.main(["previous", "--pr", "12", "--out", str(out)]) == 0

    assert json.loads((out / "report.json").read_text()) == {"run": "222"}


def test_previous_ignores_a_person_pasting_the_mark(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A newer comment that starts with the mark but comes from a person is not followed."""
    mark = agent.COMMENT_MARK.format(title="Knowledge audit")
    link = "Run and its report artifact: https://github.com/o/r/actions/runs/"
    comments = [
        {"id": 1, "created_at": "2026-01-01T00:00:01Z", "body": f"{mark}\n{link}111\n"},
        {
            "id": 2,
            "created_at": "2026-01-01T00:00:02Z",
            "user": {"login": "someone", "type": "User"},
            "body": f"{mark}\n{link}999\n",
        },
    ]
    _prev_gh(tmp_path, monkeypatch, comments)
    out = tmp_path / "prev"

    assert agent.main(["previous", "--pr", "12", "--out", str(out)]) == 0

    assert json.loads((out / "report.json").read_text()) == {"run": "111"}


def test_publish_hides_the_bot_comment_not_a_forged_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A person's comment that starts with the mark is left alone; the real audit comment is hidden."""
    store = _pr_gh(tmp_path, monkeypatch)
    report = _report_file(tmp_path, ["high"])
    assert _publish(report) == 0
    mark = agent.COMMENT_MARK.format(title="Knowledge audit")
    comments = json.loads(store.read_text())
    forged = {
        "id": 2,
        "node_id": "IC_2",
        "created_at": "2026-01-01T00:00:02Z",
        "user": {"login": "someone", "type": "User"},
        "body": f"{mark}\n## Knowledge audit\n\nAll pages hold",
        "minimized": None,
    }
    store.write_text(json.dumps([*comments, forged]))

    assert _publish(report) == 0

    real, person, new = json.loads(store.read_text())
    assert real["minimized"] == ["OUTDATED"]
    assert person == forged
    assert new["minimized"] is None


def test_empty_scope_notes_the_previous_findings(tmp_path: Path, repo: Path) -> None:
    """With nothing in scope, the summary says the earlier findings were not rechecked."""
    head = _git(repo, "rev-parse", "HEAD").strip()
    _git(repo, "branch", "-D", "base")
    _commit_change(repo, "unrelated.txt")
    previous = _previous_file(tmp_path, head, [_finding("x", "docs/how-to/run-it.md")])

    assert (
        _main(repo, tmp_path, FunctionModel(_never), "--previous", str(previous)) == 0
    )

    report = json.loads((tmp_path / "out" / "report.json").read_text())
    assert "1 finding(s) were not rechecked" in report["summary"]


# dispatch: resolving the pull request ----------------------------------------


def _pr_view_gh(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pr: dict) -> Path:
    """Put a gh on PATH that answers ``pr view`` with ``pr`` and records every call."""
    bin_dir = tmp_path / "view-gh-bin"
    bin_dir.mkdir()
    calls = tmp_path / "view-calls.jsonl"
    (bin_dir / "gh").write_text(
        f"#!{sys.executable}\n"
        "import json, sys\n"
        "args = sys.argv[1:]\n"
        f"open({str(calls)!r}, 'a').write(json.dumps(args) + '\\n')\n"
        "if args[:2] == ['pr', 'view']:\n"
        f"    print(json.dumps({pr!r}))\n"
        "elif args[0] == 'api':\n"
        "    print('[[]]')\n"
    )
    (bin_dir / "gh").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    return calls


READY = {
    "number": 12,
    "state": "OPEN",
    "isDraft": False,
    "isCrossRepository": False,
    "headRefOid": "abc123",
    "baseRefName": "main",
}


def test_previous_resolves_a_ready_pull_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _pr_view_gh(tmp_path, monkeypatch, READY)
    output = tmp_path / "github-output"
    output.write_text("")
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))

    code = agent.main(
        ["previous", "--pr", "12", "--resolve", "abc123", "--out", str(tmp_path / "p")]
    )

    assert code == 0
    assert output.read_text() == "pr=12\nbase=main\nhead=abc123\n"


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"state": "CLOSED"}, "is closed, not open"),
        ({"state": "MERGED"}, "is merged, not open"),
        ({"isDraft": True}, "is a draft"),
        ({"isCrossRepository": True}, "comes from a fork"),
        ({"headRefOid": "zzz999"}, "head is zzz999, but this run is at abc123"),
    ],
)
def test_previous_refuses_what_it_must_not_audit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    change: dict,
    reason: str,
) -> None:
    calls = _pr_view_gh(tmp_path, monkeypatch, {**READY, **change})
    output = tmp_path / "github-output"
    output.write_text("")
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))

    code = agent.main(
        ["previous", "--pr", "12", "--resolve", "abc123", "--out", str(tmp_path / "p")]
    )

    assert code == 2
    assert reason in capsys.readouterr().err
    assert output.read_text() == ""
    made = [json.loads(line) for line in calls.read_text().splitlines()]
    assert all(c[:2] == ["pr", "view"] for c in made), "nothing fetched after a refusal"


def test_previous_with_an_empty_resolve_takes_the_pull_request_s_head(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An issue_comment run sits on the default branch, so it compares no head and hands on the pull request's own."""
    _pr_view_gh(tmp_path, monkeypatch, {**READY, "headRefOid": "feed42"})
    output = tmp_path / "github-output"
    output.write_text("")
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))

    code = agent.main(
        ["previous", "--pr", "12", "--resolve", "", "--out", str(tmp_path / "p")]
    )

    assert code == 0
    assert output.read_text() == "pr=12\nbase=main\nhead=feed42\n"


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"state": "CLOSED"}, "is closed, not open"),
        ({"isDraft": True}, "is a draft"),
        ({"isCrossRepository": True}, "comes from a fork"),
    ],
)
def test_previous_with_an_empty_resolve_still_refuses(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    change: dict,
    reason: str,
) -> None:
    """Without a head to compare, a closed, draft or fork pull request is still refused."""
    _pr_view_gh(tmp_path, monkeypatch, {**READY, **change})
    output = tmp_path / "github-output"
    output.write_text("")
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))

    code = agent.main(
        ["previous", "--pr", "12", "--resolve", "", "--out", str(tmp_path / "p")]
    )

    assert code == 2
    assert reason in capsys.readouterr().err
    assert output.read_text() == ""


@pytest.mark.parametrize(
    ("change", "reason"),
    [({"isDraft": True}, "is a draft"), ({"isCrossRepository": True}, "from a fork")],
)
def test_previous_skips_a_draft_or_fork_on_a_pull_request_event(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    change: dict,
    reason: str,
) -> None:
    """On a pull_request event a draft or a fork gets a notice and no outputs, and the job passes."""
    calls = _pr_view_gh(tmp_path, monkeypatch, {**READY, **change})
    output = tmp_path / "github-output"
    output.write_text("")
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")

    code = agent.main(
        ["previous", "--pr", "12", "--resolve", "abc123", "--out", str(tmp_path / "p")]
    )

    assert code == 0
    out = capsys.readouterr().out
    assert out.startswith("::notice::") and reason in out
    assert output.read_text() == "", "no head output, so the audit job skips"
    made = [json.loads(line) for line in calls.read_text().splitlines()]
    assert all(c[:2] == ["pr", "view"] for c in made), "nothing fetched after a skip"


@pytest.mark.parametrize("event", ["workflow_dispatch", "issue_comment"])
@pytest.mark.parametrize("change", [{"isDraft": True}, {"isCrossRepository": True}])
def test_previous_refuses_a_draft_or_fork_someone_asked_for(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, event: str, change: dict
) -> None:
    """A dispatch or a /audit comment was asked for, so a draft or a fork still fails it."""
    _pr_view_gh(tmp_path, monkeypatch, {**READY, **change})
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "github-output"))
    monkeypatch.setenv("GITHUB_EVENT_NAME", event)

    code = agent.main(
        ["previous", "--pr", "12", "--resolve", "", "--out", str(tmp_path / "p")]
    )

    assert code == 2


@pytest.mark.parametrize(
    ("change", "reason"),
    [({"state": "CLOSED"}, "is closed"), ({"headRefOid": "zzz999"}, "head is zzz999")],
)
def test_previous_still_refuses_a_closed_or_moved_pull_request_on_its_event(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    change: dict,
    reason: str,
) -> None:
    """Only a draft or a fork is skipped on a pull_request event; anything else still fails."""
    _pr_view_gh(tmp_path, monkeypatch, {**READY, **change})
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "github-output"))
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")

    code = agent.main(
        ["previous", "--pr", "12", "--resolve", "abc123", "--out", str(tmp_path / "p")]
    )

    assert code == 2
    assert reason in capsys.readouterr().err


# the audit commit status ---------------------------------------------------


@pytest.mark.parametrize("state", ["pending", "success", "failure"])
def test_status_posts_the_audit_status(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, state: str
) -> None:
    calls = _gh(tmp_path, monkeypatch)

    code = agent.main(["status", "abc123", state, "--url", "https://x/run"])

    assert code == 0
    (call,) = _calls(calls)
    assert call[:4] == ["api", "-X", "POST", "repos/{owner}/{repo}/statuses/abc123"]
    fields = dict(call[i + 1].split("=", 1) for i, a in enumerate(call) if a == "-f")
    assert fields == {
        "state": state,
        "context": "audit",
        "description": agent.STATUS_TEXT[state],
        "target_url": "https://x/run",
    }


@pytest.fixture(autouse=True)
def _no_event(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run each test outside a GitHub event, so CI's own event cannot make it a draft."""
    monkeypatch.delenv("GITHUB_EVENT_NAME", raising=False)
    monkeypatch.delenv("GITHUB_EVENT_PATH", raising=False)


def _event(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str, payload: dict
) -> None:
    """Make this run's GitHub event ``name``, with ``payload`` at GITHUB_EVENT_PATH."""
    path = tmp_path / "event.json"
    path.write_text(json.dumps(payload))
    monkeypatch.setenv("GITHUB_EVENT_NAME", name)
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(path))


@pytest.mark.parametrize("draft", [True, False])
def test_status_pending_skips_a_draft_pull_request(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    draft: bool,
) -> None:
    """On a draft, pending posts no status and says why; on a ready one it posts."""
    calls = _gh(tmp_path, monkeypatch)
    _event(tmp_path, monkeypatch, "pull_request", {"pull_request": {"draft": draft}})

    code = agent.main(["status", "abc123", "pending", "--url", "https://x/wf"])

    assert code == 0
    out = capsys.readouterr().out
    if draft:
        assert _calls(calls) == []
        assert "is a draft" in out and "ready for review" in out
    else:
        assert len(_calls(calls)) == 1
        assert "is a draft" not in out


@pytest.mark.parametrize("state", ["success", "failure"])
def test_status_settles_on_a_draft_pull_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, state: str
) -> None:
    """Only pending waits for ready: settling a status after an audit still posts."""
    calls = _gh(tmp_path, monkeypatch)
    _event(tmp_path, monkeypatch, "pull_request", {"pull_request": {"draft": True}})

    assert agent.main(["status", "abc123", state, "--url", "https://x/run"]) == 0

    assert len(_calls(calls)) == 1


def test_a_dispatch_is_never_a_draft_pull_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A workflow_dispatch with explicit inputs has no draft field and keeps acting."""
    calls = _gh(tmp_path, monkeypatch)
    _event(tmp_path, monkeypatch, "workflow_dispatch", {"inputs": {"pr": "12"}})

    assert agent.main(["status", "abc123", "pending", "--url", "https://x/wf"]) == 0

    assert len(_calls(calls)) == 1


def test_status_refuses_an_unknown_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _gh(tmp_path, monkeypatch)

    with pytest.raises(SystemExit):
        agent.main(["status", "abc123", "error", "--url", "https://x"])

    assert _calls(calls) == []


# history: every earlier report ------------------------------------------------


def _artifact(tmp_path: Path, commit: str, history: dict[str, str]) -> Path:
    """A downloaded previous artifact: report.json made at ``commit`` and its history/."""
    folder = tmp_path / "previous-report"
    (folder / "history").mkdir(parents=True)
    for name, text in history.items():
        (folder / "history" / name).write_text(text)
    report = folder / "report.json"
    report.write_text(
        json.dumps(
            {
                "summary": "Before.",
                "checked": [],
                "findings": [_finding("latest one", "docs/how-to/run-it.md")],
                "commit": commit,
            }
        )
    )
    return report


def _old_report(commit: str, titles: list[str], fixed: list[str] = ()) -> str:
    """An earlier report's JSON with findings ``titles`` and ``fixed`` titles."""
    return json.dumps(
        {
            "summary": "Old.",
            "checked": [],
            "findings": [_finding(t, ".okf/decisions/0001-a.md") for t in titles],
            "commit": commit,
            "fixed_titles": list(fixed),
        }
    )


def test_run_carries_the_history_into_its_artifact(
    stateful: tuple[Path, str], tmp_path: Path
) -> None:
    repo, prev = stateful
    previous = _artifact(
        tmp_path,
        prev,
        {
            "001-aaaaaaaa.json": _old_report("a" * 40, ["first"]),
            "003-bbbbbbbb.json": _old_report("b" * 40, ["second"]),
        },
    )
    rec = Recorder(READ_PAGES, reports=[_report([], ["e1"])])

    assert _main(repo, tmp_path, FunctionModel(rec), "--previous", str(previous)) == 0

    names = sorted(p.name for p in (tmp_path / "out" / "history").glob("*.json"))
    assert names == ["001-aaaaaaaa.json", "003-bbbbbbbb.json", f"004-{prev[:8]}.json"]
    copied = json.loads(
        (tmp_path / "out" / "history" / f"004-{prev[:8]}.json").read_text()
    )
    assert copied["findings"][0]["title"] == "latest one"
    assert (
        json.loads((tmp_path / "out" / "report.json").read_text())["history_count"] == 3
    )


def test_first_run_writes_an_empty_history(repo: Path, tmp_path: Path) -> None:
    assert _main(repo, tmp_path, FunctionModel(Recorder())) == 0

    history = tmp_path / "out" / "history"
    assert history.is_dir() and list(history.iterdir()) == []
    assert (
        json.loads((tmp_path / "out" / "report.json").read_text())["history_count"] == 0
    )


@pytest.mark.parametrize("case", ["empty scope", "no commit", "commit gone"])
def test_history_survives_an_empty_scope_and_an_ignored_report(
    repo: Path, tmp_path: Path, case: str
) -> None:
    commit = {"no commit": "", "commit gone": "0" * 40}.get(
        case, _git(repo, "rev-parse", "HEAD").strip()
    )
    if case == "empty scope":
        _git(repo, "branch", "-D", "base")
        _commit_change(repo, "unrelated.txt")
    previous = _artifact(
        tmp_path, commit, {"001-aaaaaaaa.json": _old_report("a" * 40, ["first"])}
    )
    model = (
        FunctionModel(_never) if case == "empty scope" else FunctionModel(Recorder())
    )

    assert _main(repo, tmp_path, model, "--previous", str(previous)) == 0

    names = sorted(p.name for p in (tmp_path / "out" / "history").glob("*.json"))
    assert names[0] == "001-aaaaaaaa.json" and len(names) == 2
    assert names[1].startswith("002-") and names[1].endswith(
        f"{commit[:8] or 'nocommit'}.json"
    )


def test_unreadable_history_report_is_kept_but_not_digested(
    stateful: tuple[Path, str], tmp_path: Path
) -> None:
    repo, prev = stateful
    previous = _artifact(
        tmp_path,
        prev,
        {
            "001-broken00.json": "{not json",
            "002-bbbbbbbb.json": _old_report("b" * 40, ["fine one"]),
        },
    )
    rec = Recorder(READ_PAGES, reports=[_report([], ["e1"])])

    assert _main(repo, tmp_path, FunctionModel(rec), "--previous", str(previous)) == 0

    assert (
        tmp_path / "out" / "history" / "001-broken00.json"
    ).read_text() == "{not json"
    assert rec.prompt is not None
    assert "fine one" in rec.prompt and "001-broken00" not in rec.prompt


def test_prompt_digests_every_earlier_report(
    stateful: tuple[Path, str], tmp_path: Path
) -> None:
    repo, prev = stateful
    previous = _artifact(
        tmp_path,
        prev,
        {
            "001-aaaaaaaa.json": _old_report("a" * 40, ["first"]),
            "002-bbbbbbbb.json": _old_report("b" * 40, ["second"], fixed=["first"]),
        },
    )
    rec = Recorder(READ_PAGES, reports=[_report([], ["e1"])])

    assert _main(repo, tmp_path, FunctionModel(rec), "--previous", str(previous)) == 0

    prompt = rec.prompt or ""
    digest = prompt.split("## Earlier runs, in short", 1)[1]
    assert f"- 001-aaaaaaaa: commit {'a' * 40}, 1 finding(s)" in digest
    assert "  - [medium] first (.okf/decisions/0001-a.md)" in digest
    assert "  - fixed: first" in digest
    assert f"- 003-{prev[:8]}" in digest
    for leaked in ("first is wrong.", "Fix it.", "README.md:1"):
        assert leaked not in digest, leaked


def test_digest_drops_the_oldest_runs_over_the_cap(tmp_path: Path) -> None:
    files = []
    for n in range(1, 26):
        path = tmp_path / f"{n:03d}-{n:08d}.json"
        path.write_text(_old_report(f"{n:040d}", [f"f{n}a", f"f{n}b"]))
        files.append(path)

    digest = agent.history_digest(files)
    lines = digest.split("\n\n", 2)[2].strip().splitlines()

    assert len(lines) <= agent.DIGEST_LINES
    assert "025-00000025" in lines[-3] and "001-00000001" not in digest
    big = tmp_path / "big" / "001-big00000.json"
    big.parent.mkdir()
    big.write_text(_old_report("c" * 40, [f"t{n}" for n in range(100)]))
    assert (
        len(agent.history_digest([big]).split("\n\n", 2)[2].strip().splitlines())
        == agent.DIGEST_LINES
    )


def test_render_names_the_trail() -> None:
    report = agent.Report(summary="S.", checked=[], findings=[], history_count=4)

    assert (
        "Trail: 4 earlier run(s), all in this run's artifact under history/."
        in agent.render(report)
    )
    assert "Trail" not in agent.render(
        agent.Report(summary="S.", checked=[], findings=[])
    )


def test_previous_follows_the_newest_audit_comment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With two audit comments, previous downloads the newer one's run."""
    mark = agent.COMMENT_MARK.format(title="Knowledge audit")
    comments = [
        {
            "id": 1,
            "created_at": "2026-01-01T00:00:01Z",
            "body": f"{mark}\nRun and its report artifact: https://github.com/o/r/actions/runs/111\n",
        },
        {
            "id": 2,
            "created_at": "2026-01-01T00:00:02Z",
            "body": f"{mark}\nRun and its report artifact: https://github.com/o/r/actions/runs/222\n",
        },
    ]
    _prev_gh(tmp_path, monkeypatch, comments)
    out = tmp_path / "prev"

    assert agent.main(["previous", "--pr", "12", "--out", str(out)]) == 0

    assert json.loads((out / "report.json").read_text()) == {"run": "222"}


# tracing to LangSmith ---------------------------------------------------------


class _Receiver:
    """A local OTLP/HTTP endpoint that keeps each request's path, headers, span names and service names."""

    def __init__(self) -> None:
        import http.server
        import threading

        from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
            ExportTraceServiceRequest,
        )

        self.requests: list[tuple[str, dict, list[str]]] = []
        self.services: set[str] = set()
        receiver = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                body = self.rfile.read(int(self.headers["Content-Length"]))
                message = ExportTraceServiceRequest.FromString(body)
                names = [
                    span.name
                    for resource in message.resource_spans
                    for scope in resource.scope_spans
                    for span in scope.spans
                ]
                receiver.services |= {
                    attr.value.string_value
                    for resource in message.resource_spans
                    for attr in resource.resource.attributes
                    if attr.key == "service.name"
                }
                receiver.requests.append(
                    (self.path, {k.lower(): v for k, v in self.headers.items()}, names)
                )
                self.send_response(200)
                self.end_headers()

            def log_message(self, *args: object) -> None:
                pass

        self.server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    @property
    def spans(self) -> list[str]:
        """Every span name received."""
        return [n for _, _, names in self.requests for n in names]


@pytest.fixture
def receiver():
    """A running local OTLP receiver, shut down after the test."""
    found = _Receiver()
    yield found
    found.server.shutdown()


def _traced_run(
    repo: Path, tmp_path: Path, env: dict, *extra: str
) -> subprocess.CompletedProcess:
    """Run the script with the offline test model in its own process, so tracing set-up stays there."""
    clean = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("LANGSMITH_", "OTEL_")) and k not in agent.TOKEN_VARS
    }
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "run",
            "--model",
            "test",
            "--base",
            "base",
            "--repo",
            str(repo),
            "--out",
            str(tmp_path / "out"),
            *extra,
        ],
        env={**clean, **env},
        capture_output=True,
        text=True,
        check=False,
    )


def _otlp(receiver: _Receiver, **more: str) -> dict:
    """The environment that turns tracing on, pointed at ``receiver`` with an MLflow-style header."""
    return {
        "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT": f"{receiver.url}/v1/traces",
        "OTEL_EXPORTER_OTLP_HEADERS": "x-mlflow-experiment-id=7",
        **more,
    }


def test_run_traces_to_an_otlp_collector_when_asked(
    repo: Path, tmp_path: Path, receiver: _Receiver
) -> None:
    """Spans for the run, a model request and a tool call reach the endpoint with its headers."""
    proc = _traced_run(repo, tmp_path, _otlp(receiver))

    assert receiver.requests, proc.stderr
    path, headers, _ = receiver.requests[0]
    assert path == "/v1/traces"
    assert headers["x-mlflow-experiment-id"] == "7"
    assert receiver.services == {"kmctl-audit"}
    spans = receiver.spans
    assert any(s.startswith("invoke_agent") for s in spans), spans
    assert any(s.startswith("chat") for s in spans), spans
    assert any(s.startswith("execute_tool") for s in spans), spans


def test_tracing_reads_the_standard_otel_variables(
    repo: Path, tmp_path: Path, receiver: _Receiver
) -> None:
    """The base endpoint gets /v1/traces appended, and OTEL_SERVICE_NAME names the service."""
    env = {
        "OTEL_EXPORTER_OTLP_ENDPOINT": receiver.url,
        "OTEL_SERVICE_NAME": "docs-check",
    }
    proc = _traced_run(repo, tmp_path, env)

    assert receiver.requests, proc.stderr
    assert {path for path, _, _ in receiver.requests} == {"/v1/traces"}
    assert receiver.services == {"docs-check"}


#: A child process that runs the agent with a model slower than its time limit.
SLOW_RUN = """
import importlib.util, sys, time
from pydantic_ai.messages import ModelResponse, ToolCallPart
from pydantic_ai.models.function import FunctionModel
spec = importlib.util.spec_from_file_location("ci_agent", sys.argv[1])
agent = importlib.util.module_from_spec(spec)
sys.modules["ci_agent"] = agent
spec.loader.exec_module(agent)

def slow(messages, info):
    if len(messages) == 1:
        return ModelResponse(parts=[ToolCallPart("read_file", {"path": "README.md"})])
    time.sleep(5)

sys.exit(agent.main(sys.argv[2:], model=FunctionModel(slow)))
"""


def test_tracing_flushes_on_timeout(
    repo: Path, tmp_path: Path, receiver: _Receiver
) -> None:
    """A run stopped by its time limit still sends what it traced."""
    clean = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("LANGSMITH_", "OTEL_")) and k not in agent.TOKEN_VARS
    }
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            SLOW_RUN,
            str(SCRIPT),
            "run",
            "--model",
            "unused",
            "--base",
            "base",
            "--repo",
            str(repo),
            "--out",
            str(tmp_path / "out"),
            "--timeout",
            "1",
        ],
        env={**clean, **_otlp(receiver)},
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 1 and "time limit" in proc.stderr, proc.stderr
    spans = receiver.spans
    assert any(s.startswith("execute_tool") for s in spans), spans


def test_no_tracing_without_the_environment(
    repo: Path, tmp_path: Path, receiver: _Receiver
) -> None:
    """With no OTLP endpoint set nothing is sent, even with the old LANGSMITH_* variables."""
    old = {
        "LANGSMITH_TRACING": "true",
        "LANGSMITH_ENDPOINT": receiver.url,
        "LANGSMITH_API_KEY": "k",
        "OTEL_EXPORTER_OTLP_HEADERS": "x-mlflow-experiment-id=7",
    }
    _traced_run(repo, tmp_path, old)

    assert receiver.requests == []


def test_an_added_page_must_say_why(repo: Path, tmp_path: Path) -> None:
    """A page outside the scope, checked or found, is sent back until added_because says why."""
    (repo / "docs" / "other.md").write_text("# other\nsays x\n")
    bare = {
        **REPORT,
        "checked": [
            *REPORT["checked"],
            {"subject": "docs/other.md", "against": "src/app.py", "evidence": []},
        ],
        "findings": [{**REPORT["findings"][0], "path": "docs/other.md"}],
    }
    why = {
        **bare,
        "checked": [
            *REPORT["checked"],
            {
                "subject": "docs/other.md",
                "against": "src/app.py",
                "evidence": [],
                "added_because": "it quotes x from src/app.py",
            },
        ],
    }
    rec = Recorder(reports=[bare, why])

    assert _main(repo, tmp_path, FunctionModel(rec)) == 0

    (retry,) = rec.retries
    assert "docs/other.md: not in scope, and added_because is empty" in retry
    assert "a finding on a page not in scope" in retry
    assert "README.md" not in retry, "only pages under .okf/ and docs/ count"
    markdown = (tmp_path / "out" / "report.md").read_text()
    assert "(added: it quotes x from src/app.py)" in markdown


def test_a_page_in_scope_needs_no_reason(repo: Path, tmp_path: Path) -> None:
    """The page whose sources the change touched is checked without added_because."""
    report = {
        **REPORT,
        "checked": [
            {
                "subject": "docs/how-to/run-it.md",
                "against": "src/app.py",
                "evidence": [],
            }
        ],
    }
    rec = Recorder(reports=[report])

    assert _main(repo, tmp_path, FunctionModel(rec)) == 0

    assert rec.retries == []


def test_render_offers_no_kmctl_verify() -> None:
    """The PR comment lists the pages that hold and offers no kmctl verify command (ADR 0067)."""
    live = agent.render(agent.Report.model_validate_json(FIXTURE.read_text()))
    held = agent.render(
        agent.Report(
            summary="It holds.",
            checked=[
                agent.Checked(
                    subject=".okf/decisions/0001-a.md",
                    against="src/app.py",
                    evidence=[],
                )
            ],
            findings=[],
        )
    )

    assert "Still hold: ADR 0001." in held
    for markdown in (live, held):
        assert "kmctl verify" not in markdown
        assert "--by human:" not in markdown


# suggest: one Commit suggestion per draft decision a pull request adds --------

#: The time a suggestion is posted at in these tests.
SUGGEST_TIME = datetime(2026, 11, 30, 12, 0, 0, tzinfo=UTC)


def _kmctl(repo: Path, *words: str) -> None:
    """Run kmctl ``words`` on ``repo`` in process."""
    from typer.testing import CliRunner

    from kmctl import app

    done = CliRunner().invoke(app, [*words, "--path", str(repo)])
    assert done.exit_code == 0, done.output


def _draft(repo: Path, title: str, decision: str = "", filled: bool = True) -> Path:
    """Write draft decision ``title`` with kmctl's library and return its path.

    Its Decision section holds ``decision``; when ``filled``, each section
    still empty gets a line, so the record can be accepted.
    """
    from kmctl.concepts import new_concept

    new_concept(repo, "decision", title, f"{title}.", draft=True)
    [path] = sorted((repo / ".okf" / "decisions").glob("0*.md"))[-1:]
    text = path.read_text()
    if decision:
        text = text.replace("## Decision\n", f"## Decision\n\n{decision}\n")
    if filled:
        for heading, line in (
            ("## Context", "Jobs pile up."),
            ("### Who this affects", "The worker team."),
            ("## Decision", "We chose a queue."),
            ("### What becomes easier", "- Workers poll."),
            ("### What becomes harder", "- One more service."),
            ("### Risks we accept", "- A full queue drops jobs."),
            ("## Revisit when", "- Jobs need no retries."),
        ):
            if f"{heading}\n\n<!--" in text:
                text = text.replace(f"{heading}\n", f"{heading}\n\n{line}\n")
    path.write_text(text)
    return path


@pytest.fixture
def pr_repo(tmp_path: Path) -> Path:
    """main holds draft 0002 and is origin/main; the checkout is branch feature."""
    path = tmp_path / "pr-repo"
    path.mkdir()
    _git(path, "init", "-q", "-b", "main")
    _kmctl(path, "init")
    _draft(path, "Use a queue")
    _git(path, "add", "-A")
    _git(path, "commit", "-q", "-m", "main")
    _git(path, "update-ref", "refs/remotes/origin/main", "main")
    _git(path, "switch", "-q", "-c", "feature")
    return path


def _commit_all(repo: Path, message: str) -> str:
    """Commit everything in ``repo``; return the new head."""
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", message)
    return _git(repo, "rev-parse", "HEAD").strip()


def _review_gh(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    login: str = "ada",
    fork: bool = False,
    bot: bool = False,
) -> Path:
    """Put a gh on PATH that serves pull request 12 and keeps its review comments in review.json."""
    bin_dir = tmp_path / "review-gh-bin"
    bin_dir.mkdir()
    store = tmp_path / "review.json"
    store.write_text("[]")
    view = {
        "url": "https://github.com/o/r/pull/12",
        "isCrossRepository": fork,
        "author": {"login": login, "is_bot": bot},
    }
    (bin_dir / "gh").write_text(
        f"#!{sys.executable}\n"
        "import json, sys\n"
        "args = sys.argv[1:]\n"
        f"store = {str(store)!r}\n"
        "comments = json.load(open(store))\n"
        "method = args[args.index('-X') + 1] if '-X' in args else 'GET'\n"
        "url = next((a for a in args if a.startswith('repos/')), '')\n"
        "if method == 'DELETE':\n"
        "    n = int(url.rsplit('/', 1)[1])\n"
        "    comments = [c for c in comments if c['id'] != n]\n"
        "elif method == 'PATCH':\n"
        "    payload = json.load(open(args[args.index('--input') + 1]))\n"
        "    n = int(url.rsplit('/', 1)[1])\n"
        "    [c.update(payload) for c in comments if c['id'] == n]\n"
        "elif args[:2] == ['api', 'graphql']:\n"
        "    import os\n"
        f"    calls = {str(store)!r} + '.graphql'\n"
        "    seen = json.load(open(calls)) if os.path.exists(calls) else []\n"
        "    json.dump(seen + [args], open(calls, 'w'))\n"
        "    if os.environ.get('FAKE_GH_GRAPHQL_FAILS'):\n"
        "        sys.exit(1)\n"
        "elif args[:2] == ['pr', 'view']:\n"
        f"    print(json.dumps({view!r}))\n"
        "elif args[0] == 'api' and '--input' in args:\n"
        "    payload = json.load(open(args[args.index('--input') + 1]))\n"
        "    n = max([c['id'] for c in comments], default=0) + 1\n"
        "    comments.append({**payload, 'id': n, 'node_id': f'N{n}', 'line': payload.get('line'),\n"
        "                     'subject_type': payload.get('subject_type', 'line'),\n"
        "                     'user': {'login': 'github-actions[bot]', 'type': 'Bot'}})\n"
        "    print(json.dumps(comments[-1]))\n"
        "elif args[0] == 'api':\n"
        "    print(json.dumps([comments]))\n"
        "json.dump(comments, open(store, 'w'))\n"
    )
    (bin_dir / "gh").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    return store


def _suggest(repo: Path, head: str) -> int:
    """Run ``agent.py suggest`` on pull request 12 of ``repo`` at ``head``, at a fixed time."""
    args = agent.parser().parse_args(
        [
            "suggest",
            "--pr",
            "12",
            "--base",
            "origin/main",
            "--head",
            head,
            "--repo",
            str(repo),
        ]
    )
    return agent.suggest(args, now=SUGGEST_TIME)


def _quoted(body: str) -> str:
    """The quoted lines of a comment ``body``: the decision it shows, not the suggested text."""
    return "\n".join(line for line in body.splitlines() if line.startswith(">"))


def _base_draft_without_comments(repo: Path) -> Path:
    """Strip the template's comments from draft 0002 on main, which feature then starts from."""
    from kmctl.accept import without_comments

    path = repo / ".okf" / "decisions" / "0002-use-a-queue.md"
    _git(repo, "switch", "-q", "main")
    path.write_text(without_comments(path.read_text()))
    _commit_all(repo, "drop the draft's comments")
    _git(repo, "update-ref", "refs/remotes/origin/main", "main")
    _git(repo, "switch", "-q", "feature")
    _git(repo, "reset", "-q", "--hard", "main")
    return path


def test_suggest_added_draft_html_comments_are_gone_once_applied(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The one suggestion for a draft new wrote removes all its comments, as kmctl accept does."""
    from kmctl.accept import accepted_text

    path = _draft(pr_repo, "Use a stream", "We chose a stream over a queue.")
    head = _commit_all(pr_repo, "add a draft")
    store = _review_gh(tmp_path, monkeypatch)
    text = path.read_text()
    assert "<!--" in text

    assert _suggest(pr_repo, head) == 0

    [comment] = json.loads(store.read_text())
    applied = _apply(text, comment)
    assert applied == accepted_text(text, "human:ada", SUGGEST_TIME)
    assert "<!--" not in applied


def test_suggest_base_draft_html_comments_outside_the_diff_fall_back_to_kmctl_accept(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A draft on the base with comments the diff does not show gets a file comment naming kmctl accept, never a partial suggestion."""
    path = pr_repo / ".okf" / "decisions" / "0002-use-a-queue.md"
    path.write_text(
        re.sub(r"(?m)^  at: .*$", "  at: 2026-11-30T00:00:00Z", path.read_text())
    )
    head = _commit_all(pr_repo, "edit next to the status line")
    store = _review_gh(tmp_path, monkeypatch)

    assert _suggest(pr_repo, head) == 0

    [comment] = json.loads(store.read_text())
    assert comment["subject_type"] == "file"
    assert "kmctl accept 2" in comment["body"]
    assert "```suggestion" not in comment["body"]


def _apply(text: str, comment: dict) -> str:
    """``text`` with ``comment``'s suggestion applied, as Commit suggestion does."""
    block = re.search(r"```suggestion\n(.*?)```", comment["body"], re.DOTALL)
    assert block is not None, comment["body"]
    lines = text.split("\n")
    start = comment.get("start_line") or comment["line"]
    new = block.group(1).removesuffix("\n").split("\n")
    return "\n".join(lines[: start - 1] + new + lines[comment["line"] :])


def test_suggest_posts_one_suggestion_per_added_draft_that_accepts_it(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The added draft gets one suggestion whose bytes are the accept function's; the base draft gets none."""
    from kmctl.accept import accepted_text

    sentence = "We chose a stream over a queue because jobs arrive in bursts."
    path = _draft(pr_repo, "Use a stream", f"{sentence} Also rejected: a cron job.")
    head = _commit_all(pr_repo, "add a draft")
    store = _review_gh(tmp_path, monkeypatch)
    rel = path.relative_to(pr_repo).as_posix()

    assert _suggest(pr_repo, head) == 0

    [comment] = json.loads(store.read_text())
    text = path.read_text()
    assert comment["path"] == rel and comment["commit_id"] == head
    assert comment["side"] == "RIGHT"
    assert comment["body"].startswith(agent.SUGGEST_MARK.format(path=rel))
    assert f"> {sentence}\n" in comment["body"]
    assert "Also rejected" not in _quoted(comment["body"])
    assert "`human:ada`" in comment["body"]
    assert f"https://github.com/o/r/blob/{head}/{rel}" in comment["body"]
    assert _apply(text, comment) == accepted_text(text, "human:ada", SUGGEST_TIME)


@pytest.mark.parametrize("status", ["stable", "deprecated"])
def test_suggest_unaccepted_record_gets_the_accept_suggestion(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, status: str
) -> None:
    """An added record set to another status with no human entry gets the suggestion, which adds the entry and keeps its status."""
    from kmctl.accept import accepted_text

    path = _draft(pr_repo, "Use a stream", "We chose a stream over a queue.")
    path.write_text(path.read_text().replace("status: draft\n", f"status: {status}\n"))
    head = _commit_all(pr_repo, "add a record set stable by hand")
    store = _review_gh(tmp_path, monkeypatch)

    assert _suggest(pr_repo, head) == 0

    [comment] = json.loads(store.read_text())
    text = path.read_text()
    assert (
        f"has status {status}, but no verified entry names a person" in comment["body"]
    )
    assert "is a draft decision" not in comment["body"]
    applied = _apply(text, comment)
    assert applied == accepted_text(text, "human:ada", SUGGEST_TIME)
    assert f"status: {status}\n" in applied and "by: human:ada" in applied


def test_suggest_unaccepted_skips_a_record_a_person_accepted(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An added stable record with a human verified entry gets no suggestion."""
    path = _draft(pr_repo, "Use a stream", "We chose a stream over a queue.")
    path.write_text(
        path.read_text().replace(
            "status: draft\n",
            "status: stable\nverified:\n  - by: human:bob\n    at: 2026-01-01T00:00:00Z\n",
        )
    )
    head = _commit_all(pr_repo, "add an accepted record")
    store = _review_gh(tmp_path, monkeypatch)

    assert _suggest(pr_repo, head) == 0

    assert json.loads(store.read_text()) == []


def test_suggest_unaccepted_skips_a_renamed_base_record(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A stable record already on the base with no human entry is never asked to be accepted, even when the pull request renames it."""
    _git(pr_repo, "switch", "-q", "main")
    path = _draft(pr_repo, "Use a stream", "We chose a stream over a queue.")
    path.write_text(path.read_text().replace("status: draft\n", "status: stable\n"))
    _commit_all(pr_repo, "main: an old record nobody accepted")
    _git(pr_repo, "update-ref", "refs/remotes/origin/main", "main")
    _git(pr_repo, "switch", "-q", "feature")
    _git(pr_repo, "merge", "-q", "--ff-only", "main")
    _git(pr_repo, "mv", str(path), str(path.with_name("0003-use-a-log.md")))
    head = _commit_all(pr_repo, "rename it")
    store = _review_gh(tmp_path, monkeypatch)

    assert _suggest(pr_repo, head) == 0

    assert json.loads(store.read_text()) == []


def test_suggest_unaccepted_record_in_a_subfolder_bundle_gets_the_suggestion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With the bundle in a subfolder of the git repository, as the action's path input allows, an added unaccepted record gets its suggestion, on the path and link GitHub names from the repository root."""
    outer = tmp_path / "outer"
    pkg = outer / "pkg"
    pkg.mkdir(parents=True)
    _git(outer, "init", "-q", "-b", "main")
    _kmctl(pkg, "init")
    _commit_all(outer, "main")
    _git(outer, "update-ref", "refs/remotes/origin/main", "main")
    _git(outer, "switch", "-q", "-c", "feature")
    path = _draft(pkg, "Use a stream", "We chose a stream over a queue.")
    path.write_text(path.read_text().replace("status: draft\n", "status: stable\n"))
    head = _commit_all(outer, "add a record set stable by hand")
    store = _review_gh(tmp_path, monkeypatch)

    assert _suggest(pkg, head) == 0

    comments = json.loads(store.read_text())
    rooted = path.relative_to(outer).as_posix()
    assert [c["path"] for c in comments] == [rooted], "GitHub names files from the root"
    assert f"https://github.com/o/r/blob/{head}/{rooted}" in comments[0]["body"]
    assert "no verified entry names a person" in comments[0]["body"]


def test_suggest_quotes_the_description_of_an_old_record(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A record whose Decision section does not open with We chose is quoted by its description."""
    _draft(pr_repo, "Use a log", "Logs are kept for a year.")
    head = _commit_all(pr_repo, "add a draft")
    store = _review_gh(tmp_path, monkeypatch)

    assert _suggest(pr_repo, head) == 0

    [comment] = json.loads(store.read_text())
    assert "> Use a log.\n" in comment["body"]
    assert "Logs are kept" not in _quoted(comment["body"])


def test_suggest_second_run_posts_nothing_and_an_outdated_comment_is_reposted(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _draft(pr_repo, "Use a stream")
    head = _commit_all(pr_repo, "add a draft")
    store = _review_gh(tmp_path, monkeypatch)

    assert _suggest(pr_repo, head) == 0
    assert _suggest(pr_repo, head) == 0
    assert len(json.loads(store.read_text())) == 1

    comments = json.loads(store.read_text())
    comments[0]["line"] = None  # GitHub's REST API: an outdated comment has no line
    store.write_text(json.dumps(comments))
    assert _suggest(pr_repo, head) == 0
    assert len(json.loads(store.read_text())) == 2


def test_suggest_ignores_a_person_s_comment_that_carries_the_mark(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _draft(pr_repo, "Use a stream")
    head = _commit_all(pr_repo, "add a draft")
    store = _review_gh(tmp_path, monkeypatch)
    rel = path.relative_to(pr_repo).as_posix()
    forged = {
        "id": 1,
        "path": rel,
        "line": 9,
        "subject_type": "line",
        "body": agent.SUGGEST_MARK.format(path=rel),
        "user": {"login": "mallory", "type": "User"},
    }
    store.write_text(json.dumps([forged]))

    assert _suggest(pr_repo, head) == 0

    assert len(json.loads(store.read_text())) == 2


@pytest.mark.parametrize(
    ("kind", "said"),
    [("fork", "from a fork"), ("bot", "is a bot")],
)
def test_suggest_skips_a_fork_or_a_bot_with_a_notice(
    pr_repo: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    kind: str,
    said: str,
) -> None:
    _draft(pr_repo, "Use a stream")
    head = _commit_all(pr_repo, "add a draft")
    store = _review_gh(
        tmp_path,
        monkeypatch,
        login="app/dependabot" if kind == "bot" else "ada",
        fork=kind == "fork",
        bot=kind == "bot",
    )

    assert _suggest(pr_repo, head) == 0

    out = capsys.readouterr().out
    assert out.startswith("::notice::") and said in out
    assert "kmctl accept N" in out
    assert json.loads(store.read_text()) == []


@pytest.mark.parametrize("draft", [True, False])
def test_suggest_skips_a_draft_pull_request(
    pr_repo: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    draft: bool,
) -> None:
    """On a draft, suggest posts no comment and says why; on a ready one it posts."""
    _draft(pr_repo, "Use a stream")
    head = _commit_all(pr_repo, "add a draft")
    store = _review_gh(tmp_path, monkeypatch)
    _event(tmp_path, monkeypatch, "pull_request", {"pull_request": {"draft": draft}})

    assert _suggest(pr_repo, head) == 0

    out = capsys.readouterr().out
    if draft:
        assert json.loads(store.read_text()) == []
        assert "is a draft" in out and "ready for review" in out
    else:
        assert len(json.loads(store.read_text())) == 1


def test_suggest_comments_on_the_file_when_an_added_draft_s_lines_are_outside_the_diff(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A base draft renamed under a new slug is added by file, but its diff shows no lines: a file comment names the CLI."""
    from kmctl.mv import mv

    mv(pr_repo, "decisions/0002-use-a-queue", "decisions/0002-use-a-bus")
    head = _commit_all(pr_repo, "rename")
    store = _review_gh(tmp_path, monkeypatch)

    assert _suggest(pr_repo, head) == 0
    assert _suggest(pr_repo, head) == 0

    [comment] = json.loads(store.read_text())
    assert comment["subject_type"] == "file"
    assert comment["path"] == ".okf/decisions/0002-use-a-bus.md"
    assert "kmctl accept 2" in comment["body"]
    assert "```suggestion" not in comment["body"]


def test_suggest_base_draft_gets_a_suggestion_only_when_its_status_line_is_in_the_diff(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from kmctl.accept import accepted_text

    path = _base_draft_without_comments(pr_repo)
    path.write_text(path.read_text() + "\n- Workers poll every 5 seconds.\n")
    far = _commit_all(pr_repo, "edit the body")
    store = _review_gh(tmp_path, monkeypatch)

    assert _suggest(pr_repo, far) == 0
    assert json.loads(store.read_text()) == []

    path.write_text(
        re.sub(r"(?m)^  at: .*$", "  at: 2026-11-30T00:00:00Z", path.read_text())
    )
    near = _commit_all(pr_repo, "edit next to the status line")
    assert _suggest(pr_repo, near) == 0

    [comment] = json.loads(store.read_text())
    text = path.read_text()
    assert _apply(text, comment) == accepted_text(text, "human:ada", SUGGEST_TIME)


def _return_to_draft(repo: Path, base_head: str, head_head: str) -> Path:
    """Accept record 0002 on main as ``base_head`` front matter says, then set it back to draft on feature as ``head_head`` says.

    Each argument is the front matter between the ``generated`` block and the
    closing ``---``. The body loses the template's comments, as an accepted
    record has none. This is the shape of a pull request that rewrites an
    accepted record and returns it to draft, as JasperHG90/Leo#7 did.
    """
    from kmctl.accept import without_comments

    path = repo / ".okf" / "decisions" / "0002-use-a-queue.md"
    text = without_comments(path.read_text())
    top, rest = text.split("status: draft\n", 1)
    body = rest.split("---\n", 1)[1]
    _git(repo, "switch", "-q", "main")
    path.write_text(top + base_head + "---\n" + body)
    _commit_all(repo, "accept 0002")
    _git(repo, "update-ref", "refs/remotes/origin/main", "main")
    _git(repo, "switch", "-q", "feature")
    _git(repo, "reset", "-q", "--hard", "main")
    path.write_text(top + head_head + "---\n" + body)
    return path


def _deleted_rows(repo: Path, head: str, rel: str) -> set[int]:
    """The head-side lines of ``rel`` that a deleted row of the diff from origin/main sits just before."""
    cuts, line = set(), 0
    diff = _git(repo, "diff", "--unified=3", "origin/main", head, "--", rel)
    for row in diff.splitlines():
        if match := re.match(r"^@@ -\S+ \+(\d+)", row):
            line = int(match.group(1))
        elif row.startswith("-") and not row.startswith("---"):
            cuts.add(line)
        elif row.startswith((" ", "+")) and not row.startswith("+++"):
            line += 1
    return cuts


def _apply_all(text: str, comments: list[dict]) -> str:
    """``text`` with every comment's suggestion applied, bottom first, as a batch commit does."""
    for comment in sorted(comments, key=lambda c: c["line"], reverse=True):
        text = _apply(text, comment)
    return text


_ACCEPTED = (
    "status: stable\n"
    "sources:\n"
    '  - resource: "src/queue.py"\n'
    "verified:\n"
    "  - by: human:bob\n"
    "    at: 2026-11-01T00:00:00Z\n"
)
_BACK_TO_DRAFT = 'status: draft\nsources:\n  - resource: "src/queue.py"\nrelated: []\n'


def test_suggest_splits_around_deleted_lines(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A record set back to draft with its verified block deleted gets one suggestion per edit, none over a deleted row."""
    from kmctl.accept import accepted_text

    path = _return_to_draft(pr_repo, _ACCEPTED, _BACK_TO_DRAFT)
    head = _commit_all(pr_repo, "return 0002 to draft")
    store = _review_gh(tmp_path, monkeypatch)
    rel = path.relative_to(pr_repo).as_posix()

    assert _suggest(pr_repo, head) == 0

    comments = json.loads(store.read_text())
    assert len(comments) == 2
    cuts = _deleted_rows(pr_repo, head, rel)
    assert cuts, "the fixture must delete lines inside the accept range"
    for comment in comments:
        start = comment.get("start_line") or comment["line"]
        assert comment["side"] == "RIGHT"
        assert not any(start < cut <= comment["line"] for cut in cuts), comment
        assert comment["body"].startswith(agent.SUGGEST_MARK.format(path=rel))
        assert "batch" in comment["body"]
    text = path.read_text()
    assert _apply_all(text, comments) == accepted_text(text, "human:ada", SUGGEST_TIME)


def test_suggest_falls_back_to_kmctl_accept(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The status line is in the diff but the end of the front matter is not: a file comment names kmctl accept 2."""
    sources = "".join(f'  - resource: "src/part{n}.py"\n' for n in range(10))
    base = (
        "status: stable\nverified:\n  - by: human:bob\n    at: 2026-11-01T00:00:00Z\n"
        f"sources:\n{sources}related: []\n"
    )
    path = _return_to_draft(
        pr_repo, base, f"status: draft\nsources:\n{sources}related: []\n"
    )
    head = _commit_all(pr_repo, "return 0002 to draft")
    store = _review_gh(tmp_path, monkeypatch)

    assert _suggest(pr_repo, head) == 0
    assert _suggest(pr_repo, head) == 0

    [comment] = json.loads(store.read_text())
    assert comment["subject_type"] == "file"
    assert comment["path"] == path.relative_to(pr_repo).as_posix()
    assert "kmctl accept 2" in comment["body"]
    assert "```suggestion" not in comment["body"]
    assert "this pull request adds" not in comment["body"]


def test_suggest_base_draft_with_only_its_last_lines_in_the_diff_gets_nothing(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A draft already on the base whose diff shows the end of its front matter but not its status line is not this pull request's to accept."""
    sources = "".join(f'  - resource: "src/part{n}.py"\n' for n in range(10))
    draft = f"status: draft\nsources:\n{sources}"
    _return_to_draft(
        pr_repo, draft + "related: []\n", draft + 'related: ["/decisions/0001.md"]\n'
    )
    head = _commit_all(pr_repo, "edit the end of the front matter")
    store = _review_gh(tmp_path, monkeypatch)

    assert _suggest(pr_repo, head) == 0

    assert json.loads(store.read_text()) == []


def test_suggest_split_pair_is_posted_once_and_again_when_half_goes_stale(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A current pair is left alone; a pair with one outdated half is removed and posted whole again."""
    from kmctl.accept import accepted_text

    path = _return_to_draft(pr_repo, _ACCEPTED, _BACK_TO_DRAFT)
    head = _commit_all(pr_repo, "return 0002 to draft")
    store = _review_gh(tmp_path, monkeypatch)

    assert _suggest(pr_repo, head) == 0
    assert _suggest(pr_repo, head) == 0
    first = json.loads(store.read_text())
    assert len(first) == 2

    first[0]["line"] = None  # GitHub's REST API: an outdated comment has no line
    store.write_text(json.dumps(first))
    assert _suggest(pr_repo, head) == 0

    again = json.loads(store.read_text())
    assert len(again) == 2
    assert all(c["line"] is not None for c in again)
    text = path.read_text()
    assert _apply_all(text, again) == accepted_text(text, "human:ada", SUGGEST_TIME)


def test_suggest_refuses_when_git_cannot_compare_with_the_base(
    pr_repo: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A head that shares no history with the base is refused, and nothing is posted."""
    _git(pr_repo, "checkout", "-q", "--orphan", "lone")
    head = _commit_all(pr_repo, "no shared history")
    store = _review_gh(tmp_path, monkeypatch)

    code = agent.main(
        ["suggest", "--pr", "12", "--base", "origin/main", "--head", head]
        + ["--repo", str(pr_repo)]
    )

    assert code == 2
    assert "fetch the base and full history" in capsys.readouterr().err
    assert json.loads(store.read_text()) == []


def test_suggest_comment_is_addressed_to_the_author_alone() -> None:
    """The suggestion says only the author named in ``by`` should commit it, so no reviewer accepts in their name."""
    body = agent.suggestion_body(
        "<!-- m -->",
        "https://x/l",
        "0002-x.md",
        "We chose A.",
        "human:ada",
        2,
        ["status: stable"],
    )
    assert "for ada, the pull request's author" in body
    assert "only ada should click **Commit suggestion**" in body
    assert "If you stand behind it" not in body


# suggest on an unfilled draft: one comment that says what is missing ----------


def _unfilled_mark(path: Path, repo: Path) -> str:
    return agent.UNFILLED_MARK.format(path=path.relative_to(repo).as_posix())


def test_suggest_unfilled_draft_gets_one_comment_and_no_suggestion(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An unfilled draft gets one comment, marked as unfilled, naming each gap; a second run posts nothing."""
    path = _draft(pr_repo, "Use a stream", "We chose TODO.", filled=False)
    head = _commit_all(pr_repo, "add an unfilled draft")
    store = _review_gh(tmp_path, monkeypatch)

    assert _suggest(pr_repo, head) == 0
    assert _suggest(pr_repo, head) == 0

    [comment] = json.loads(store.read_text())
    body = comment["body"]
    assert body.startswith(_unfilled_mark(path, pr_repo))
    assert not body.startswith(agent.SUGGEST_MARK.split("{")[0])
    assert "```suggestion" not in body
    assert "## Context is empty" in body and "## Revisit when is empty" in body
    assert "holds TODO: We chose TODO." in body
    assert comment["subject_type"] == "file"


def test_suggest_unfilled_comment_is_edited_when_what_is_missing_changes(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _draft(pr_repo, "Use a stream", "We chose a stream.", filled=False)
    store = _review_gh(tmp_path, monkeypatch)
    assert _suggest(pr_repo, _commit_all(pr_repo, "add")) == 0
    [first] = json.loads(store.read_text())
    path.write_text(
        path.read_text().replace("We chose a stream.", "We chose a stream. Also: logs.")
    )
    assert _suggest(pr_repo, _commit_all(pr_repo, "same gaps")) == 0
    assert json.loads(store.read_text()) == [first]

    path.write_text(path.read_text().replace("## Context\n", "## Context\n\nJobs.\n"))
    assert _suggest(pr_repo, _commit_all(pr_repo, "fill the context")) == 0

    [comment] = json.loads(store.read_text())
    assert comment["id"] == first["id"]
    assert "## Context is empty" in first["body"]
    assert "## Context is empty" not in comment["body"]
    assert "## Revisit when is empty" in comment["body"]


@pytest.mark.parametrize("outdated", [False, True])
def test_suggest_unfilled_comment_is_deleted_and_the_suggestion_posted_once_filled(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, outdated: bool
) -> None:
    """A filled record loses its unfilled comment, current or outdated, and gets the Commit suggestion."""
    from kmctl.accept import accepted_text

    path = _draft(pr_repo, "Use a stream", "We chose a stream.", filled=False)
    store = _review_gh(tmp_path, monkeypatch)
    assert _suggest(pr_repo, _commit_all(pr_repo, "add")) == 0
    if outdated:
        comments = json.loads(store.read_text())
        comments[0] |= {"subject_type": "line", "line": None}
        store.write_text(json.dumps(comments))

    text = path.read_text()
    for heading in (
        "## Context",
        "### Who this affects",
        "### What becomes easier",
        "### What becomes harder",
        "### Risks we accept",
        "## Revisit when",
    ):
        text = text.replace(f"{heading}\n", f"{heading}\n\nFilled.\n")
    path.write_text(text)
    head = _commit_all(pr_repo, "fill it in")
    assert _suggest(pr_repo, head) == 0

    [comment] = json.loads(store.read_text())
    assert comment["body"].startswith(
        agent.SUGGEST_MARK.format(path=path.relative_to(pr_repo).as_posix())
    )
    assert _apply(text, comment) == accepted_text(text, "human:ada", SUGGEST_TIME)


def test_suggest_unfilled_after_a_suggestion_removes_the_stale_suggestion(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A draft that got a suggestion and then a TODO loses the suggestion and gets the unfilled comment."""
    path = _draft(pr_repo, "Use a stream")
    store = _review_gh(tmp_path, monkeypatch)
    assert _suggest(pr_repo, _commit_all(pr_repo, "add")) == 0
    assert "```suggestion" in json.loads(store.read_text())[0]["body"]

    path.write_text(path.read_text() + "\nFIXME: name the owner.\n")
    assert _suggest(pr_repo, _commit_all(pr_repo, "add a FIXME")) == 0

    [comment] = json.loads(store.read_text())
    assert comment["body"].startswith(_unfilled_mark(path, pr_repo))
    assert "holds FIXME: FIXME: name the owner." in comment["body"]


def _stable(repo: Path, title: str) -> Path:
    """Write stable decision ``title``, filled in and accepted by human:ada, with kmctl's library and return its path."""
    path = _draft(repo, title)
    path.write_text(
        path.read_text().replace(
            "status: draft\n",
            "status: stable\nverified:\n  - by: human:ada\n    at: 2026-01-01T00:00:00Z\n",
        )
    )
    return path


def _clash(pr_repo: Path, title: str) -> str:
    """On main (origin/main), add stable decision ``title`` and return to feature."""
    _git(pr_repo, "switch", "-q", "main")
    _stable(pr_repo, title)
    _commit_all(pr_repo, f"main: {title}")
    _git(pr_repo, "update-ref", "refs/remotes/origin/main", "main")
    _git(pr_repo, "switch", "-q", "feature")
    return _git(pr_repo, "rev-parse", "HEAD").strip()


def _renumber_comments(store: Path) -> list[dict]:
    """The renumber comments in the fake gh's store."""
    return [
        c
        for c in json.loads(store.read_text())
        if c["body"].startswith("<!-- kmctl:renumber ")
    ]


def _clash_pr(pr_repo: Path) -> tuple[Path, str]:
    """feature adds stable record 0003-use-a-stream; then main adds 0003-use-a-bus. Returns the record and the head."""
    path = _stable(pr_repo, "Use a stream")
    _commit_all(pr_repo, "feature: a record")
    head = _clash(pr_repo, "Use a bus")
    assert path.name == "0003-use-a-stream.md"
    return path, head


def test_suggest_renumber_comment_posted_with_the_cli_and_the_agent_fix(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A record whose number main took gets one file comment naming main's record, the new number and both fixes."""
    path, head = _clash_pr(pr_repo)
    store = _review_gh(tmp_path, monkeypatch)
    rel = path.relative_to(pr_repo).as_posix()

    assert _suggest(pr_repo, head) == 0

    [comment] = json.loads(store.read_text())
    body = comment["body"]
    assert body.startswith(f"<!-- kmctl:renumber {rel} -->\n")
    assert comment["path"] == rel and comment["subject_type"] == "file"
    assert "0003-use-a-bus.md" in body
    assert "**0004**" in body
    assert "git fetch origin" in body
    assert "kmctl check --fix --base origin/main" in body
    assert '"Renumber this to 0004"' in body
    assert "```suggestion" not in body


def test_suggest_renumber_comment_in_a_subfolder_bundle_names_the_root_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With the bundle in a subfolder, the renumber comment sits on the path GitHub names from the repository root."""
    outer = tmp_path / "outer"
    pkg = outer / "pkg"
    pkg.mkdir(parents=True)
    _git(outer, "init", "-q", "-b", "main")
    _kmctl(pkg, "init")
    _draft(pkg, "Use a queue")
    _commit_all(outer, "main")
    _git(outer, "update-ref", "refs/remotes/origin/main", "main")
    _git(outer, "switch", "-q", "-c", "feature")
    path, head = _clash_pr(pkg)
    store = _review_gh(tmp_path, monkeypatch)

    assert _suggest(pkg, head) == 0

    [comment] = _renumber_comments(store)
    rooted = path.relative_to(outer).as_posix()
    assert comment["path"] == rooted
    assert f"https://github.com/o/r/blob/{head}/{rooted}" in comment["body"]


def test_suggest_renumber_comment_lifecycle_current_edited_deleted(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A current comment is left alone, a new target edits it, and a fixed clash deletes it."""
    from kmctl.mv import fix_decision_numbers

    _, head = _clash_pr(pr_repo)
    store = _review_gh(tmp_path, monkeypatch)
    assert _suggest(pr_repo, head) == 0
    [first] = _renumber_comments(store)

    assert _suggest(pr_repo, head) == 0
    assert _renumber_comments(store) == [first]

    head = _clash(pr_repo, "Use a log")  # main takes 0004 too
    assert _suggest(pr_repo, head) == 0
    [edited] = _renumber_comments(store)
    assert edited["id"] == first["id"]
    assert '"Renumber this to 0005"' in edited["body"]
    assert "0004" not in edited["body"].split("\n", 2)[2].replace("0005", "")

    assert fix_decision_numbers(pr_repo, "origin/main")
    head = _commit_all(pr_repo, "renumber")
    assert _suggest(pr_repo, head) == 0
    assert _renumber_comments(store) == []  # resolved: its open marker is gone


def test_suggest_renumber_comment_lifecycle_edited_when_the_base_record_is_renamed(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """main renames the record holding the number: same target, but the comment names the new name."""
    from kmctl.mv import mv

    _, head = _clash_pr(pr_repo)
    store = _review_gh(tmp_path, monkeypatch)
    assert _suggest(pr_repo, head) == 0
    _git(pr_repo, "switch", "-q", "main")
    mv(pr_repo, "decisions/0003-use-a-bus", "decisions/0003-use-a-message-bus")
    _commit_all(pr_repo, "main: rename")
    _git(pr_repo, "update-ref", "refs/remotes/origin/main", "main")
    _git(pr_repo, "switch", "-q", "feature")

    assert _suggest(pr_repo, head) == 0

    [comment] = _renumber_comments(store)
    assert "0003-use-a-message-bus.md" in comment["body"]
    assert "0003-use-a-bus.md" not in comment["body"]


def _graphql_calls(store: Path) -> list[list[str]]:
    """The gh api graphql calls the fake gh saw."""
    calls = Path(f"{store}.graphql")
    return json.loads(calls.read_text()) if calls.exists() else []


def _fixed_clash(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[Path, dict, str]:
    """A clash commented on, then fixed with kmctl's renumber; returns the store, the comment and the fixed head."""
    from kmctl.mv import fix_decision_numbers

    _, head = _clash_pr(pr_repo)
    store = _review_gh(tmp_path, monkeypatch)
    assert _suggest(pr_repo, head) == 0
    [comment] = _renumber_comments(store)
    assert fix_decision_numbers(pr_repo, "origin/main")
    return store, comment, _commit_all(pr_repo, "renumber")


def test_suggest_renumber_resolved_minimized_not_deleted(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A fixed clash's comment stays: marked resolved, said so, and minimized as RESOLVED."""
    store, comment, head = _fixed_clash(pr_repo, tmp_path, monkeypatch)

    assert _suggest(pr_repo, head) == 0

    [kept] = json.loads(store.read_text())
    rel = comment["path"]
    assert kept["id"] == comment["id"]
    assert kept["body"].startswith(
        f"<!-- kmctl:renumber-resolved {rel} -->\n**Resolved:**"
    )
    assert comment["body"].split("\n", 1)[1] in kept["body"]
    [call] = _graphql_calls(store)
    assert "classifier: RESOLVED" in " ".join(call)
    assert f"id={comment['node_id']}" in call


def test_suggest_renumber_resolved_left_alone_and_a_new_clash_posts_again(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A later run leaves the resolved comment alone; a new clash on the record posts a new comment."""
    store, _, head = _fixed_clash(pr_repo, tmp_path, monkeypatch)
    assert _suggest(pr_repo, head) == 0
    resolved = json.loads(store.read_text())

    assert _suggest(pr_repo, head) == 0
    assert json.loads(store.read_text()) == resolved
    assert len(_graphql_calls(store)) == 1

    head = _clash(
        pr_repo, "Use a log"
    )  # main takes 0004, the renumbered record's number
    assert _suggest(pr_repo, head) == 0
    assert len(_renumber_comments(store)) == 1
    assert len(json.loads(store.read_text())) == 2


def test_suggest_renumber_minimize_refused_deletes_the_comment(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """When GitHub refuses the minimize, the comment is deleted, so a fixed clash never looks open."""
    store, _, head = _fixed_clash(pr_repo, tmp_path, monkeypatch)
    monkeypatch.setenv("FAKE_GH_GRAPHQL_FAILS", "1")

    assert _suggest(pr_repo, head) == 0

    assert json.loads(store.read_text()) == []


def test_suggest_posts_no_renumber_comment_without_a_clash(
    pr_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A stable record whose number main did not take gets no comment at all."""
    _stable(pr_repo, "Use a stream")
    head = _commit_all(pr_repo, "feature: a record")
    store = _review_gh(tmp_path, monkeypatch)

    assert _suggest(pr_repo, head) == 0

    assert json.loads(store.read_text()) == []
