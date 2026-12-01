"""Write a draft Decision sentence for each sampled change, for the operator to accept or correct.

The draft comes from the first source that covers the unit:

1. ``rewrite``: the Decision sentence of spike:kmctl-short-decisions/1's
   rewrite of the unit's ADR (``results/rewrites/``), taken as it is;
2. ``adr``: the hidden ADR's Decision section, as the unit added it,
   compressed to one sentence by one model call;
3. ``judge``: the choice and rejected option decision-gaps' judge wrote for
   the unit, compressed the same way.

Plain negatives get no draft. Each draft is saved as soon as it is written,
so a stopped run resumes; the file also holds the total model cost.

Usage::

    python3 scripts/drafts.py [OUT]   # default results/drafts.json
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path

from common import GAPS, MODEL, RESULTS, ROOT, Ask, claude, git, read_jsonl, section

PROMPT = """Rewrite the decision below as exactly one sentence of the form "We chose X over Y because Z." X is the option the project took, Y the option it turned down, Z the reason. Use only what the text says; when it names no rejected option or no reason, name the most direct one it implies. Keep it under 45 words. Answer with the sentence only.

{text}"""


def rewrites() -> dict[str, str]:
    """The spike's short-shape rewrites, by ADR number."""
    return {p.name[:4]: p.read_text() for p in sorted((RESULTS / "rewrites").glob("*.md.txt"))}


def adr_decision(unit: dict) -> str:
    """The title, description and Decision section of the ADR ``unit`` added, read from git at the unit's commit."""
    names = git(ROOT, "ls-tree", "--name-only", unit["sha"], ".okf/decisions/").split()
    number = unit["adrs"][0]
    path = next(n for n in names if Path(n).name.startswith(f"{number}-"))
    text = git(ROOT, "show", f"{unit['sha']}:{path}")
    field = {k: text.split(f"\n{k}:", 1)[1].splitlines()[0].strip().strip('"') for k in ("title", "description")}
    return f"Title: {field['title']}\nDescription: {field['description']}\n\n{section(text, 'Decision')}"


def source(unit: dict, judge: dict[str, dict], rewritten: dict[str, str], adr: Callable[[dict], str]) -> tuple[str, str] | None:
    """The draft's source kind and its text for ``unit``, or None for a plain negative."""
    if unit["category"] == "plain":
        return None
    covered = [a for a in unit["adrs"] if a in rewritten]
    if covered:
        return "rewrite", section(rewritten[covered[0]], "Decision")
    if unit["adrs"]:
        return "adr", adr(unit)
    claim = judge[unit["sha"]]
    return "judge", f"Choice: {claim['choice']}\nRejected: {claim['rejected'] or '(none named)'}"


def build(
    sample: list[dict],
    judge: dict[str, dict],
    rewritten: dict[str, str],
    adr: Callable[[dict], str],
    ask: Ask,
    out: Path,
) -> dict:
    """Draft each sampled unit not yet in ``out``, saving after each; return what ``out`` holds."""
    saved = json.loads(out.read_text()) if out.exists() else {"model": MODEL, "cost_usd": 0, "drafts": {}}
    drafts: dict[str, dict] = saved["drafts"]
    for unit in sample:
        if unit["sha"] in drafts:
            continue
        found = source(unit, judge, rewritten, adr)
        if found is None:
            continue
        kind, text = found
        if kind == "rewrite":
            drafts[unit["sha"]] = {"source": kind, "text": text, "cost_usd": 0}
        else:
            answer, cost = ask(PROMPT.format(text=text))
            drafts[unit["sha"]] = {"source": kind, "text": " ".join(answer.split()), "from": text, "cost_usd": cost}
        order = [u["sha"] for u in sample]
        saved["drafts"] = dict(sorted(drafts.items(), key=lambda item: order.index(item[0])))
        saved["cost_usd"] = round(sum(d["cost_usd"] or 0 for d in saved["drafts"].values()), 4)
        out.write_text(json.dumps(saved, indent=2) + "\n")
        drafts = saved["drafts"]
    return saved


def main(argv: list[str]) -> int:
    """Draft every sampled unit into ``argv[0]`` or results/drafts.json, and print the total cost."""
    out = Path(argv[0]) if argv else RESULTS / "drafts.json"
    sample = json.loads((RESULTS / "sample.json").read_text())["units"]
    judge = {row["sha"]: row for row in read_jsonl(GAPS / "results" / "judge.jsonl")}
    saved = build(sample, judge, rewrites(), adr_decision, claude, out)
    kinds = [d["source"] for d in saved["drafts"].values()]
    print(json.dumps({"drafts": len(kinds), **{k: kinds.count(k) for k in ("rewrite", "adr", "judge")}, "cost_usd": saved["cost_usd"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
