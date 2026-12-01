"""Measure how long this repository's decision records are, and what caps on them would flag.

Run from the repository root:

    uv run python .okf/prototypes/decision-length/measure.py

Counts words the way kmctl's summary check does (``body_words``: split on
whitespace, outside the front matter), with and without ``## Correction``
sections, and the words in each record's front matter ``description``. Uses
git for each record's first commit, and whether it was edited after that.
"""

import re
import statistics
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
DECISIONS = ROOT / ".okf" / "decisions"
RECORD = re.compile(r"\d{4,}-.+\.md")
CORRECTION = re.compile(r"^## Correction\b.*$", re.MULTILINE)
SOFT_BODY, HARD_BODY, SOFT_DESC, HARD_DESC = 200, 400, 25, 40


def split(text: str) -> tuple[dict, str]:
    """The front matter and the body of one record."""
    text = text.replace("\r\n", "\n")
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        return yaml.safe_load(text[4:end]) or {}, text[end + 4 :]
    return {}, text


def without_corrections(body: str) -> str:
    """``body`` cut at its first ``## Correction`` heading."""
    match = CORRECTION.search(body)
    return body[: match.start()] if match else body


def git(*args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True
    ).stdout


def commits(path: Path) -> list[str]:
    """Commit dates touching ``path``, oldest first."""
    rel = path.relative_to(ROOT).as_posix()
    out = git("log", "--follow", "--format=%cs", "--", rel)
    return list(reversed(out.split()))


def summary(name: str, values: list[int], caps: tuple[int, ...]) -> None:
    over = ", ".join(f"over {c}: {sum(v > c for v in values)}" for c in caps)
    q = statistics.quantiles(values, n=10)
    print(
        f"{name}: n={len(values)} median={statistics.median(values):.0f} "
        f"p10={q[0]:.0f} p90={q[-1]:.0f} min={min(values)} max={max(values)}; {over}"
    )


def main() -> None:
    rows = []
    for path in sorted(DECISIONS.glob("*.md")):
        if not RECORD.fullmatch(path.name):
            continue
        meta, body = split(path.read_text(encoding="utf-8"))
        dates = commits(path)
        rows.append(
            {
                "file": path.name,
                "status": meta.get("status"),
                "body": len(body.split()),
                "core": len(without_corrections(body).split()),
                "corrections": len(CORRECTION.findall(body)),
                "desc": len(str(meta.get("description", "")).split()),
                "first": dates[0] if dates else "uncommitted",
                "edited": len(dates) > 1,
            }
        )
    first = sorted(r["first"] for r in rows if r["first"] != "uncommitted")
    print(f"records: {len(rows)}; first commit {first[0]}, last {first[-1]}")
    from datetime import date

    weeks = (date.fromisoformat(first[-1]) - date.fromisoformat(first[0])).days / 7
    print(f"rate: {len(first) / weeks:.1f} records/week over {weeks:.1f} weeks")
    summary("body words (all)", [r["body"] for r in rows], (SOFT_BODY, HARD_BODY, 800))
    summary(
        "body words (no Correction)",
        [r["core"] for r in rows],
        (SOFT_BODY, HARD_BODY, 800),
    )
    summary("description words", [r["desc"] for r in rows], (SOFT_DESC, HARD_DESC))
    with_corr = [r for r in rows if r["corrections"]]
    print(
        f"records with a Correction: {len(with_corr)}; their Correction words: "
        f"{sum(r['body'] - r['core'] for r in with_corr)} of {sum(r['body'] for r in with_corr)}"
    )
    long_edited = [r for r in rows if r["core"] > HARD_BODY and r["edited"]]
    print(
        f"edited after first commit: {sum(r['edited'] for r in rows)} of {len(rows)}; "
        f"over {HARD_BODY} (no Correction) and edited later: {len(long_edited)}"
    )
    print("\nfile\tstatus\tbody\tcore\tcorrections\tdesc\tfirst")
    for r in rows:
        print(
            f"{r['file']}\t{r['status']}\t{r['body']}\t{r['core']}\t"
            f"{r['corrections']}\t{r['desc']}\t{r['first']}"
        )


if __name__ == "__main__":
    main()
