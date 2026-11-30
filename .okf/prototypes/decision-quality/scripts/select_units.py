"""Pick the 30 changes the decision-quality gold set labels, from decision-gaps' merge units.

Five fixed categories, as the plan sets them. The category only helps pick a
balanced set; the gold labels come from the operator.

- ``decision``: 10 hidden positives whose record stays a decision under the
  new bar (process, architecture, toolchain);
- ``feature``: 8 hidden positives that are kmctl product behaviour, the
  bar's "not a decision by itself" case;
- ``gap``: 4 units decision-gaps' judge flagged and labels.json calls a gap;
- ``false_alarm``: 4 it flagged and labels.json calls a false alarm;
- ``plain``: 4 plain negatives, 2 fixes and 2 docs changes the judge
  answered ``none`` on.

The units of ADRs 0014, 0023, 0042 and 0043 are always in, because
spike:kmctl-short-decisions/1 rewrote those records. Each category's other
slots are spread evenly over its candidates in history order, so a rerun
writes the same file.

Usage::

    python3 scripts/select_units.py [OUT]   # default results/sample.json
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from common import GAPS, RESULTS, read_jsonl, visible_files

#: How each hidden positive's choice reads under the new bar's first clause,
#: from spike:kmctl-decision-bar/1 (``files/bar_labels.py``): ``build`` changes
#: how the team builds, ships or runs the project; ``product`` is what kmctl
#: does for its users. ADR 0033 is left out: its choice is itself a lint, so
#: the bar's second clause drops it. The unit that added ADRs 0036 to 0041
#: mixes both kinds and is left out too, as is ADR 0030's, which changed no code.
BUILD = frozenset(
    "0010 0012 0013 0014 0017 0020 0022 0025 0027 0031 0035 0043 0044 0045".split()
)
PRODUCT = frozenset(
    "0011 0015 0016 0018 0019 0021 0023 0024 0026 0028 0029 0032 0034 0042".split()
)
REQUIRED = frozenset({"0014", "0023", "0042", "0043"})
COUNTS = {"decision": 10, "feature": 8, "gap": 4, "false_alarm": 4, "plain": 4}
PLAIN_KINDS = {"fix": 2, "docs": 2}

FIX = re.compile(r"\bfix(es)?\b", re.I)
DOCS = re.compile(r"^docs:", re.I)


def spread(candidates: list[dict], required: list[dict], n: int) -> list[dict]:
    """``required`` plus ``n - len(required)`` of the other candidates, evenly spaced, in history order."""
    rest = [c for c in candidates if c not in required]
    k = n - len(required)
    if k > len(rest):
        raise SystemExit(f"only {len(rest)} candidates for {k} slots")
    picked = [rest[round(i * (len(rest) - 1) / (k - 1))] for i in range(k)] if k > 1 else rest[:k]
    return [c for c in candidates if c in required or c in picked]


def plain_kind(unit: dict) -> str | None:
    """``docs`` or ``fix`` for a plain negative's subject, or None for neither."""
    if DOCS.match(unit["subject"]):
        return "docs"
    if FIX.search(unit["subject"]):
        return "fix"
    return None


def select(units: list[dict], labels: dict, judge: dict[str, dict]) -> list[dict]:
    """The sample: one entry per unit with its commit, category, ADRs and subject, in category then history order."""
    claims = labels["claims"]
    # labels.json's same_change pair is one change merged twice: keep its first unit.
    twins = [u["sha"] for u in units if u["sha"] in labels["same_change"]][1:]
    units = [u for u in units if u["sha"] not in twins]
    positives = [u for u in units if u["adds_decisions"] and len(u["adds_decisions"]) == 1]
    by_category: dict[str, list[dict]] = {
        "decision": [u for u in positives if u["adds_decisions"][0] in BUILD],
        "feature": [u for u in positives if u["adds_decisions"][0] in PRODUCT],
        "gap": [u for u in units if claims.get(u["sha"], {}).get("label") == "gap"],
        "false_alarm": [u for u in units if claims.get(u["sha"], {}).get("label") == "false_alarm"],
    }
    plain = [
        u
        for u in units
        if not u["adds_decisions"]
        and u["sha"] not in claims
        and judge.get(u["sha"], {}).get("verdict") == "none"
        and visible_files(u["files"])
    ]
    chosen: list[tuple[str, dict]] = []
    for category, n in COUNTS.items():
        if category == "plain":
            for kind, k in PLAIN_KINDS.items():
                chosen += [(category, u) for u in spread([u for u in plain if plain_kind(u) == kind], [], k)]
            continue
        candidates = by_category[category]
        required = [u for u in candidates if REQUIRED & set(u["adds_decisions"])]
        chosen += [(category, u) for u in spread(candidates, required, n)]
    return [
        {"sha": u["sha"], "category": category, "adrs": u["adds_decisions"], "subject": u["subject"]}
        for category, u in chosen
    ]


def main(argv: list[str]) -> int:
    """Write the sample to ``argv[0]`` or results/sample.json."""
    out = Path(argv[0]) if argv else RESULTS / "sample.json"
    units = read_jsonl(GAPS / "results" / "units.jsonl")
    labels = json.loads((GAPS / "results" / "labels.json").read_text())
    judge = {row["sha"]: row for row in read_jsonl(GAPS / "results" / "judge.jsonl")}
    chosen = select(units, labels, judge)
    counts = {category: sum(e["category"] == category for e in chosen) for category in COUNTS}
    payload = {
        "source": ".okf/prototypes/decision-gaps/results",
        "counts": counts,
        "units": chosen,
    }
    out.write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps(counts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
