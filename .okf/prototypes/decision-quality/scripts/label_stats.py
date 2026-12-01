"""Print the counts the README gives about the drafts, the (4) match items and the labels that go against the bar.

- drafts by source, from results/drafts.json;
- the (4) match items, split by whether the change has a gold Decision
  sentence; match.py asks the judge no field questions on the others, so
  their 3 answers each are never compared with the judge;
- the changes labelled "needs a record" that the bar's product-feature
  clause says are not decisions: every ``feature`` change, plus each
  ``false_alarm`` whose decision-gaps label calls it a feature;
- the pairs of changes on one subject whose labels differ, from ``PAIRS``,
  the pairs a reviewer read as the same kind of choice.

Changes are numbered 1 to 30 in sample order, as the labelling page shows
them. Each line is ``name: value``; the README test checks that every value
stands in the README.

Usage::

    python3 scripts/label_stats.py
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from typing import Any

from common import GAPS, RESULTS
from label import match_items

#: Changes on one subject, by sample number, that a reader would expect to be
#: labelled alike.
PAIRS: dict[str, tuple[int, ...]] = {
    "the CI audit's runtime": (1, 4),
    "APM packaging": (2, 3, 10),
    "repository layout": (6, 10),
    "CI toolchain": (21, 22),
}
FEATURE_NOTE = re.compile(r"\bis a feature\b", re.I)


def is_product_feature(unit: Mapping[str, Any], claims: Mapping[str, dict]) -> bool:
    """Whether the bar's product-feature clause says this change is not a decision.

    Every ``feature`` change is, and so is each ``false_alarm`` whose
    decision-gaps label calls it a feature.
    """
    note = claims.get(unit["sha"], {}).get("note", "")
    return unit["category"] == "feature" or (unit["category"] == "false_alarm" and bool(FEATURE_NOTE.search(note)))


def listed(numbers: Sequence[int]) -> str:
    """Numbers as the README writes them: "1", "1 and 2", "1, 2 and 3"."""
    words = [str(n) for n in numbers]
    return words[0] if len(words) == 1 else f"{', '.join(words[:-1])} and {words[-1]}"


def label_stats(
    sample: Sequence[dict],
    gold: Mapping[str, Any],
    drafts: Mapping[str, Any],
    claims: Mapping[str, dict],
    items: Sequence[dict],
    pairs: Mapping[str, tuple[int, ...]] = PAIRS,
) -> dict[str, Any]:
    """The counts, by name."""
    sources = [d["source"] for d in drafts["drafts"].values()]
    decisions = gold.get("decision", {})
    with_gold = sum(1 for item in items if decisions.get(item["sha"], {}).get("value"))
    yes = {n for n, unit in enumerate(sample, 1) if gold["record"].get(unit["sha"], {}).get("value") is True}
    features = [n for n, unit in enumerate(sample, 1) if unit["category"] == "feature" and n in yes]
    product = sorted(n for n, unit in enumerate(sample, 1) if n in yes and is_product_feature(unit, claims))
    split = [p for p in pairs.values() if len({n in yes for n in p}) > 1]
    in_pairs = sorted({n for p in split for n in p})
    return {
        "drafts": len(sources),
        "drafts_rewrite": sources.count("rewrite"),
        "drafts_adr": sources.count("adr"),
        "drafts_judge": sources.count("judge"),
        "match_items": len(items),
        "match_items_with_gold": with_gold,
        "match_items_without_gold": len(items) - with_gold,
        "match_answers_without_gold": 3 * (len(items) - with_gold),
        "feature_changes_yes": listed(features) if features else "none",
        "against_product_clause": len(product),
        "against_product_clause_changes": listed(product) if product else "none",
        "disagreeing_pairs": len(split),
        "changes_in_disagreeing_pairs": len(in_pairs),
        "changes_in_disagreeing_pairs_list": listed(in_pairs) if in_pairs else "none",
    }


def main() -> int:
    """Print the counts over the committed results."""
    sample = json.loads((RESULTS / "sample.json").read_text())["units"]
    gold = json.loads((RESULTS / "gold.json").read_text())
    drafts = json.loads((RESULTS / "drafts.json").read_text())
    claims = json.loads((GAPS / "results" / "labels.json").read_text())["claims"]
    for name, value in label_stats(sample, gold, drafts, claims, match_items()).items():
        print(f"{name}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
