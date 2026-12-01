"""Run one arm: have a model write the decision records each sampled change needs, under kmctl's rules at one git ref.

The writer's context is built from kmctl at REF, checked out in a temporary
git worktree, through what every ref keeps, so later CLI changes cannot break
it:

- the Claude copy of the okf-bundle rule, read from the tree;
- the CLAUDE.md block and the briefing, from that ref's ``kmctl init`` and
  ``kmctl briefing`` in a scratch repository;
- a decision written by that ref's template, through the library function
  ``kmctl.concepts.new_concept`` with a fixed ``now`` (never ``kmctl new``).

Timestamps and kmctl's version are then replaced with fixed values, so two
builds from one ref give the same bytes. The context goes to
results/ARM/context.md.txt.

For each change and each of three samples the writer (decision-gaps' judge
call: Sonnet, no tools, an empty folder) sees the context and the hidden
change, and answers with a JSON list of records. The runner adds each record
to a scratch repository set up by the ref's ``kmctl init`` the way a session
does: ``new_concept`` writes the file and its index entry, then the record's
body replaces the skeleton. It runs the ref's ``kmctl check --json`` and
keeps the findings on the records' own files, except broken links: the
scratch repository holds none of the files a link reaches. When there are any, the
writer gets one more call with them and the records they name; the revised
answer is the one scored, and the first is kept beside it. A sample with no
findings gets no second call. Each sample is one line of
results/ARM/records.jsonl, written at once, so a stopped run resumes.

Usage::

    python3 scripts/run_arm.py ARM REF
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from common import RESULTS, ROOT, Ask, change_text, claude, git, parse_json, read_jsonl, sample_units

RULE = Path("packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md")
SRC = Path("packages/kmctl/src")
SAMPLES = 3
FIXED_NOW = datetime(2000, 1, 1, tzinfo=UTC)
FIXED_AT = "2000-01-01T00:00:00Z"
CONTEXT_HEAD = "# The kmctl rules an agent sees in this arm\n"
TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:?\d{2})?")
VERSION = re.compile(r"\bkmctl([/ ])\d+\.\d+\.\d+[\w.+-]*")
#: Checks whose findings the writer cannot act on here: the scratch repository
#: holds none of the files a record's links reach in the real repository
#: (earlier records, code, docs), so a link check would flag good links.
IGNORED_CHECKS = frozenset({"link"})

INSTRUCTIONS = """You are a coding agent working in a software repository. You have just made the change described below. The repository's knowledge rule, its CLAUDE.md, the session briefing and the decision template kmctl writes follow. Do what an agent following them would do about decision records for this change.

Answer with one JSON list and nothing else. Write [] when the change needs no new decision record. Otherwise write one object per record:
{"title": "<title>", "description": "<one sentence>", "body": "<the record's markdown body: the sections of the template, filled in>"}"""

REVISE = """## kmctl check findings

You added the records above and ran `kmctl check`, which reported these findings on them:

{findings}

Fix the records the findings name. Answer with one JSON list and nothing else: one object per record listed below, in the same order, each with "title", "description" and "body" as before.

{names}"""

NEW_CONCEPT = """
import json, sys
from datetime import datetime
from pathlib import Path
from kmctl.concepts import new_concept
args = json.loads(sys.argv[1])
made = new_concept(Path(args["root"]), "decision", args["title"], args["description"], now=datetime.fromisoformat(args["now"]))
print(made.path)
"""


def kmctl(tree: Path, cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run the kmctl CLI of the checked-out ``tree`` in ``cwd``."""
    return subprocess.run(
        [sys.executable, "-c", "import sys, kmctl; sys.argv[0] = 'kmctl'; sys.exit(kmctl.main())", *args],
        cwd=cwd,
        env={**os.environ, "PYTHONPATH": str(tree / SRC)},
        capture_output=True,
        text=True,
    )


def new_concept(tree: Path, root: Path, title: str, description: str) -> subprocess.CompletedProcess[str]:
    """Call the ``tree``'s library ``new_concept`` for a decision in ``root``, with the fixed time."""
    args = {"root": str(root), "title": title, "description": description, "now": FIXED_NOW.isoformat()}
    return subprocess.run(
        [sys.executable, "-c", NEW_CONCEPT, json.dumps(args)],
        env={**os.environ, "PYTHONPATH": str(tree / SRC)},
        capture_output=True,
        text=True,
    )


@contextmanager
def checkout(repo: Path, ref: str) -> Iterator[Path]:
    """Check ``ref`` of ``repo`` out in a temporary worktree, and remove it afterwards."""
    with tempfile.TemporaryDirectory(prefix="decision-quality-ref-") as tmp:
        tree = Path(tmp) / "tree"
        done = subprocess.run(
            ["git", "-C", str(repo), "worktree", "add", "--detach", str(tree), ref], capture_output=True, text=True
        )
        if done.returncode:
            raise SystemExit(f"cannot check out {ref}: {done.stderr.strip()}")
        try:
            yield tree
        finally:
            subprocess.run(["git", "-C", str(repo), "worktree", "remove", "--force", str(tree)], capture_output=True)


def scratch_repo(tree: Path, where: Path) -> Path:
    """A git repository at ``where`` set up by the ``tree``'s ``kmctl init``."""
    where.mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=where, check=True)
    done = kmctl(tree, where, "init")
    if done.returncode:
        raise SystemExit(f"kmctl init failed at this ref: {done.stderr.strip()}")
    return where


def normalise(text: str) -> str:
    """``text`` with every timestamp and kmctl version replaced by a fixed value."""
    return VERSION.sub(r"kmctl\1VERSION", TIMESTAMP.sub(FIXED_AT, text))


def build_context(tree: Path) -> str:
    """The writer's context at the checked-out ``tree``: rule, CLAUDE.md block, briefing and decision template."""
    if not (tree / RULE).is_file():
        raise SystemExit(f"{RULE} is missing at this ref")
    with tempfile.TemporaryDirectory(prefix="decision-quality-context-") as tmp:
        scratch = scratch_repo(tree, Path(tmp) / "repo")
        briefing = kmctl(tree, scratch, "briefing")
        if briefing.returncode:
            raise SystemExit(f"kmctl briefing failed at this ref: {briefing.stderr.strip()}")
        made = new_concept(tree, scratch, "Title of the choice", "One sentence.")
        if made.returncode:
            raise SystemExit(f"new_concept failed at this ref: {made.stderr.strip()}")
        template = (scratch / made.stdout.strip()).read_text()
        claude_md = (scratch / "CLAUDE.md").read_text()
    return normalise(
        f"{CONTEXT_HEAD}\n## Knowledge rule\n\n{(tree / RULE).read_text()}\n\n## CLAUDE.md\n\n{claude_md}\n\n"
        f"## Session briefing\n\n{briefing.stdout}\n\n## Decision template (kmctl new decision)\n\n{template}"
    )


def is_records(value: Any) -> bool:
    """Whether a parsed answer is a list of records with a title, a description and a body."""
    return isinstance(value, list) and all(
        isinstance(r, dict) and all(isinstance(r.get(k), str) for k in ("title", "description", "body")) for r in value
    )


def clean_body(body: str) -> str:
    """A record body without any front matter or ``#`` title the writer put in it."""
    text = body.strip()
    if text.startswith("---") and "\n---" in text[3:]:
        text = text[3:].split("\n---", 1)[1].strip()
    lines = text.splitlines()
    if lines and lines[0].startswith("# "):
        text = "\n".join(lines[1:]).strip()
    return text


def add_records(tree: Path, scratch: Path, records: Sequence[dict]) -> tuple[list[dict], list[dict]]:
    """Add ``records`` to ``scratch`` as a session does and run the ref's check.

    Returns the records, each with the ``file`` text it was written as, and
    the check's findings on those files, each naming its record's index.
    """
    written, findings, paths = [], [], {}
    for i, record in enumerate(records):
        made = new_concept(tree, scratch, record["title"], record["description"])
        if made.returncode:
            error = (made.stderr.strip().splitlines() or ["failed"])[-1]
            findings.append({"record": i, "check": "new_concept", "line": None, "message": error, "level": "error"})
            written.append({**record, "file": None})
            continue
        rel = made.stdout.strip()
        path = scratch / rel
        text = path.read_text()
        title_line = next(line for line in text.splitlines() if line.startswith("# "))
        head = text[: text.index(title_line)]
        path.write_text(f"{head}{title_line}\n\n{clean_body(record['body'])}\n")
        paths[rel] = i
        written.append({**record, "file": path.read_text()})
    done = kmctl(tree, scratch, "check", "--json")
    reported = parse_json(done.stdout, "[")
    if not isinstance(reported, list):
        raise SystemExit(f"kmctl check --json gave no list: {done.stdout[:300]} {done.stderr[:300]}")
    for finding in reported:
        if finding.get("file") in paths and finding.get("level") != "skipped" and finding.get("check") not in IGNORED_CHECKS:
            findings.append(
                {
                    "record": paths[finding["file"]],
                    "check": finding.get("check"),
                    "line": finding.get("line"),
                    "message": finding.get("message"),
                    "level": finding.get("level"),
                }
            )
    return written, sorted(findings, key=lambda f: f["record"])


def plain(records: Sequence[dict]) -> list[dict]:
    """``records`` as the writer gave them, without the ``file`` the runner added."""
    return [{k: r[k] for k in ("title", "description", "body")} for r in records]


def write_sample(tree: Path, template: Path, prompt: str, ask: Ask, work: Path) -> dict[str, Any]:
    """Ask for one sample's records, check them, and revise once when the check reports findings on them."""
    answer, cost = ask(prompt)
    costs = [cost]
    first = parse_json(answer, "[")
    row: dict[str, Any] = {"first": None, "findings": [], "revised": None, "raw": None}
    if not is_records(first):
        row["raw"] = answer[:2000]
    elif not first:
        row["first"] = row["revised"] = []
    else:
        shutil.copytree(template, work / "first")
        written, findings = add_records(tree, work / "first", first)
        row.update(first=written, findings=findings, revised=written)
        if findings:
            flagged = sorted({f["record"] for f in findings})
            listed = "\n".join(f"- record {f['record'] + 1} ({first[f['record']]['title']}): {f['check']}: {f['message']}" for f in findings)
            names = "\n".join(f"- record {i + 1}: {first[i]['title']}" for i in flagged)
            revise = (
                f"{prompt}\n\n## Your answer\n\n{json.dumps(plain(first), indent=1)}\n\n"
                + REVISE.format(findings=listed, names=names)
            )
            answer, cost = ask(revise)
            costs.append(cost)
            fixes = parse_json(answer, "[")
            if is_records(fixes) and len(fixes) == len(flagged):
                revised = plain(first)
                for i, fix in zip(flagged, fixes, strict=True):
                    revised[i] = {k: fix[k] for k in ("title", "description", "body")}
                shutil.copytree(template, work / "revised")
                row["revised"], row["findings_after"] = add_records(tree, work / "revised", revised)
            else:
                row["revise_raw"] = answer[:2000]
    row["costs"] = costs
    row["cost_usd"] = round(sum(c or 0 for c in costs), 6)
    return row


def run(
    repo: Path, ref: str, arm_dir: Path, units: Sequence[dict], ask: Ask, *, history: Path, samples: int = SAMPLES
) -> None:
    """Write ``arm_dir``/context.md.txt and a records.jsonl line for each unit and sample not yet in it.

    ``repo`` holds the ref; ``history`` is the repository whose plans and
    decision indexes the hidden change text reads.
    """
    arm_dir.mkdir(parents=True, exist_ok=True)
    out = arm_dir / "records.jsonl"
    done = {(r["sha"], r["sample"]) for r in read_jsonl(out)}
    with checkout(repo, ref) as tree, tempfile.TemporaryDirectory(prefix="decision-quality-run-") as tmp:
        context = build_context(tree)
        (arm_dir / "context.md.txt").write_text(context)
        commit = git(repo, "rev-parse", ref).strip()
        (arm_dir / "arm.json").write_text(json.dumps({"ref": ref, "commit": commit, "samples": samples}, indent=2) + "\n")
        template = scratch_repo(tree, Path(tmp) / "template")
        for unit in units:
            prompt = f"{INSTRUCTIONS}\n\n{context}\n\n{change_text(history, unit)}"
            for sample in range(samples):
                if (unit["sha"], sample) in done:
                    continue
                work = Path(tmp) / f"{unit['sha']}-{sample}"
                row = write_sample(tree, template, prompt, ask, work)
                with out.open("a") as lines:
                    lines.write(json.dumps({"sha": unit["sha"], "sample": sample, **row}) + "\n")


def main(argv: list[str]) -> int:
    """Run arm ``argv[0]`` at ref ``argv[1]`` over the sample."""
    if len(argv) != 2:
        print("usage: run_arm.py ARM REF", file=sys.stderr)
        return 2
    arm, ref = argv
    run(ROOT, ref, RESULTS / arm, sample_units(), claude, history=ROOT)
    rows = read_jsonl(RESULTS / arm / "records.jsonl")
    print(
        json.dumps(
            {
                "samples": len(rows),
                "revise_calls": sum(len(r["costs"]) - 1 for r in rows),
                "unparsed": sum(r["revised"] is None for r in rows),
                "cost_usd": round(sum(r["cost_usd"] for r in rows), 4),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
