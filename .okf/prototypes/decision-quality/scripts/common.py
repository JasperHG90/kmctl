"""What the decision-quality scripts share: paths, the pinned bar sentence, the model call and the hidden change text.

The model call is decision-gaps' ``judge.py`` call: ``claude -p`` with Sonnet
from an empty temporary folder, with no tools, no MCP servers and no
settings, so no CLAUDE.md or session hook reaches it. Every script takes it
as an argument (an ``Ask``), so the tests pass a fake instead.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

PROTOTYPE = Path(__file__).resolve().parents[1]
RESULTS = PROTOTYPE / "results"
ROOT = PROTOTYPE.parents[2]
GAPS = ROOT / ".okf" / "prototypes" / "decision-gaps"

sys.path.append(str(GAPS / "scripts"))
from hide import intent, strip, visible_files  # noqa: E402

#: The new decision bar, word for word as kmctl-decision-bar's eval r1 pins
#: it. The gold set is labelled against this text and gold.json stores it.
BAR = (
    "A decision record is written only when a choice changes how the team builds software "
    "(process, architecture, conventions, the toolchain) and no code or lint already enforces it. "
    "A product feature, or a detail of one, is not a decision by itself."
)

MODEL = "sonnet"
MAX_FILES = 60
MAX_PLAN_WORDS = 1200

#: A model call: prompt in, (answer text, cost in dollars or None) out.
Ask = Callable[[str], tuple[str, float | None]]


def claude(prompt: str, model: str = MODEL) -> tuple[str, float | None]:
    """Ask ``model`` through ``claude -p`` with no tools, MCP or settings, from an empty folder.

    Returns the answer text and ``total_cost_usd``. Raises
    ``subprocess.CalledProcessError`` when claude exits non-zero, so a run
    stops instead of saving an empty answer.
    """
    with tempfile.TemporaryDirectory(prefix="decision-quality-") as empty:
        done = subprocess.run(
            [
                "claude", "-p", "--model", model, "--output-format", "json",
                "--tools", "", "--strict-mcp-config", "--setting-sources", "",
                "--no-session-persistence",
            ],
            input=prompt, capture_output=True, text=True, timeout=600, cwd=empty, check=True,
        )  # fmt: skip
    envelope = json.loads(done.stdout)
    return envelope.get("result", ""), envelope.get("total_cost_usd")


def parse_json(raw: str, opener: str) -> Any | None:
    """The first JSON value in ``raw`` that starts with ``opener`` (``[`` or ``{``), or None when there is none."""
    closer = {"[": "]", "{": "}"}[opener]
    start, end = raw.find(opener), raw.rfind(closer)
    if start == -1 or end < start:
        return None
    try:
        return json.loads(raw[start : end + 1])
    except json.JSONDecodeError:
        return None


def git(repo: Path, *args: str) -> str:
    """Run git in ``repo`` and return its stdout, or '' when the command fails."""
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    return done.stdout if done.returncode == 0 else ""


def read_jsonl(path: Path) -> list[dict]:
    """The objects of a JSON Lines file, or [] when it does not exist."""
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line]


def units_by_sha() -> dict[str, dict]:
    """decision-gaps' merge units, by commit."""
    return {u["sha"]: u for u in read_jsonl(GAPS / "results" / "units.jsonl")}


def sample_units() -> list[dict]:
    """The sampled units, each decision-gaps' unit with the sample's category added, in sample order."""
    units = units_by_sha()
    sample = json.loads((RESULTS / "sample.json").read_text())["units"]
    return [{**units[entry["sha"]], "category": entry["category"]} for entry in sample]


def shown_change(history: Path, unit: dict) -> dict[str, Any]:
    """What a reader of the change sees, hidden as decision-gaps' ``hide.py`` hides it.

    Returns the stripped subject and message, the plan's stripped intent
    (cut at ``MAX_PLAN_WORDS``), the files changed outside .okf/ and .loop/,
    and the decision index as it stood in the unit's first parent, read
    from ``history``.
    """
    plan = " ".join(strip(intent(history, unit["slug"])).split()[:MAX_PLAN_WORDS])
    index = git(history, "show", f"{unit['parent']}:.okf/decisions/index.md") if unit["parent"] else ""
    return {
        "subject": strip(unit["subject"]),
        "message": strip(unit["body"]),
        "intent": plan,
        "files": visible_files(unit["files"]),
        "index": index,
    }


def change_text(history: Path, unit: dict) -> str:
    """The change as the writer sees it: the same hidden input decision-gaps' judge saw."""
    shown = shown_change(history, unit)
    files = shown["files"]
    listed = "\n".join(f"{s} {p}" for s, p in files[:MAX_FILES])
    if len(files) > MAX_FILES:
        listed += f"\n... and {len(files) - MAX_FILES} more"
    return (
        f"## The change\n\nSubject: {shown['subject']}\n\n"
        f"Message: {shown['message'] or '(none)'}\n\n"
        f"Plan intent: {shown['intent'] or '(no plan)'}\n\nFiles changed:\n{listed or '(none)'}\n\n"
        f"## Existing decision records\n\n{shown['index'] or '(none)'}\n"
    )


def section(markdown: str, name: str) -> str:
    """The text of ``markdown``'s ``## name`` section, or '' when it has none."""
    found = re.search(rf"^## {name}\s*$(.*?)(?=^## |\Z)", markdown, re.MULTILINE | re.DOTALL)
    return found.group(1).strip() if found else ""
