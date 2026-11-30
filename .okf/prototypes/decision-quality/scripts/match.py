"""Ask a judge whether each record an arm wrote matches the operator's gold Decision, and how readable it is.

For every record in results/ARM/records.jsonl's revised answers, one call
(decision-gaps' judge call: Sonnet, no tools, an empty folder) answers
whether the record's Decision matches the gold sentence on the choice, the
rejected option and the reason, and rates the record 1 to 5 on "can a
teammate get it in 30 seconds". A record on a change with no gold sentence
gets the rating only. Answers go to results/ARM/matches.jsonl.

It also rates, once for all arms, the 20 records the operator rated (the
readability calibration set) into results/calibration.jsonl, so score.py can
test the model rating against the operator's. Both files are appended one
line per call, so a stopped run resumes.

Usage::

    python3 scripts/match.py ARM
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from common import RESULTS, Ask, claude, parse_json, read_jsonl
from label import rating_items

READABILITY = 'Rate the record 1 to 5 on one question: can a teammate who did not make the change get what was decided, and why, in 30 seconds of reading? 1 = no, 5 = easily. Put the number in "readability".'

MATCH = """You compare a decision record written for a change with the decision a person wrote for the same change.

The person's decision: {gold}

The record:

Title: {title}
Description: {description}

{body}

Does the record's decision match the person's on each of these: the option chosen ("choice"), the option turned down ("rejected"), the reason ("reason")? A field matches when it means the same thing, whatever the wording. {readability}

Answer with one JSON object and nothing else:
{{"choice": true | false, "rejected": true | false, "reason": true | false, "readability": 1-5}}"""

RATE = """You read a decision record.

{text}

{readability}

Answer with one JSON object and nothing else:
{{"readability": 1-5}}"""


def _rating(value: Any) -> int | None:
    """A 1 to 5 rating, or None when the judge gave none."""
    return value if isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 5 else None


def _verdict(value: Any) -> bool | None:
    """A true or false field answer, or None when the judge gave none."""
    return value if isinstance(value, bool) else None


def match_arm(arm_dir: Path, gold: dict[str, Any], ask: Ask) -> None:
    """Judge every revised record in ``arm_dir``/records.jsonl not yet in matches.jsonl."""
    out = arm_dir / "matches.jsonl"
    done = {row["key"] for row in read_jsonl(out)}
    decisions = gold.get("decision", {})
    with out.open("a") as lines:
        for row in read_jsonl(arm_dir / "records.jsonl"):
            for i, record in enumerate(row.get("revised") or []):
                key = f"{row['sha']}/{row['sample']}/{i}"
                if key in done:
                    continue
                sentence = decisions.get(row["sha"], {}).get("value")
                if sentence:
                    prompt = MATCH.format(gold=sentence, readability=READABILITY, **record)
                else:
                    prompt = RATE.format(text=f"Title: {record['title']}\n\n{record['body']}", readability=READABILITY)
                answer, cost = ask(prompt)
                parsed = parse_json(answer, "{") or {}
                fields = {f: (_verdict(parsed.get(f)) if sentence else None) for f in ("choice", "rejected", "reason")}
                lines.write(
                    json.dumps({"key": key, **fields, "readability": _rating(parsed.get("readability")), "cost_usd": cost})
                    + "\n"
                )
                lines.flush()


def calibrate(items: list[dict[str, str]], out: Path, ask: Ask) -> None:
    """Rate each calibration record not yet in ``out``, keeping the text rated."""
    done = {row["key"] for row in read_jsonl(out)}
    with out.open("a") as lines:
        for item in items:
            if item["key"] in done:
                continue
            answer, cost = ask(RATE.format(text=item["text"], readability=READABILITY))
            rating = _rating((parse_json(answer, "{") or {}).get("readability"))
            lines.write(json.dumps({"key": item["key"], "text": item["text"], "readability": rating, "cost_usd": cost}) + "\n")
            lines.flush()


def main(argv: list[str]) -> int:
    """Judge arm ``argv[0]``'s records and rate the calibration set."""
    if len(argv) != 1:
        print("usage: match.py ARM", file=sys.stderr)
        return 2
    gold = json.loads((RESULTS / "gold.json").read_text())
    match_arm(RESULTS / argv[0], gold, claude)
    calibrate(rating_items(), RESULTS / "calibration.jsonl", claude)
    rows = read_jsonl(RESULTS / argv[0] / "matches.jsonl")
    print(json.dumps({"records": len(rows), "cost_usd": round(sum(r["cost_usd"] or 0 for r in rows), 4)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
