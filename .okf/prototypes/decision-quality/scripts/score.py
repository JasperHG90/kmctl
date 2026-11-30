"""Score each arm's records against the operator's gold labels, print the numbers and write them to results/ARM/scores.json.

Per arm (every folder under results/ with a records.jsonl, or the arms
named):

- bar precision and recall: a sample "writes" when its scored answer has at
  least one record, against the operator's answer (1), with 95% Wilson
  intervals;
- the Decision match rate: the share of judged records whose Decision
  matches the gold sentence on choice, rejected option and reason;
- body and description words against the caps 200/400 and 25/40, counted as
  kmctl-short-decisions counts them (outside front matter, before the first
  ``## Correction``, without HTML comments);
- shape compliance: spike:kmctl-short-decisions/1's shape check, copied in;
- readability: the median Flesch reading ease and the median model rating;
- records per change and the arm's model cost.

It also prints how often the judge agrees with the (4) labels, over every
arm's labels, since every arm uses the same judge. In the baseline run the
operator delegated (4) to claude-opus/5.5, so there this measures the
Sonnet judge against Opus, not against the operator. It prints the
Spearman rho of each readability candidate with the operator's ratings (3). A metric that rests on one of those is reported as unvalidated
when it misses its bar: judge agreement 85%, rho 0.6. It warns on stderr
when an arm's frozen rule lacks the bar sentence the gold set was labelled
against.

Usage::

    python3 scripts/score.py [ARM ...] [--results DIR]
"""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from common import BAR, RESULTS, read_jsonl, section

SOFT, HARD, DESC_SOFT, DESC_HARD = 200, 400, 25, 40
AGREEMENT_BAR, RHO_BAR = 0.85, 0.6
FIELDS = ("choice", "rejected", "reason")

# The shape check of spike:kmctl-short-decisions/1 (files/check_shape.py).
CORRECTION = re.compile(r"^## Correction\b.*$", re.MULTILINE)
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=\S)")
DECISION = re.compile(r"We chose (?P<x>.+?) over (?P<y>.+?),? because (?P<z>.+)\.")


def wilson(successes: int, total: int, z: float = 1.96) -> tuple[float, float] | None:
    """The 95% Wilson score interval for ``successes`` of ``total``, or None when ``total`` is 0."""
    if not total:
        return None
    p = successes / total
    centre = p + z * z / (2 * total)
    spread = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    denominator = 1 + z * z / total
    return max(0.0, (centre - spread) / denominator), min(1.0, (centre + spread) / denominator)


def _ranks(values: Sequence[float]) -> list[float]:
    """Each value's rank from 1, ties given their average rank."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


def spearman(xs: Sequence[float], ys: Sequence[float]) -> float | None:
    """Spearman's rho of two equal-length lists, or None when either has no spread."""
    rx, ry = _ranks(xs), _ranks(ys)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    sx = math.sqrt(sum((r - mx) ** 2 for r in rx))
    sy = math.sqrt(sum((r - my) ** 2 for r in ry))
    if not sx or not sy:
        return None
    return sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True)) / (sx * sy)


def split(text: str) -> tuple[str, str]:
    """A record's front matter and its body."""
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[3:end], text[end + 4 :]
    return "", text


def counted(text: str) -> str:
    """The part of a record's body the word caps count."""
    _, body = split(text)
    cut = CORRECTION.search(body)
    return COMMENT.sub("", body[: cut.start()] if cut else body)


def sentences(text: str) -> list[str]:
    """The sentences of ``text``, split after ., ! or ?."""
    flat = " ".join(text.split())
    return [s for s in SENTENCE_END.split(flat) if s] if flat else []


def shape_ok(text: str, description: str) -> bool:
    """Whether a record passes the spike's shape check: one "We chose X over Y because Z" sentence, short context and consequences, within 400 words."""
    body = counted(text)
    context = sentences(section(body, "Context"))
    decision = sentences(section(body, "Decision"))
    bullets = [line for line in section(body, "Consequences").splitlines() if line.startswith("- ")]
    found = DECISION.fullmatch(decision[0]) if len(decision) == 1 else None
    names_all = bool(found and all(found.group(g).strip() for g in "xyz"))
    shape = len(context) <= 3 and len(bullets) <= 3 and len(description.split()) <= DESC_HARD
    return len(body.split()) <= HARD and names_all and shape


def _syllables(word: str) -> int:
    """An estimate of the syllables in an English word."""
    word = word.lower()
    groups = len(re.findall(r"[aeiouy]+", word))
    if word.endswith("e") and groups > 1 and not word.endswith(("le", "ee")):
        groups -= 1
    return max(1, groups)


def flesch(text: str) -> float | None:
    """Flesch reading ease of a record's prose, without front matter and markdown marks, or None when it has no words."""
    prose = re.sub(r"[#*`>|\[\]()_-]", " ", counted(text))
    words = re.findall(r"[A-Za-z]+", prose)
    if not words:
        return None
    n_sentences = max(1, len(sentences(prose)))
    n_syllables = sum(_syllables(w) for w in words)
    return 206.835 - 1.015 * len(words) / n_sentences - 84.6 * n_syllables / len(words)


def _r(value: float | None, digits: int = 2) -> float | None:
    """``value`` rounded, or None."""
    return None if value is None else round(value, digits)


def _median(values: Sequence[float]) -> float | None:
    """The median rounded to one decimal, or None for no values."""
    return round(statistics.median(values), 1) if values else None


def _share(hits: int, total: int) -> float | None:
    """``hits`` over ``total`` rounded to two decimals, or None when ``total`` is 0."""
    return round(hits / total, 2) if total else None


def _record_text(record: dict) -> str:
    """The record as written in the scratch repository, or its title and body when it was never written."""
    return record.get("file") or f"# {record['title']}\n\n{record['body']}"


def calibration(results: Path, gold: dict[str, Any]) -> dict[str, Any]:
    """Each readability candidate's Spearman rho with the operator's ratings, and whether it clears 0.6."""
    rated = {key: entry["value"] for key, entry in gold.get("rating", {}).items()}
    rows = {row["key"]: row for row in read_jsonl(results / "calibration.jsonl")}
    keys = [k for k in rated if k in rows]
    out: dict[str, Any] = {"ratings_n": len(keys)}
    pairs = {
        "flesch": [(rated[k], flesch(rows[k]["text"])) for k in keys],
        "model_readability": [(rated[k], rows[k]["readability"]) for k in keys],
    }
    for name, values in pairs.items():
        values = [(a, b) for a, b in values if b is not None]
        rho = spearman([a for a, _ in values], [b for _, b in values]) if len(values) > 2 else None
        out[f"{name}_rho"] = _r(rho)
        out[f"{name}_validated"] = rho is not None and rho >= RHO_BAR
    return out


def judge_agreement(results: Path, gold: dict[str, Any]) -> tuple[int, int]:
    """How many of the (4) labels the judge agrees with, and how many it answered, over every arm's labels.

    Every arm uses the same judge, so all (4) labels validate it, whichever
    arm's records they were made on. A label key is ``ARM/SHA/SAMPLE/INDEX/FIELD``
    and is compared with that arm's matches.jsonl.
    """
    by_arm: dict[str, dict[str, dict]] = {}
    agree = compared = 0
    for key, entry in gold.get("match", {}).items():
        head, _, field = key.rpartition("/")
        name, _, record_key = head.partition("/")
        if name not in by_arm:
            by_arm[name] = {m["key"]: m for m in read_jsonl(results / name / "matches.jsonl")}
        judge = by_arm[name].get(record_key, {}).get(field)
        if judge is not None:
            compared += 1
            agree += judge == entry["value"]
    return agree, compared


def score_arm(results: Path, arm: str, gold: dict[str, Any]) -> dict[str, Any]:
    """Every number for one arm, as scores.json holds them."""
    rows = read_jsonl(results / arm / "records.jsonl")
    matches = read_jsonl(results / arm / "matches.jsonl")
    labelled = {sha: entry["value"] for sha, entry in gold.get("record", {}).items()}
    parsed = [r for r in rows if r.get("revised") is not None]
    tp = sum(1 for r in parsed if r["sha"] in labelled and r["revised"] and labelled[r["sha"]])
    fp = sum(1 for r in parsed if r["sha"] in labelled and r["revised"] and not labelled[r["sha"]])
    fn = sum(1 for r in parsed if r["sha"] in labelled and not r["revised"] and labelled[r["sha"]])
    records = [rec for r in parsed for rec in r["revised"]]
    texts = [_record_text(rec) for rec in records]
    bodies = [len(counted(t).split()) for t in texts]
    descriptions = [len(rec["description"].split()) for rec in records]
    judged = [m for m in matches if m.get("choice") is not None]
    precision_ci, recall_ci = wilson(tp, tp + fp), wilson(tp, tp + fn)

    agree, compared = judge_agreement(results, gold)
    agreement = _share(agree, compared)

    return {
        "samples": len(rows),
        "unparsed": len(rows) - len(parsed),
        "bar_precision": _share(tp, tp + fp),
        "bar_precision_interval": [round(x, 2) for x in precision_ci] if precision_ci else None,
        "bar_recall": _share(tp, tp + fn),
        "bar_recall_interval": [round(x, 2) for x in recall_ci] if recall_ci else None,
        "decision_match_rate": _share(sum(all(m[f] for f in FIELDS) for m in judged), len(judged)),
        "records": len(records),
        "body_words_median": _median(bodies),
        "body_over_200": _share(sum(b > SOFT for b in bodies), len(bodies)),
        "body_over_400": _share(sum(b > HARD for b in bodies), len(bodies)),
        "description_words_median": _median(descriptions),
        "description_over_25": _share(sum(d > DESC_SOFT for d in descriptions), len(descriptions)),
        "description_over_40": _share(sum(d > DESC_HARD for d in descriptions), len(descriptions)),
        "shape_compliance": _share(
            sum(shape_ok(t, rec["description"]) for t, rec in zip(texts, records, strict=True)), len(records)
        ),
        "flesch_median": _median([f for f in (flesch(t) for t in texts) if f is not None]),
        "model_readability_median": _median([m["readability"] for m in matches if m.get("readability")]),
        "records_per_change": _share(len(records), len(parsed)),
        "cost_usd": round(
            sum(r.get("cost_usd") or 0 for r in rows) + sum(m.get("cost_usd") or 0 for m in matches), 2
        ),
        "judge_agreement": agreement,
        "judge_answers": compared,
        "judge_validated": agreement is not None and agreement >= AGREEMENT_BAR,
        **calibration(results, gold),
    }


def _value(value: Any) -> str:
    """A number as scores.json and the README write it."""
    return "none" if value is None else str(value)


def render(arm: str, scores: dict[str, Any]) -> str:
    """The printed report for one arm, one metric per line, with unvalidated metrics marked."""
    rests_on = {
        "decision_match_rate": ("judge_agreement", "judge_validated", AGREEMENT_BAR),
        "flesch_median": ("flesch_rho", "flesch_validated", RHO_BAR),
        "model_readability_median": ("model_readability_rho", "model_readability_validated", RHO_BAR),
    }
    lines = [f"arm {arm}"]
    for key, value in scores.items():
        if key.endswith("_validated"):
            continue
        line = f"  {key}: {_value(value)}"
        if key in rests_on:
            check, flag, bar = rests_on[key]
            if not scores[flag]:
                line += f" (unvalidated: {check} {_value(scores[check])} is under {bar})"
        lines.append(line)
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    """Score the named arms, or every arm under the results folder."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("arms", nargs="*", help="arms to score (default: every results/ARM with a records.jsonl)")
    parser.add_argument("--results", type=Path, default=RESULTS, help="the results folder (default: the prototype's)")
    args = parser.parse_args(argv)
    gold_path = args.results / "gold.json"
    if not gold_path.exists():
        print(f"{gold_path} does not exist: label the gold set first (scripts/label.py)", file=sys.stderr)
        return 1
    gold = json.loads(gold_path.read_text())
    arms = args.arms or sorted(p.parent.name for p in args.results.glob("*/records.jsonl"))
    bar = " ".join(gold.get("bar", BAR).split())
    for arm in arms:
        context = args.results / arm / "context.md.txt"
        if context.exists() and bar not in " ".join(context.read_text().split()):
            print(
                f"warning: arm {arm}'s rule does not hold the bar sentence the gold set was labelled against,"
                " so its bar precision and recall compare it with a bar it was not given",
                file=sys.stderr,
            )
        scores = score_arm(args.results, arm, gold)
        (args.results / arm / "scores.json").write_text(json.dumps(scores, indent=2) + "\n")
        print(render(arm, scores))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
