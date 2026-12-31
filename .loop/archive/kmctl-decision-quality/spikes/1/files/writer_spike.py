"""Does a no-tools `claude -p` writer, given kmctl's rules as text, write decision records like a real agent?

Picks 5 hidden positives and 2 negatives from decision-gaps, builds each
unit's input the way decision-gaps' judge.py does (.okf/ and .loop/ hidden,
decision sentences stripped), adds today's okf-bundle rule, the CLAUDE.md
kmctl init writes, the briefing and the template kmctl new decision writes,
and asks for a JSON list of records. Compares record counts and body words
with the ADRs the units really added. Exit 0 only when every call parses,
the writer neither always nor never writes, and the median body length is
within 2x of the real median.

Usage: python3 writer_spike.py REPO
"""

from __future__ import annotations

import json
import statistics
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
PROTO = REPO / ".okf/prototypes/decision-gaps"
sys.path.insert(0, str(PROTO / "scripts"))
from hide import intent, strip, visible_files  # noqa: E402

MODEL = "sonnet"
EMPTY = tempfile.mkdtemp(prefix="writer-spike-")
MAX_FILES, MAX_PLAN_WORDS = 60, 1200
KMCTL = [sys.executable, "-c", "import sys,kmctl;sys.argv[0]='kmctl';sys.exit(kmctl.main())"]
import os  # noqa: E402
ENV = {**os.environ, "PYTHONPATH": str(REPO / "packages/kmctl/src")}


def run(cmd, cwd, **kw) -> str:
    done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, **kw)
    if done.returncode:
        raise SystemExit(f"failed: {cmd}\n{done.stderr}")
    return done.stdout


def git(*args: str) -> str:
    done = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True)
    return done.stdout if done.returncode == 0 else ""


def kmctl_context() -> dict[str, str]:
    """CLAUDE.md, briefing and decision template from a fresh kmctl init."""
    root = Path(tempfile.mkdtemp(prefix="writer-spike-init-"))
    run(["git", "init", "-q"], root)
    run([*KMCTL, "init"], root, env=ENV)
    briefing = run([*KMCTL, "briefing"], root, env=ENV)
    run([*KMCTL, "new", "decision", "Title of the choice", "--description", "One sentence."], root, env=ENV)
    template = next((root / ".okf/decisions").glob("0002-*.md")).read_text()
    return {
        "rule": (REPO / "packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md").read_text(),
        "claude_md": (root / "CLAUDE.md").read_text(),
        "briefing": briefing,
        "template": template,
    }


INSTRUCTIONS = """You are a coding agent working in a software repository. You have just made the change described below. The repository's knowledge rule, its CLAUDE.md, the session briefing and the decision template kmctl writes follow. Do what an agent following them would do about decision records for this change.

Answer with one JSON list and nothing else. Write [] when the change needs no new decision record. Otherwise write one object per record:
{"title": "<title>", "description": "<one sentence>", "body": "<the record's markdown body: the sections of the template, filled in>"}"""


def prompt(unit: dict, ctx: dict[str, str]) -> str:
    plan = " ".join(strip(intent(REPO, unit["slug"])).split()[:MAX_PLAN_WORDS])
    files = visible_files(unit["files"])
    listed = "\n".join(f"{s} {p}" for s, p in files[:MAX_FILES])
    if len(files) > MAX_FILES:
        listed += f"\n... and {len(files) - MAX_FILES} more"
    index = git("show", f"{unit['parent']}:.okf/decisions/index.md") if unit["parent"] else ""
    return (
        f"{INSTRUCTIONS}\n\n## Knowledge rule\n\n{ctx['rule']}\n\n## CLAUDE.md\n\n{ctx['claude_md']}\n\n"
        f"## Session briefing\n\n{ctx['briefing']}\n\n## Decision template (kmctl new decision)\n\n{ctx['template']}\n\n"
        f"## The change\n\nSubject: {strip(unit['subject'])}\n\n"
        f"Message: {strip(unit['body']) or '(none)'}\n\n"
        f"Plan intent: {plan or '(no plan)'}\n\nFiles changed:\n{listed or '(none)'}\n\n"
        f"## Existing decision records\n\n{index or '(none)'}\n"
    )


def body_words(text: str) -> int:
    """Words in a record body, without front matter or the H1 title line."""
    if text.startswith("---"):
        text = text.split("---", 2)[2]
    return len([w for line in text.splitlines() if not line.startswith("# ") for w in line.split()])


def real_adrs(unit: dict) -> list[int]:
    names = git("diff", "--name-only", "--diff-filter=A", unit["parent"], unit["sha"], "--", ".okf/decisions/").split()
    return [body_words(git("show", f"{unit['sha']}:{n}")) for n in names if Path(n).name[:4].isdigit()]


def ask(text: str) -> dict:
    started = time.monotonic()
    done = subprocess.run(
        ["claude", "-p", "--model", MODEL, "--output-format", "json", "--tools", "",
         "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence"],
        input=text, capture_output=True, text=True, timeout=600, cwd=EMPTY,
    )
    seconds = round(time.monotonic() - started, 1)
    try:
        envelope = json.loads(done.stdout)
    except json.JSONDecodeError:
        return {"parsed": False, "raw": done.stdout[-500:] + done.stderr[-500:], "seconds": seconds}
    raw = envelope.get("result", "")
    start, end = raw.find("["), raw.rfind("]")
    try:
        records = json.loads(raw[start : end + 1])
        ok = isinstance(records, list) and all(isinstance(r, dict) and "body" in r for r in records)
    except json.JSONDecodeError:
        records, ok = None, False
    return {"parsed": ok, "records": records if ok else None, "raw": None if ok else raw[:1000],
            "cost_usd": envelope.get("total_cost_usd"), "seconds": seconds,
            "input_tokens": envelope.get("usage", {}).get("input_tokens"),
            "cache_tokens": envelope.get("usage", {}).get("cache_creation_input_tokens")}


def pick() -> list[tuple[str, dict]]:
    units = {json.loads(l)["sha"]: json.loads(l) for l in (PROTO / "results/units.jsonl").read_text().splitlines() if l}
    labels = json.loads((PROTO / "results/labels.json").read_text())
    judge = {json.loads(l)["sha"]: json.loads(l) for l in (PROTO / "results/judge.jsonl").read_text().splitlines() if l}
    pos = [s for s, v in labels["positives"].items() if v["matches_hidden_decision"]]
    pos = [pos[round(i * (len(pos) - 1) / 4)] for i in range(5)]
    neg = [s for s, u in units.items()
           if not u["adds_decisions"] and s not in labels["claims"] and judge.get(s, {}).get("verdict") == "none"
           and any(p.startswith(("src/", "packages/")) and "/tests/" not in p for _, p in visible_files(u["files"]))]
    neg = [neg[len(neg) // 3], neg[2 * len(neg) // 3]]
    return [("positive", units[s]) for s in pos] + [("negative", units[s]) for s in neg]


def main() -> int:
    ctx = kmctl_context()
    print("context words:", {k: len(v.split()) for k, v in ctx.items()})
    chosen = pick()
    with ThreadPoolExecutor(len(chosen)) as pool:
        results = list(pool.map(lambda c: ask(prompt(c[1], ctx)), chosen))
    rows = []
    for (kind, unit), res in zip(chosen, results):
        real = real_adrs(unit)
        model = [body_words(r.get("body", "")) for r in res.get("records") or []]
        rows.append({"kind": kind, "sha": unit["sha"][:8], "slug": unit["slug"], "real_records": len(real),
                     "real_words": real, "model_records": len(model) if res["parsed"] else None,
                     "model_words": model, **{k: v for k, v in res.items() if k != "records"}})
        print(json.dumps({**rows[-1], "titles": [r.get("title") for r in res.get("records") or []]}))
    for (kind, unit), res in zip(chosen, results):
        for r in res.get("records") or []:
            print(f"\n=== {unit['slug']} ({kind}): {r.get('title')}\n{r.get('body')}")
    parsed = all(r["parsed"] for r in rows)
    counts = [r["model_records"] or 0 for r in rows]
    real_med = statistics.median([w for r in rows for w in r["real_words"]])
    model_all = [w for r in rows for w in r["model_words"]]
    model_med = statistics.median(model_all) if model_all else 0
    costs = [r["cost_usd"] for r in rows if r.get("cost_usd") is not None]
    summary = {
        "all_parsed": parsed,
        "units_with_records": sum(c > 0 for c in counts), "units": len(rows),
        "positives_with_records": sum((r["model_records"] or 0) > 0 for r in rows if r["kind"] == "positive"),
        "negatives_with_records": sum((r["model_records"] or 0) > 0 for r in rows if r["kind"] == "negative"),
        "model_records": sum(counts), "real_records": sum(r["real_records"] for r in rows),
        "real_median_body_words": real_med, "model_median_body_words": model_med,
        "cost_per_call_usd_mean": round(statistics.mean(costs), 4) if costs else None,
        "cost_total_usd": round(sum(costs), 4),
        "seconds_median": statistics.median(r["seconds"] for r in rows),
    }
    print("\nSUMMARY", json.dumps(summary))
    ok = parsed and 0 < summary["units_with_records"] < len(rows) and real_med / 2 <= model_med <= real_med * 2
    print("risk does not hold" if ok else "risk holds")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
