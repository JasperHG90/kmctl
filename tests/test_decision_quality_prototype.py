"""The decision-quality prototype: its sample, drafts, labelling page, arm runner, scoring and README.

No test calls a model or the network: each model call goes through an
injected fake, and the arm runner's refs are temporary git repositories.
"""

from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
PROTOTYPE = ROOT / ".okf" / "prototypes" / "decision-quality"
SCRIPTS = PROTOTYPE / "scripts"
RESULTS = PROTOTYPE / "results"
GAPS = ROOT / ".okf" / "prototypes" / "decision-gaps" / "results"
FAKE_KMCTL = Path(__file__).parent / "fixtures" / "decision_quality_kmctl"
RULE = Path("packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md")
AFTER_ARM = (
    "python3 .okf/prototypes/decision-quality/scripts/run_arm.py after HEAD"
    " && python3 .okf/prototypes/decision-quality/scripts/match.py after"
    " && python3 .okf/prototypes/decision-quality/scripts/score.py"
)


def _script(name: str) -> ModuleType:
    """Import one of the prototype's scripts under a name that cannot shadow a module."""
    if str(SCRIPTS) not in sys.path:
        sys.path.append(str(SCRIPTS))
    spec = importlib.util.spec_from_file_location(
        f"decision_quality_{name}", SCRIPTS / f"{name}.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _jsonl(path: Path) -> list[dict]:
    """The JSON objects of a JSON Lines file."""
    return [json.loads(line) for line in path.read_text().splitlines() if line]


class FakeModel:
    """A model call that answers from a function of the prompt and remembers each prompt."""

    def __init__(self, answer: Callable[[str], str], cost: float = 0.01) -> None:
        """Answer each prompt with ``answer(prompt)`` at ``cost`` dollars."""
        self.answer = answer
        self.cost = cost
        self.prompts: list[str] = []

    def __call__(self, prompt: str) -> tuple[str, float | None]:
        """Record ``prompt`` and return the answer and its cost."""
        self.prompts.append(prompt)
        return self.answer(prompt), self.cost


# --- O1: the sample ---------------------------------------------------------


def test_sample_has_the_stated_categories_and_the_four_adr_units() -> None:
    """sample.json holds 30 units in the plan's category counts, with the units of ADRs 0014, 0023, 0042 and 0043."""
    sample = json.loads((RESULTS / "sample.json").read_text())
    units = sample["units"]
    counts: dict[str, int] = {}
    for unit in units:
        counts[unit["category"]] = counts.get(unit["category"], 0) + 1

    assert len(units) == 30
    assert len({u["sha"] for u in units}) == 30
    assert counts == {
        "decision": 10,
        "feature": 8,
        "gap": 4,
        "false_alarm": 4,
        "plain": 4,
    }
    adrs = {a for u in units for a in u["adrs"]}
    assert {"0014", "0023", "0042", "0043"} <= adrs


def test_sample_categories_agree_with_decision_gaps_labels() -> None:
    """Each sampled unit's category matches what decision-gaps says about it."""
    sample = _script("select_units")
    labels = json.loads((GAPS / "labels.json").read_text())
    units = {u["sha"]: u for u in _jsonl(GAPS / "units.jsonl")}
    for entry in json.loads((RESULTS / "sample.json").read_text())["units"]:
        unit = units[entry["sha"]]
        label = labels["claims"].get(entry["sha"], {}).get("label")
        if entry["category"] in ("decision", "feature"):
            assert entry["adrs"] == unit["adds_decisions"]
            kinds = sample.BUILD if entry["category"] == "decision" else sample.PRODUCT
            assert set(entry["adrs"]) <= kinds
        elif entry["category"] == "gap":
            assert label == "gap"
        elif entry["category"] == "false_alarm":
            assert label == "false_alarm"
        else:
            assert not unit["adds_decisions"] and label is None


def test_sample_rerun_writes_the_same_file(tmp_path: Path) -> None:
    """Running select_units.py again gives sample.json byte for byte."""
    out = tmp_path / "sample.json"
    subprocess.run(
        [sys.executable, str(SCRIPTS / "select_units.py"), str(out)],
        cwd=ROOT,
        check=True,
    )
    assert out.read_bytes() == (RESULTS / "sample.json").read_bytes()


# --- O1: the drafts ---------------------------------------------------------


def test_drafts_cover_every_draftable_unit_and_no_plain_negative() -> None:
    """drafts.json has one draft per unit with something to draft from, from the rewrite where one exists."""
    units = json.loads((RESULTS / "sample.json").read_text())["units"]
    drafts = json.loads((RESULTS / "drafts.json").read_text())["drafts"]
    rewrites = {p.name[:4] for p in (RESULTS / "rewrites").glob("*.md.txt")}

    for unit in units:
        if unit["category"] == "plain":
            assert unit["sha"] not in drafts
            continue
        draft = drafts[unit["sha"]]
        assert draft["text"].startswith("We chose ")
        covered = [a for a in unit["adrs"] if a in rewrites]
        expected = "rewrite" if covered else "adr" if unit["adrs"] else "judge"
        assert draft["source"] == expected
    assert set(drafts) == {u["sha"] for u in units if u["category"] != "plain"}


def test_drafts_build_compresses_once_per_unit_without_a_rewrite(
    tmp_path: Path,
) -> None:
    """build() takes a rewrite's Decision as is, calls the model once for an ADR or a judge claim, and skips plain negatives."""
    drafts = _script("drafts")
    sample = [
        {"sha": "a" * 40, "category": "decision", "adrs": ["0014"], "subject": "s"},
        {"sha": "b" * 40, "category": "feature", "adrs": ["0099"], "subject": "s"},
        {"sha": "c" * 40, "category": "gap", "adrs": [], "subject": "s"},
        {"sha": "d" * 40, "category": "plain", "adrs": [], "subject": "s"},
    ]
    judge = {"c" * 40: {"choice": "Vendor the validator.", "rejected": "Depend on it."}}
    rewrites = {
        "0014": "# T\n\n## Decision\n\nWe chose A over B because C.\n\n## Consequences\n\n- x\n"
    }
    model = FakeModel(lambda prompt: "We chose X over Y because Z.")
    out = tmp_path / "drafts.json"

    drafts.build(
        sample,
        judge,
        rewrites,
        lambda unit: "## Decision\n\nThe ADR's choice.",
        model,
        out,
    )
    written = json.loads(out.read_text())

    assert written["drafts"]["a" * 40] == {
        "source": "rewrite",
        "text": "We chose A over B because C.",
        "cost_usd": 0,
    }
    assert written["drafts"]["b" * 40]["source"] == "adr"
    assert written["drafts"]["c" * 40]["source"] == "judge"
    assert "d" * 40 not in written["drafts"]
    assert len(model.prompts) == 2
    assert "The ADR's choice." in model.prompts[0]
    assert (
        "Vendor the validator." in model.prompts[1]
        and "Depend on it." in model.prompts[1]
    )
    assert written["cost_usd"] == pytest.approx(0.02)

    drafts.build(sample, judge, rewrites, lambda unit: "", model, out)
    assert len(model.prompts) == 2  # a rerun resumes and asks nothing again


# --- O2: the labelling page -------------------------------------------------


@pytest.fixture
def label_server(
    tmp_path: Path,
) -> Iterator[tuple[ModuleType, Callable[[], str], Path]]:
    """A labelling server on a temporary gold.json, with a function that restarts it."""
    label = _script("label")
    gold = tmp_path / "gold.json"
    page = {
        "units": [
            {
                "sha": "a" * 40,
                "subject": "s",
                "intent": "",
                "files": [],
                "draft": "We chose A over B because C.",
            }
        ]
    }
    running: list[ThreadingHTTPServer] = []

    def stop() -> None:
        """Stop the running server, if any."""
        while running:
            server = running.pop()
            server.shutdown()
            server.server_close()

    def start() -> str:
        """Stop any running server and start a new one; return its base URL."""
        stop()
        server = label.make_server(gold, page, "tester", "127.0.0.1", 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        running.append(server)
        return f"http://127.0.0.1:{server.server_address[1]}"

    yield label, start, gold
    stop()


def _post(base: str, answer: dict) -> dict:
    """Post one answer to the labelling server and return the gold it saved."""
    request = urllib.request.Request(
        f"{base}/answer",
        data=json.dumps(answer).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request) as response:
        return json.loads(response.read())


def _get(base: str, path: str) -> str:
    """GET a path from the labelling server."""
    with urllib.request.urlopen(f"{base}{path}") as response:
        return response.read().decode()


def test_label_saves_each_kind_of_answer_at_once_marked_human(
    label_server: tuple[ModuleType, Callable[[], str], Path],
) -> None:
    """Every kind of answer is in gold.json as soon as it is posted, marked human:, with the shown bar sentence."""
    label, start, gold = label_server
    base = start()
    answers = [
        {"kind": "record", "key": "a" * 40, "value": True},
        {"kind": "decision", "key": "a" * 40, "value": "We chose A over D because E."},
        {"kind": "rating", "key": "rewrite/0014", "value": 4},
        {"kind": "match", "key": f"baseline/{'a' * 40}/0/0/choice", "value": False},
    ]
    for answer in answers:
        _post(base, answer)
        saved = json.loads(gold.read_text())
        entry = saved[answer["kind"]][answer["key"]]
        assert entry["value"] == answer["value"]
        assert entry["by"] == "human:tester"

    saved = json.loads(gold.read_text())
    assert saved["bar"] == label.BAR
    assert label.BAR in _get(base, "/")


def test_label_bar_is_the_pinned_sentence() -> None:
    """The bar the page shows is the plan's sentence, word for word."""
    label = _script("label")
    assert label.BAR == (
        "A decision record is written only when a choice changes how the team builds software "
        "(process, architecture, conventions, the toolchain) and no code or lint already enforces it. "
        "A product feature, or a detail of one, is not a decision by itself."
    )


def test_label_restart_keeps_saved_answers(
    label_server: tuple[ModuleType, Callable[[], str], Path],
) -> None:
    """A restarted server shows and keeps what the last one saved."""
    _, start, gold = label_server
    base = start()
    _post(base, {"kind": "record", "key": "a" * 40, "value": False})
    base = start()
    state = json.loads(_get(base, "/state"))
    assert state["record"]["a" * 40]["value"] is False
    _post(base, {"kind": "rating", "key": "original/0014", "value": 2})
    saved = json.loads(gold.read_text())
    assert saved["record"]["a" * 40]["value"] is False
    assert saved["rating"]["original/0014"]["value"] == 2


@pytest.mark.parametrize(
    "answer",
    [
        {"kind": "rating", "key": "rewrite/0014", "value": 6},
        {"kind": "record", "key": "a" * 40, "value": "yes"},
        {"kind": "decision", "key": "a" * 40, "value": "  "},
        {"kind": "verdict", "key": "a" * 40, "value": True},
    ],
)
def test_label_refuses_a_bad_answer(
    label_server: tuple[ModuleType, Callable[[], str], Path], answer: dict
) -> None:
    """A rating outside 1 to 5, a non-boolean, an empty sentence or an unknown kind is refused and not saved."""
    _, start, gold = label_server
    base = start()
    with pytest.raises(urllib.error.HTTPError) as refused:
        _post(base, answer)
    assert refused.value.code == 400
    assert not gold.exists()


def test_label_page_shows_each_unit_hidden_and_the_twenty_ratings() -> None:
    """The page lists the 30 sampled units with their drafts, hides decision sentences, and pairs each rated ADR with its rewrite."""
    label = _script("label")
    data = label.page_data()
    drafts = json.loads((RESULTS / "drafts.json").read_text())["drafts"]

    assert [u["sha"] for u in data["units"]] == [
        u["sha"] for u in json.loads((RESULTS / "sample.json").read_text())["units"]
    ]
    for unit in data["units"]:
        assert unit["draft"] == drafts.get(unit["sha"], {}).get("text", "")
        assert unit["subject"], f"change {unit['sha'][:8]} has no title on the page"
        assert not any(
            f.split(" ", 1)[1].startswith((".okf/", ".loop/")) for f in unit["files"]
        )
    keys = sorted(item["key"] for item in data["ratings"])
    assert keys == sorted(
        f"{kind}/{n}" for n in label.RATED for kind in ("original", "rewrite")
    )


def test_label_match_items_take_each_changes_first_record(tmp_path: Path) -> None:
    """Screen (4) shows the first record of each change's first sample, at most 20, and skips empty answers."""
    label = _script("label")
    rows = [
        {
            "sha": f"{i:040d}",
            "sample": s,
            "revised": [{"title": f"T{i}", "body": "## Decision\n\nWe chose A."}],
        }
        for i in range(25)
        for s in (0, 1)
    ]
    rows.append({"sha": "f" * 40, "sample": 0, "revised": []})
    (tmp_path / "baseline").mkdir()
    (tmp_path / "baseline" / "records.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows)
    )

    items = label.match_items(tmp_path)

    assert len(items) == 20
    assert items[0] == {
        "key": f"baseline/{0:040d}/0/0",
        "sha": f"{0:040d}",
        "title": "T0",
        "decision": "We chose A.",
    }


# --- O3: the arm runner -----------------------------------------------------


def _git(repo: Path, *args: str) -> None:
    """Run git in ``repo`` with a fixed identity."""
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(repo), *args],
        check=True,
        capture_output=True,
    )


def _ref_repo(tmp_path: Path, kmctl_src: Path, rule: str) -> Path:
    """A git repository whose one commit holds ``kmctl_src`` as kmctl's source and ``rule`` as its okf-bundle rule."""
    repo = tmp_path / "ref"
    shutil.copytree(
        kmctl_src,
        repo / "packages" / "kmctl" / "src",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    (repo / RULE).parent.mkdir(parents=True)
    (repo / RULE).write_text(rule)
    _git(repo, "init", "-q")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "ref")
    return repo


UNIT = {
    "sha": "e" * 40,
    "parent": None,
    "subject": "Add a cache",
    "body": "",
    "slug": None,
    "files": [["A", "src/cache.py"]],
}


def _record(words: int) -> str:
    """A writer answer with one record whose Decision has about ``words`` words."""
    body = (
        "## Context\n\nSee [x](missing.md).\n\n## Decision\n\nWe chose a cache over none because "
        + "it is fast " * (words // 3)
    )
    return json.dumps(
        [{"title": "Use a cache", "description": "One sentence.", "body": body}]
    )


def test_run_arm_context_from_the_same_ref_is_the_same_bytes(tmp_path: Path) -> None:
    """Two builds of the real kmctl's context from one ref are byte for byte equal, with no run's time or version in them."""
    run_arm = _script("run_arm")
    repo = _ref_repo(tmp_path, ROOT / "packages" / "kmctl" / "src", "The rule.\n")

    with run_arm.checkout(repo, "HEAD") as tree:
        first = run_arm.build_context(tree)
    with run_arm.checkout(repo, "HEAD") as tree:
        second = run_arm.build_context(tree)

    assert first == second
    assert "## Knowledge rule\n\nThe rule." in first
    assert "kmctl:start" in first and "kmctl briefing" in first
    assert "## Decision\n" in first and "ADR 0002" in first
    assert run_arm.FIXED_AT in first and "kmctl/VERSION" in first


def test_run_arm_never_calls_kmctl_new_and_revises_a_record_over_a_cap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """On a fixture ref whose check caps bodies at 50 words, a long record gets one revise call carrying the finding."""
    run_arm = _script("run_arm")
    log = tmp_path / "kmctl.log"
    monkeypatch.setenv("FAKE_KMCTL_LOG", str(log))
    repo = _ref_repo(tmp_path, FAKE_KMCTL, "The rule.\n")
    model = FakeModel(
        lambda prompt: (
            _record(20) if "## kmctl check findings" in prompt else _record(90)
        )
    )

    run_arm.run(
        repo, "HEAD", tmp_path / "after", [UNIT], model, history=repo, samples=1
    )

    rows = _jsonl(tmp_path / "after" / "records.jsonl")
    assert len(rows) == 1 and len(model.prompts) == 2
    assert "body has" in model.prompts[1] and "the cap is 50" in model.prompts[1]
    assert "log is behind" not in model.prompts[1]
    row = rows[0]
    assert [f["check"] for f in row["findings"]] == ["decision-length"]
    assert len(row["first"][0]["body"].split()) > len(row["revised"][0]["body"].split())
    assert row["cost_usd"] == pytest.approx(0.02)
    assert row["revised"][0]["file"].startswith("---\n")
    calls = [line.split()[0] for line in log.read_text().splitlines()]
    assert "new" not in calls and "check" in calls


def test_run_arm_gives_no_revise_call_without_content_findings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A short record on the fixture ref, and an empty answer, get no revise call; a stopped run resumes."""
    run_arm = _script("run_arm")
    monkeypatch.setenv("FAKE_KMCTL_LOG", str(tmp_path / "kmctl.log"))
    repo = _ref_repo(tmp_path, FAKE_KMCTL, "The rule.\n")
    answers = iter([_record(20), "[]", _record(20)])
    model = FakeModel(lambda prompt: next(answers))
    out = tmp_path / "after"

    run_arm.run(repo, "HEAD", out, [UNIT], model, history=repo, samples=2)
    assert len(model.prompts) == 2
    rows = _jsonl(out / "records.jsonl")
    assert [r["findings"] for r in rows] == [[], []]
    assert rows[0]["revised"] == rows[0]["first"] and rows[1]["revised"] == []

    run_arm.run(repo, "HEAD", out, [UNIT], model, history=repo, samples=3)
    assert len(model.prompts) == 3
    assert [r["sample"] for r in _jsonl(out / "records.jsonl")] == [0, 1, 2]
    assert (out / "context.md.txt").read_text().startswith(run_arm.CONTEXT_HEAD)


# --- O4: matching and scoring -----------------------------------------------


def test_match_asks_the_judge_once_per_written_record(tmp_path: Path) -> None:
    """match.py asks once per revised record, sends the gold sentence when there is one, and resumes."""
    match = _script("match")
    arm = tmp_path / "baseline"
    arm.mkdir()
    rows = [
        {
            "sha": "a" * 40,
            "sample": 0,
            "revised": [{"title": "T", "description": "D", "body": "B", "file": "F"}],
        },
        {
            "sha": "b" * 40,
            "sample": 0,
            "revised": [{"title": "U", "description": "D", "body": "B", "file": "F"}],
        },
    ]
    (arm / "records.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    gold = {"decision": {"a" * 40: {"value": "We chose A over B because C."}}}
    model = FakeModel(
        lambda p: (
            '{"choice": true, "rejected": false, "reason": true, "readability": 4}'
        )
    )

    match.match_arm(arm, gold, model)
    match.match_arm(arm, gold, model)

    written = _jsonl(arm / "matches.jsonl")
    assert len(model.prompts) == 2
    assert "We chose A over B because C." in model.prompts[0]
    assert written[0] == {
        "key": f"{'a' * 40}/0/0",
        "choice": True,
        "rejected": False,
        "reason": True,
        "readability": 4,
        "cost_usd": 0.01,
    }
    assert written[1]["choice"] is None and written[1]["readability"] == 4


def _write_fixture_results(results: Path, *, agree: bool, bar_in_rule: bool) -> None:
    """Fixture results for one arm, `fix`, with gold for three units.

    ``agree`` decides whether the judge agrees with the operator on all field
    answers and whether the readability candidates track the operator's
    ratings; ``bar_in_rule`` whether the arm's rule holds the bar sentence.
    """
    label = _script("label")
    a, b, c = "a" * 40, "b" * 40, "c" * 40
    human = {"by": "human:t", "at": "2026-11-30T00:00:00Z"}
    short = "We chose a cache over none because it is fast."
    record = (
        '---\ntype: decision\ntitle: "ADR 0002: Use a cache"\ndescription: "Use a cache."\n---\n\n'
        f"# ADR 0002: Use a cache\n\n## Context\n\nIt was slow.\n\n## Decision\n\n{short}\n\n"
        "## Consequences\n\n- Faster.\n"
    )
    easy = "The cat sat. The dog ran. We like it."
    hard = "Notwithstanding considerable organizational heterogeneity, interdisciplinary collaboration necessitates comprehensive institutionalization."
    ratings = {
        f"rewrite/{n:04d}": (5 if i % 2 else 1) for i, n in enumerate(range(1, 7))
    }
    texts = {key: (easy if value == 5 else hard) for key, value in ratings.items()}
    match_gold = {}
    for field in ("choice", "rejected", "reason"):
        match_gold[f"fix/{a}/0/0/{field}"] = {"value": True, **human}
    gold = {
        "bar": label.BAR,
        "record": {
            a: {"value": True, **human},
            b: {"value": False, **human},
            c: {"value": True, **human},
        },
        "decision": {a: {"value": short, **human}, c: {"value": short, **human}},
        "rating": {key: {"value": value, **human} for key, value in ratings.items()},
        "match": match_gold,
    }
    results.mkdir(parents=True)
    (results / "gold.json").write_text(json.dumps(gold))
    arm = results / "fix"
    arm.mkdir()
    rule = (
        f"## Knowledge rule\n\n{label.BAR if bar_in_rule else 'Record every choice.'}\n"
    )
    (arm / "context.md.txt").write_text(rule)
    entry = {
        "title": "Use a cache",
        "description": "Use a cache.",
        "body": "",
        "file": record,
    }
    rows = [
        {"sha": a, "sample": 0, "revised": [entry], "cost_usd": 0.05},
        {"sha": b, "sample": 0, "revised": [entry], "cost_usd": 0.05},
        {"sha": c, "sample": 0, "revised": [], "cost_usd": 0.05},
    ]
    (arm / "records.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    judged = {
        "choice": True,
        "rejected": agree,
        "reason": agree,
        "readability": 4,
        "cost_usd": 0.02,
    }
    matches = [
        {"key": f"{a}/0/0", **judged},
        {"key": f"{b}/0/0", **judged, "choice": None},
    ]
    (arm / "matches.jsonl").write_text("".join(json.dumps(m) + "\n" for m in matches))
    calibration = [
        {
            "key": key,
            "text": texts[key],
            "readability": (value if agree else 6 - value),
            "cost_usd": 0.01,
        }
        for key, value in ratings.items()
    ]
    (results / "calibration.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in calibration)
    )


def _run_score(results: Path) -> subprocess.CompletedProcess[str]:
    """Run score.py on ``results``."""
    return subprocess.run(
        [sys.executable, str(SCRIPTS / "score.py"), "--results", str(results)],
        capture_output=True,
        text=True,
        check=True,
    )


SCORE_KEYS = [
    "bar_precision",
    "bar_precision_interval",
    "bar_recall",
    "bar_recall_interval",
    "decision_match_rate",
    "body_words_median",
    "body_over_200",
    "body_over_400",
    "description_words_median",
    "description_over_25",
    "description_over_40",
    "shape_compliance",
    "flesch_median",
    "model_readability_median",
    "records_per_change",
    "cost_usd",
    "judge_agreement",
    "flesch_rho",
    "model_readability_rho",
]


def test_score_prints_and_writes_every_number(tmp_path: Path) -> None:
    """score.py prints each metric and writes the same numbers to scores.json, validated when they clear their bars."""
    results = tmp_path / "results"
    _write_fixture_results(results, agree=True, bar_in_rule=True)

    done = _run_score(results)
    scores = json.loads((results / "fix" / "scores.json").read_text())

    assert set(SCORE_KEYS) <= set(scores)
    assert scores["bar_precision"] == 0.5 and scores["bar_recall"] == 0.5
    assert scores["decision_match_rate"] == 1.0
    assert scores["records_per_change"] == pytest.approx(0.67)
    assert scores["cost_usd"] == pytest.approx(0.19)
    assert scores["shape_compliance"] == 1.0
    assert scores["judge_agreement"] == 1.0 and scores["judge_validated"] is True
    assert scores["flesch_rho"] >= 0.6 and scores["flesch_validated"] is True
    for key in SCORE_KEYS:
        assert key in done.stdout
    assert "unvalidated" not in done.stdout
    assert "warning" not in done.stderr


def test_score_marks_metrics_below_their_bars_unvalidated(tmp_path: Path) -> None:
    """Judge agreement under 85% and a readability rho under 0.6 print as unvalidated."""
    results = tmp_path / "results"
    _write_fixture_results(results, agree=False, bar_in_rule=True)

    done = _run_score(results)
    scores = json.loads((results / "fix" / "scores.json").read_text())

    assert scores["judge_agreement"] < 0.85 and scores["judge_validated"] is False
    assert (
        scores["model_readability_rho"] < 0.6
        and scores["model_readability_validated"] is False
    )
    assert "decision_match_rate" in done.stdout
    lines = {
        line.split(":")[0].strip(): line
        for line in done.stdout.splitlines()
        if ":" in line
    }
    assert "unvalidated" in lines["decision_match_rate"]
    assert "unvalidated" in lines["model_readability_median"]


def test_score_warns_when_the_rule_lacks_the_bar_sentence(tmp_path: Path) -> None:
    """An arm whose frozen rule does not hold the gold's bar sentence gets a warning."""
    results = tmp_path / "results"
    _write_fixture_results(results, agree=True, bar_in_rule=False)

    done = _run_score(results)

    assert (
        "warning" in done.stderr
        and "fix" in done.stderr
        and "bar sentence" in done.stderr
    )


def test_score_judge_agreement_uses_every_arms_match_labels(tmp_path: Path) -> None:
    """The judge is the same for every arm, so (4) labels made on one arm validate it when another arm is scored."""
    results = tmp_path / "results"
    _write_fixture_results(results, agree=True, bar_in_rule=True)
    gold_path = results / "gold.json"
    gold = json.loads(gold_path.read_text())
    gold["match"] = {
        key.replace("fix/", "base/", 1): value for key, value in gold["match"].items()
    }
    gold_path.write_text(json.dumps(gold))
    (results / "base").mkdir()
    shutil.copy(results / "fix" / "matches.jsonl", results / "base" / "matches.jsonl")

    _run_score(results)
    scores = json.loads((results / "fix" / "scores.json").read_text())

    assert scores["judge_answers"] == 3
    assert scores["judge_agreement"] == 1.0 and scores["judge_validated"] is True


@pytest.mark.parametrize(
    ("successes", "total", "low", "high"),
    [(0, 10, 0.0, 0.28), (5, 10, 0.24, 0.76), (10, 10, 0.72, 1.0)],
)
def test_score_wilson_interval(
    successes: int, total: int, low: float, high: float
) -> None:
    """The 95% Wilson interval matches its textbook values."""
    score = _script("score")
    assert score.wilson(successes, total) == pytest.approx((low, high), abs=0.01)


def test_score_spearman_handles_ties() -> None:
    """Spearman's rho ranks ties by their average rank."""
    score = _script("score")
    assert score.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert score.spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)
    assert score.spearman([1, 1, 2, 2], [1, 1, 2, 2]) == pytest.approx(1.0)


# --- The README's label and draft counts -------------------------------------


def test_label_stats_counts_drafts_items_and_label_conflicts() -> None:
    """label_stats() counts drafts by source, (4) items with and without gold, and labels against the bar."""
    stats = _script("label_stats")
    sha = [f"{i:040d}" for i in range(1, 7)]
    sample = [
        {"sha": sha[0], "category": "decision"},
        {"sha": sha[1], "category": "decision"},
        {"sha": sha[2], "category": "feature"},
        {"sha": sha[3], "category": "feature"},
        {"sha": sha[4], "category": "false_alarm"},
        {"sha": sha[5], "category": "false_alarm"},
    ]
    yes, no = {"value": True}, {"value": False}
    gold = {
        "record": {
            sha[0]: no,
            sha[1]: yes,
            sha[2]: yes,
            sha[3]: no,
            sha[4]: yes,
            sha[5]: yes,
        },
        "decision": {
            sha[1]: {"value": "We chose A."},
            sha[2]: {"value": "We chose B."},
        },
    }
    drafts = {
        "drafts": {
            sha[0]: {"source": "rewrite"},
            sha[1]: {"source": "adr"},
            sha[2]: {"source": "judge"},
        }
    }
    claims = {
        sha[4]: {"note": "A new verb is a feature, not a choice."},
        sha[5]: {"note": "A process detail."},
    }
    items = [{"sha": sha[0]}, {"sha": sha[1]}, {"sha": sha[2]}]

    counted = stats.label_stats(
        sample, gold, drafts, claims, items, pairs={"one subject": (1, 2)}
    )

    assert (
        counted["drafts_rewrite"] == 1
        and counted["drafts_adr"] == 1
        and counted["drafts_judge"] == 1
    )
    assert counted["match_items"] == 3
    assert (
        counted["match_items_with_gold"] == 2
        and counted["match_items_without_gold"] == 1
    )
    assert counted["match_answers_without_gold"] == 3
    assert counted["feature_changes_yes"] == "3"
    assert counted["against_product_clause"] == 2
    assert counted["against_product_clause_changes"] == "3 and 5"
    assert counted["disagreeing_pairs"] == 1
    assert counted["changes_in_disagreeing_pairs"] == 2
    assert counted["changes_in_disagreeing_pairs_list"] == "1 and 2"


def test_readme_holds_what_label_stats_prints() -> None:
    """Every value label_stats.py prints over the committed results stands in the README."""
    done = subprocess.run(
        [sys.executable, str(SCRIPTS / "label_stats.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    readme = " ".join((PROTOTYPE / "README.md").read_text().split())
    values = [
        line.split(": ", 1)[1] for line in done.stdout.splitlines() if ": " in line
    ]
    assert values
    missing = [
        v
        for v in values
        if not re.search(rf"(?<![\d.]){re.escape(v)}(?![\d]|\.\d)", readme)
    ]
    assert missing == [], f"label_stats.py printed {missing}, which the README lacks"


def test_recall_split_reproduces_the_covered_and_product_feature_recall() -> None:
    """recall_split.py prints each arm's bar recall on the 9 covered and the 6 product-feature "yes" changes."""
    done = subprocess.run(
        [sys.executable, str(SCRIPTS / "recall_split.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    lines = {
        line.split(":", 1)[0]: line for line in done.stdout.splitlines() if ":" in line
    }
    assert (
        lines["gold yes changes"] == "gold yes changes: 9 covered, 6 product features"
    )
    assert (
        lines["baseline"]
        == "baseline: covered 25/27 = 0.93, product features 18/18 = 1.0"
    )
    assert (
        lines["after"] == "after: covered 14/27 = 0.52, product features 10/18 = 0.56"
    )


# --- O5: the README ---------------------------------------------------------


def _numbers(value: object) -> Iterator[float]:
    """Every number in a JSON value, booleans left out."""
    if isinstance(value, bool):
        return
    if isinstance(value, int | float):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _numbers(item)
    elif isinstance(value, list):
        for item in value:
            yield from _numbers(item)


def _arm_section(readme: str, arm: str) -> str:
    """The README's "### <Arm> arm" section, up to the next heading of its level or above, or ''."""
    found = re.search(
        rf"^### {re.escape(arm.capitalize())} arm\n(.*?)(?=^#{{1,3}} |\Z)",
        readme,
        re.MULTILINE | re.DOTALL,
    )
    return found.group(1) if found else ""


def _missing_numbers(scores: object, section: str) -> list[float]:
    """The numbers in ``scores`` that ``section`` does not hold as a whole number token.

    A number must stand on its own: 4 is not found inside 41, 0.4 or 1.4,
    so small values cannot pass by matching part of a bigger one.
    """
    return [
        number
        for number in _numbers(scores)
        if not re.search(rf"(?<![\d.]){re.escape(str(number))}(?![\d]|\.\d)", section)
    ]


def test_readme_reports_every_number_of_each_arm() -> None:
    """Each number in every results/ARM/scores.json that exists is in that arm's README section."""
    readme = (PROTOTYPE / "README.md").read_text()
    for scores in sorted(RESULTS.glob("*/scores.json")):
        arm = scores.parent.name
        section = _arm_section(readme, arm)
        assert section, f"the README has no '### {arm.capitalize()} arm' section"
        missing = _missing_numbers(json.loads(scores.read_text()), section)
        assert missing == [], f"{arm}: {missing} not in its README section"


def test_readme_check_finds_a_missing_number() -> None:
    """The README check names a number scores.json holds and the README lacks, and ignores booleans."""
    scores = {"a": 0.83, "b": [0.7, 0.91], "validated": True}
    assert _missing_numbers(scores, "precision 0.83 [0.7, 0.91]") == []
    assert _missing_numbers(scores, "precision 0.83 [0.7, 0.9]") == [0.91]


@pytest.mark.parametrize(
    "text", ["41 records", "0.4 share", "1.4 words", "$14", "none"]
)
def test_readme_check_finds_a_missing_small_number(text: str) -> None:
    """A small number is missing when it only appears inside a bigger one."""
    assert _missing_numbers({"records": 4}, text) == [4]
    assert _missing_numbers({"share": 0.0}, "over 40: 0.05") == [0.0]
    assert _missing_numbers({"records": 4, "share": 0.0}, "| 4 | 0.0 |") == []


def test_readme_check_reads_only_the_arms_section() -> None:
    """A number the README shows only under another arm counts as missing."""
    readme = "### Baseline arm\n\nrecords 109\n\n### After arm\n\nrecords 20\n\n## Conclusion\n\n7\n"
    assert _arm_section(readme, "baseline").strip() == "records 109"
    assert _missing_numbers({"records": 20}, _arm_section(readme, "baseline")) == [20]
    assert _missing_numbers({"records": 7}, _arm_section(readme, "after")) == [7]


def test_readme_gives_the_after_arm_command() -> None:
    """The README holds the command that re-runs the after arm."""
    assert AFTER_ARM in " ".join((PROTOTYPE / "README.md").read_text().split())


def test_readme_reports_the_picked_units_and_their_cost() -> None:
    """The README's sample counts and drafts cost are the committed results'."""
    readme = " ".join((PROTOTYPE / "README.md").read_text().split())
    drafts = json.loads((RESULTS / "drafts.json").read_text())
    assert f"${drafts['cost_usd']:.2f}" in readme
    assert "10 hidden positives" in readme and "8 hidden positives" in readme
