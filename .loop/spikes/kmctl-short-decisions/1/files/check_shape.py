"""Check decision records rewritten into the short shape against the caps.

Usage: python3 check_shape.py REWRITE_DIR

Counts body words the way .okf/prototypes/decision-length/measure.py does
(split on whitespace, outside the front matter, cut at the first
"## Correction"), and also drops HTML comments, as the plan's check will.
For each record it checks the shape: Context at most three sentences,
Decision one sentence "We chose X over Y because Z" with X, Y and Z
non-empty, Consequences at most three bullets, description at most 40
words. A record passes when its body fits 400 words and its shape holds.
Exits 0 when at least 8 of the records pass, so the plan's risk does not
hold; exits 1 otherwise.
"""

import re
import sys
from pathlib import Path

CORRECTION = re.compile(r"^## Correction\b.*$", re.MULTILINE)
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=\S)")
DECISION = re.compile(r"We chose (?P<x>.+?) over (?P<y>.+?),? because (?P<z>.+)\.")
SOFT, HARD, DESC_HARD, NEED = 200, 400, 40, 8


def split(text: str) -> tuple[dict, str]:
    """Front matter (flat keys and simple lists) and body."""
    end = text.find("\n---", 4)
    meta: dict = {}
    key = None
    for line in text[4:end].splitlines():
        if line.startswith("- ") and key:
            meta.setdefault(key, []).append(line[2:].strip())
        elif ":" in line:
            key, _, value = line.partition(":")
            key = key.strip()
            if value.strip():
                meta[key] = value.strip().strip('"')
    return meta, text[end + 4 :]


def section(body: str, name: str) -> str:
    m = re.search(rf"^## {name}\s*$(.*?)(?=^## |\Z)", body, re.MULTILINE | re.DOTALL)
    return m.group(1).strip() if m else ""


def sentences(text: str) -> list[str]:
    flat = " ".join(text.split())
    return [s for s in SENTENCE_END.split(flat) if s] if flat else []


def main() -> int:
    rows = []
    for path in sorted(Path(sys.argv[1]).glob("*.md")):
        meta, body = split(path.read_text(encoding="utf-8"))
        cut = CORRECTION.search(body)
        counted = COMMENT.sub("", body[: cut.start()] if cut else body)
        words = len(counted.split())
        ctx = sentences(section(counted, "Context"))
        dec = sentences(section(counted, "Decision"))
        cons = [ln for ln in section(counted, "Consequences").splitlines() if ln.startswith("- ")]
        m = DECISION.fullmatch(dec[0]) if len(dec) == 1 else None
        names_all = bool(m and all(m.group(g).strip() for g in "xyz"))
        desc = len(meta.get("description", "").split())
        shape = len(ctx) <= 3 and len(cons) <= 3 and desc <= DESC_HARD
        passed = words <= HARD and names_all and shape
        rows.append((path.name, meta, words, len(ctx), len(dec), names_all, len(cons), desc, passed))

    print("record\torig_core\tbody\tfit200\tfit400\tctx_sent\tdec_sent\tX_over_Y_because_Z\tbullets\tdesc\tpass")
    for name, meta, words, c, d, n, b, desc, p in rows:
        print(
            f"{name}\t{meta.get('original_core')}\t{words}\t{words <= SOFT}\t{words <= HARD}"
            f"\t{c}\t{d}\t{n}\t{b}\t{desc}\t{p}"
        )
    print()
    for name, meta, *_ in rows:
        print(f"{name} moved: {'; '.join(meta.get('moved', []))}")
        print(f"{name} dropped: {'; '.join(meta.get('dropped', []))}")
    n = len(rows)
    fit200 = sum(r[2] <= SOFT for r in rows)
    fit400 = sum(r[2] <= HARD for r in rows)
    named = sum(r[5] for r in rows)
    passed = sum(r[8] for r in rows)
    print()
    print(f"records: {n}; fit 200: {fit200}; fit 400: {fit400}; decision names X, Y and Z: {named}; pass: {passed}")
    print(f"risk holds: {passed < NEED} (need {NEED} of {n} to pass)")
    return 0 if passed >= NEED else 1


if __name__ == "__main__":
    sys.exit(main())
