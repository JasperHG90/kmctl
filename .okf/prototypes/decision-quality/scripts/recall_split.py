"""Print each arm's bar recall on the gold "yes" changes the bar plainly covers and on the product-feature ones.

The operator labelled 15 changes "needs a record". The bar's product-feature
clause says 6 of them are not decisions (``label_stats.is_product_feature``);
the other 9 the bar plainly covers. Recall is counted as ``score.py`` counts
it: a parsed sample of a "yes" change is a hit when its scored answer has at
least one record. Precision is left out, since on a set of "yes" changes
alone it is always 1.0.

Each line is ``ARM: covered HITS/TOTAL = RECALL, product features HITS/TOTAL
= RECALL``, for every folder under results/ with a records.jsonl.

Usage::

    python3 scripts/recall_split.py
"""

from __future__ import annotations

import json
from collections.abc import Collection

from common import GAPS, RESULTS, read_jsonl
from label_stats import is_product_feature


def recall(rows: list[dict], shas: Collection[str]) -> str:
    """``HITS/TOTAL = RECALL`` over the parsed samples of the changes in ``shas``."""
    samples = [r for r in rows if r.get("revised") is not None and r["sha"] in shas]
    hits = sum(1 for r in samples if r["revised"])
    return f"{hits}/{len(samples)} = {round(hits / len(samples), 2) if samples else 'none'}"


def main() -> int:
    """Print the split over the committed results."""
    sample = json.loads((RESULTS / "sample.json").read_text())["units"]
    gold = json.loads((RESULTS / "gold.json").read_text())
    claims = json.loads((GAPS / "results" / "labels.json").read_text())["claims"]
    yes = [u for u in sample if gold["record"].get(u["sha"], {}).get("value") is True]
    product = {u["sha"] for u in yes if is_product_feature(u, claims)}
    covered = {u["sha"] for u in yes} - product
    print(f"gold yes changes: {len(covered)} covered, {len(product)} product features")
    for arm in sorted(p.parent.name for p in RESULTS.glob("*/records.jsonl")):
        rows = read_jsonl(RESULTS / arm / "records.jsonl")
        print(f"{arm}: covered {recall(rows, covered)}, product features {recall(rows, product)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
