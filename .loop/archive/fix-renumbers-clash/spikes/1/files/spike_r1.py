"""Spike R1 (fix-renumbers-clash): does the mv call `kmctl check --base` names
finish the renumber, before and after merging main, so check then passes?

Exit 0 only when, in both cases, mv accepts the named move, `kmctl check
--base main` exits 0 afterwards, and the link to the moved record points at
the new file with text "ADR 0003" (and no link still says ADR 0002 for it).
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from kmctl.concepts import new_concept
from kmctl.mv import mv

KMCTL = str(Path(sys.executable).parent / "kmctl")
MOVE = re.compile(r"kmctl's mv tool \(old (decisions/[^,]+), new (decisions/[^)]+)\)")


def run(cwd, *args, ok=True):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    if ok and p.returncode != 0:
        sys.exit(f"FAILED {args}: {p.stdout}\n{p.stderr}")
    return p


def git(cwd, *args, ok=True):
    return run(cwd, "git", *args, ok=ok)


def check(root, *extra):
    p = run(root, KMCTL, "check", "--json", *extra, ok=False)
    try:
        findings = json.loads(p.stdout)
    except json.JSONDecodeError:
        findings = p.stdout + p.stderr
    return p.returncode, findings


def fill(path: Path, extra: str = "") -> None:
    """Drop the template comments and give each section a line of text."""
    text = path.read_text()
    text = re.sub(r"<!--.*?-->\n*", "", text, flags=re.S)
    text = re.sub(r"(## [^\n]+\n)", r"\1\nWe chose this over that because it is short.\n", text)
    path.write_text(text.rstrip() + "\n" + extra)


def decision(root, title):
    made = new_concept(root, "decision", title, f"{title} for the spike.")
    fill(root / made.path)
    return made


def build(tmp: Path) -> Path:
    root = tmp / "repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "spike@example.com")
    git(root, "config", "user.name", "spike")
    git(root, "config", "commit.gpgsign", "false")
    run(root, KMCTL, "init")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "init")
    git(root, "branch", "feature")
    a = decision(root, "Pick alpha")
    run(root, KMCTL, "check", "--fix", ok=False)
    git(root, "add", "-A")
    git(root, "commit", "-qm", "main adds 0002-a")
    print("main added", a.path)
    git(root, "checkout", "-q", "feature")
    b = decision(root, "Pick beta")
    print("branch added", b.path)
    practice = new_concept(root, "practice", "Lean on beta", "A practice that cites beta.")
    p = root / practice.path
    p.write_text(p.read_text() + f"\nWe follow [ADR 0002](../decisions/{Path(b.path).name}).\n")
    run(root, KMCTL, "check", "--fix", ok=False)
    git(root, "add", "-A")
    git(root, "commit", "-qm", "branch adds 0002-b and a practice citing it")
    return root


def case(root: Path, label: str) -> bool:
    print(f"\n=== Case {label} ===")
    code, findings = check(root, "--base", "main")
    print("check before mv: exit", code)
    print(json.dumps(findings, indent=1) if not isinstance(findings, str) else findings)
    calls = sorted({m.groups() for f in findings if isinstance(f, dict) for m in MOVE.finditer(f["message"])})
    # Only moves check says to make: a message naming "if this branch added" is a guess.
    named = sorted({
        m.groups()
        for f in findings
        if isinstance(f, dict) and "if this branch" not in f["message"] and "either one" not in f["message"]
        for m in MOVE.finditer(f["message"])
    })
    print("mv calls named:", calls, "attributed:", named)
    if len(named) != 1:
        print(f"Case {label}: expected exactly one attributed mv call")
        return False
    old, new = named[0]
    try:
        moved = mv(root, old, new)
    except Exception as e:  # noqa: BLE001
        print(f"Case {label}: mv refused: {e}")
        return False
    print("mv:", moved)
    code, findings = check(root, "--base", "main")
    print("check after mv: exit", code)
    print(json.dumps(findings, indent=1) if not isinstance(findings, str) else findings)
    practice = next(p for p in (root / ".okf/practices").glob("*.md") if p.name != "index.md")
    text = practice.read_text()
    link_ok = f"[ADR 0003](../decisions/{Path(new).name}.md)" in text and "ADR 0002" not in text
    print("practice link line:", [ln for ln in text.splitlines() if "ADR" in ln])
    record = root / ".okf" / f"{new}.md"
    print("decisions now:", sorted(p.name for p in (root / ".okf/decisions").glob("*.md")))
    titles = {f.name: next(ln for ln in f.read_text().splitlines() if ln.startswith("title:"))
              for f in (root / ".okf/decisions").glob("0*.md")}
    print("titles:", titles)
    title_ok = "ADR 0003" in titles.get(Path(new).name + ".md", "")
    ok = code == 0 and link_ok and title_ok and record.is_file()
    print(f"Case {label}: mv accepted, check exit {code}, link ok {link_ok} -> {'PASS' if ok else 'FAIL'}")
    return ok


def main() -> int:
    tmp = Path(tempfile.mkdtemp())
    try:
        root = build(tmp)
        a_ok = case(root, "A (before merge)")
        git(root, "reset", "-q", "--hard", "HEAD")
        git(root, "clean", "-qfd")
        merged = git(root, "merge", "-q", "--no-edit", "main", ok=False)
        if merged.returncode != 0:
            print("merge conflicts:", git(root, "diff", "--name-only", "--diff-filter=U").stdout.split())
            # Indexes are generated: take either side, let check --fix rewrite them.
            for f in git(root, "diff", "--name-only", "--diff-filter=U").stdout.split():
                if not f.endswith("index.md"):
                    sys.exit(f"unexpected conflict in {f}")
                git(root, "checkout", "--theirs", "--", f)
            run(root, KMCTL, "check", "--fix", ok=False)
            git(root, "add", "-A")
            git(root, "commit", "-qm", "merge main")
        print("after merge, decisions:", sorted(p.name for p in (root / ".okf/decisions").glob("*.md")))
        b_ok = case(root, "B (after merge)")
        print(f"\nRESULT: A {'PASS' if a_ok else 'FAIL'}, B {'PASS' if b_ok else 'FAIL'}")
        return 0 if a_ok and b_ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
