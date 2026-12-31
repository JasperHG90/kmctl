"""R1: does a 'Superseded by' top line plus a description prefix on accepted records trip any check?

Clones the repo, edits ADR 0023 and 0059 (status: deprecated) and, as a control,
ADR 0001 (status: stable), commits on a branch, then runs every reader the risk
names on base and branch and diffs the findings. Exits 0 only when no check
reports a new finding on the edited records.
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

SRC = Path.cwd()
LINE = "> Superseded by [ADR 0067](0067-review-due-compares-each-page-with-its-own-last-commit.md) on 2026-12-07."
EDITED = ["0023-", "0059-", "0001-"]


def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def edit(path: Path) -> None:
    text = path.read_text()
    text = re.sub(r'^description: "', 'description: "Superseded by ADR 0067. ', text, count=1, flags=re.M)
    text = re.sub(r"^(# ADR \d{4}: .*)$", lambda m: m.group(1) + "\n\n" + LINE, text, count=1, flags=re.M)
    path.write_text(text)


def main() -> int:
    work = Path(tempfile.mkdtemp()) / "repo"
    subprocess.run(["git", "clone", "-q", str(SRC), str(work)], check=True)
    run(["git", "config", "user.email", "spike@example.invalid"], work)
    run(["git", "config", "user.name", "spike"], work)
    run(["git", "switch", "-q", "-c", "spike-sup"], work)
    base = run(["git", "rev-parse", "HEAD"], work)[1].strip()

    checks = {
        "check --base": ["uv", "run", "kmctl", "check", "--base", base],
        "check": ["uv", "run", "kmctl", "check"],
        "okf strict": ["uv", "run", "python", "tests/vendor/okf/okf_validate.py", ".okf", "--strict"],
    }
    before = {k: run(c, work) for k, c in checks.items()}

    files = []
    for prefix in EDITED:
        (f,) = (work / ".okf/decisions").glob(prefix + "*.md")
        edit(f)
        files.append(f)
        print("=== edited", f.name, "\n" + "\n".join(f.read_text().splitlines()[:22]), "\n")
    run(["git", "commit", "-qam", "spike: superseded top line"], work)
    print("diff stat:", run(["git", "diff", "--stat", base, "HEAD"], work)[1])

    bad = False
    for k, c in checks.items():
        rc, out = run(c, work)
        brc, bout = before[k]
        new = sorted(set(out.splitlines()) - set(bout.splitlines()))
        print(f"=== {k}: base exit {brc}, branch exit {rc}")
        print("  new output lines:", *new or ["(none)"], sep="\n    ")
        hits = [l for l in new if any(p[:4] in l for p in EDITED)]
        if rc != brc or hits:
            bad = True

    # kmaudit's section cutter: the reader of record bodies.
    code = (
        "import sys; from pathlib import Path; from kmaudit.sections import concept_sections\n"
        "b=Path('.okf')\n"
        "for a in sys.argv[1:]:\n"
        " s=concept_sections(b, Path(a)); print(Path(a).name, len(s), [x.section for x in s][:4])\n"
    )
    rc, out = run(["uv", "run", "python", "-c", code, *map(str, files)], work)
    print("=== kmaudit concept_sections, exit", rc, "\n" + out)
    bad |= rc != 0

    # CI's only skip today: release.py check-range. A skip here would be wrong.
    rc, out = run(["uv", "run", "scripts/release.py", "check-range", base, "HEAD"], work)
    print("=== release.py check-range exit", rc, "(non-zero = full CI runs)\n" + out)
    bad |= rc == 0
    print("RESULT:", "flagged" if bad else "no check flags it")
    return 1 if bad else 0


sys.exit(main())
