"""Spike R1: can the action's suggest path carry comment removals spread through the body?

Runs the real helpers from action/agent.py (diff_hunks, changed_lines, edits,
clean, shown) on a record written by kmctl's new_concept, in a scratch git
repo, and checks whether the parts the action would post, applied as GitHub
applies a batch, give the accepted text with comments stripped.
Exit 0 only when case (a) gives one clean suggestion reproducing new.
"""

import re
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

REPO = Path.cwd()
sys.path.insert(0, str(REPO / "action"))
import agent  # noqa: E402
from kmctl.accept import accepted_text, unfilled  # noqa: E402
from kmctl.concepts import new_concept  # noqa: E402

NOW = datetime(2026, 12, 7, 12, 0, tzinfo=UTC)
BY = "human:someone"


def git(root, *args):
    return subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True
    ).stdout


def strip_comments(text):
    """Simulated planned change: drop each HTML comment in the body and the blank line after it."""
    end = text.index("\n---", 4) + 4
    head, body = text[:end], text[end:]
    body = re.sub(r"<!--.*?-->\n(\n)?", "", body, flags=re.DOTALL)
    # a comment at the very end of the file (no trailing newline after it)
    body = re.sub(r"\n*<!--.*?-->\n?$", "\n", body, flags=re.DOTALL)
    return head + body


def fill(text):
    out = []
    n = 0
    for line in text.split("\n"):
        out.append(line)
    text = "\n".join(out)
    sentences = {
        "## Context": "Records keep template tips nobody reads.",
        "### Who this affects": "Everyone who writes a decision record.",
        "## Decision": "We chose stripping comments on accept over leaving them because they are noise.",
        "### What becomes easier": "Reading an accepted record.",
        "### What becomes harder": "Nothing much.",
        "### Risks we accept": "A wanted comment is lost.",
        "## Revisit when": "Someone needs comments in a record.",
    }
    for head, sentence in sentences.items():
        pat = re.compile(rf"^({re.escape(head)}\n\n<!--.*?-->)\n", re.M | re.S)
        text, k = pat.subn(lambda m: m.group(1) + "\n\n" + sentence + "\n", text, count=1)
        n += k
    return text


def apply(text, parts):
    """Apply suggestions by head-side line numbers, as a batch commit does (bottom up)."""
    lines = text.split("\n")
    for first, last, repl in sorted(parts, key=lambda p: p[0], reverse=True):
        lines[first - 1 : last] = repl
    return "\n".join(lines)


def decide(root, fork, head, path, text, new, on_base):
    """Mirror suggest()'s choice: parts posted, file comment, split fallback, or nothing."""
    ranges, deleted = agent.diff_hunks(root, fork, head)
    hunks, cuts = ranges.get(path, []), deleted.get(path, set())
    status_line = next(
        (n for n, l in enumerate(text.split("\n"), 1) if l.startswith("status:")), 0
    )
    whole = agent.changed_lines(text, new)
    parts = [whole] if agent.clean(*whole[:2], hunks, cuts) else agent.edits(text, new)
    if all(agent.clean(f, l, hunks, cuts) for f, l, _ in parts):
        return "post", parts, hunks
    if not on_base:
        return "file comment (kmctl accept)", parts, hunks
    if any(f <= status_line <= l and agent.shown(f, l, hunks) for f, l, _ in parts):
        return "split fallback file comment", parts, hunks
    return "nothing", parts, hunks


def run_case(label, base_text, head_text, strip):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        git(root, "init", "-q", "-b", "main")
        git(root, "config", "user.email", "x@x")
        git(root, "config", "user.name", "x")
        (root / ".okf/decisions").mkdir(parents=True)
        (root / ".okf/decisions/.keep").write_text("")
        path = ".okf/decisions/0001-strip.md"
        if base_text is not None:
            (root / path).write_text(base_text)
        git(root, "add", "-A")
        git(root, "commit", "-qm", "base")
        fork = git(root, "rev-parse", "HEAD").strip()
        (root / path).write_text(head_text)
        git(root, "add", "-A")
        git(root, "commit", "-qm", "head")
        head = git(root, "rev-parse", "HEAD").strip()
        new = accepted_text(head_text, BY, NOW)
        if strip:
            new = strip_comments(new)
        verdict, parts, hunks = decide(
            root, fork, head, path, head_text, new, base_text is not None
        )
        applied = apply(head_text, parts) if verdict == "post" else None
        ok = applied == new
        print(f"[{label}] strip={strip} hunks={hunks} verdict={verdict} parts={len(parts)}")
        for f, l, repl in parts:
            print(f"    lines {f}-{l} -> {len(repl)} lines")
        if verdict == "post":
            print(f"    applied == new: {ok}; comments left: {applied.count('<!--')}")
        return verdict, len(parts), ok


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        subprocess.run(["kmctl", "init", "--path", str(root)], check=True, capture_output=True)
        made = new_concept(root, "decision", "Strip comments", "One line.", now=NOW, draft=True)
        rel = getattr(made, "path", None) or getattr(made, "rel", None)
        raw = (root / rel).read_text() if rel else None
        if raw is None:
            raw = next((root / ".okf/decisions").glob("0*.md")).read_text()
    record = fill(raw)
    print("comments in record:", record.count("<!--"), "unfilled:", unfilled(record))
    stripped = strip_comments(accepted_text(record, BY, NOW))
    print("comments after strip:", stripped.count("<!--"))
    # (b) the PR edits one Decision sentence of a draft already on the base
    edited = record.replace("because they are noise.", "because they are noise to readers.")
    # (b2) the PR also edits the generated at line, so the diff shows the status line
    edited2 = re.sub(r"^  at: .*$", "  at: 2026-12-07T13:00:00Z", edited, count=1, flags=re.M)
    results = {}
    for strip in (False, True):
        results[("a", strip)] = run_case("a: added whole", None, record, strip)
        results[("b", strip)] = run_case("b: on base, body edit", record, edited, strip)
        results[("b2", strip)] = run_case("b2: on base, body+status-area edit", record, edited2, strip)
    v, n, ok = results[("a", True)]
    sys.exit(0 if (v == "post" and n == 1 and ok) else 1)


main()
