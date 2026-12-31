"""Spike R2: does a `## Superseded` section in .okf/decisions/index.md break its readers or check --fix?

Runs in a throwaway worktree (cwd). Exits 0 only when:
- strict OKF validation passes on the sectioned index,
- `kmctl check` passes on it,
- a prototype section_index writes that shape and check --fix is a fixed point
  (twice gives the same bytes), including after a new entry is appended at the
  end and when every record is superseded,
- okf_mcp's read_concept returns the sectioned index verbatim and its
  search/neighbour walks skip index.md.
Stock check --fix flattening the section is reported, not failed on: that is
the change the plan makes.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import kmctl.checks as checks
from kmctl.concepts import index_entry
from kmctl.okf import field, split_front_matter

ROOT = Path.cwd()
DEC = ROOT / ".okf" / "decisions"
INDEX = DEC / "index.md"
BIN = Path(sys.executable).parent
OKF_MCP = Path("/home/vscode/workspace/apm_modules/scaccogatto/okf-skills/servers/okf_mcp.py")
ok = True


def say(label, good, detail=""):
    global ok
    ok &= good
    print(f"[{'PASS' if good else 'FAIL'}] {label}{': ' + detail if detail else ''}")


def deprecated(section: Path, page: Path) -> bool:
    meta, _ = split_front_matter(page.read_text(encoding="utf-8"))
    return section.name == "decisions" and field(meta, "status") == "deprecated"


def proto_section_index(section: Path) -> str:
    """Prototype: live entries, then `## Superseded`, then deprecated decisions."""
    stock = ORIG_SECTION_INDEX(section)  # header + flat entries, stock behaviour
    pages = checks._section_concepts(section)
    entries = [checks._concept_entry(section, p) for p in pages]
    header = stock.splitlines()[: len(stock.splitlines()) - len(entries)]
    # A header that ran into the old Superseded heading (no live entry above it) drops it.
    while header and header[-1].strip() in ("", "## Superseded"):
        header.pop()
    live = [e for e, p in zip(entries, pages) if not deprecated(section, p)]
    old = [e for e, p in zip(entries, pages) if deprecated(section, p)]
    lines = header + [""] + live
    if old:
        lines += ["", "## Superseded", ""] + old
    return "\n".join(lines) + "\n"


ORIG_SECTION_INDEX = checks.section_index
before = INDEX.read_bytes()

# 1. Hand-write the sectioned shape (same as the prototype would).
shaped = proto_section_index(DEC)
INDEX.write_text(shaped, encoding="utf-8")
n_live = shaped.split("## Superseded")[0].count("\n- [")
n_old = shaped.split("## Superseded")[1].count("\n- [")
print(f"sectioned index: {n_live} live entries, {n_old} under ## Superseded")

# 2. Strict OKF validation.
r = subprocess.run([sys.executable, "tests/vendor/okf/okf_validate.py", ".okf", "--strict"],
                   capture_output=True, text=True)
say("okf_validate --strict on sectioned index", r.returncode == 0,
    f"exit {r.returncode}; " + (r.stdout + r.stderr).strip().splitlines()[-1])
warn = [l for l in (r.stdout + r.stderr).splitlines() if "decisions/index" in l]
say("validator says nothing about decisions/index.md", not warn, "; ".join(warn))

# 3. kmctl check (no fix).
r = subprocess.run([str(BIN / "kmctl"), "check"], capture_output=True, text=True)
idx = [l for l in (r.stdout + r.stderr).splitlines() if "decisions/index" in l]
say("kmctl check passes on sectioned index", r.returncode == 0 and not idx,
    f"exit {r.returncode}; index lines: {idx or 'none'}")
if r.returncode:
    print(r.stdout[-2000:], r.stderr[-2000:])

# 4. Stock check --fix (in-process, same function the CLI and MCP call).
created, updated = checks.fix_okf_indexes(ROOT)
after_stock = INDEX.read_text(encoding="utf-8")
print(f"[INFO] stock fix_okf_indexes rewrote: {updated}; "
      f"'## Superseded' kept: {'## Superseded' in after_stock}; "
      f"equals pre-spike index: {after_stock.encode() == before}")

# 5. Prototype section_index: fixed point.
checks.section_index = proto_section_index
INDEX.write_text(after_stock, encoding="utf-8")  # start from the flat index
checks.fix_okf_indexes(ROOT)
first = INDEX.read_bytes()
_, upd2 = checks.fix_okf_indexes(ROOT)
second = INDEX.read_bytes()
say("prototype fix: flat -> sectioned", first == shaped.encode())
say("prototype fix twice: same bytes", first == second and not upd2, f"second run rewrote {upd2}")

# 5b. A new live entry appended at the end (concepts._append_entry) is moved up.
new = DEC / "9999-spike-live.md"
new.write_text("---\ntitle: 'ADR 9999: spike'\ndescription: d\nstatus: draft\n---\n\n# x\n", encoding="utf-8")
INDEX.write_text(first.decode() + index_entry("ADR 9999: spike", new.name, "d") + "\n", encoding="utf-8")
r = subprocess.run([str(BIN / "kmctl"), "check"], capture_output=True, text=True)
say("kmctl check passes with new entry appended after ## Superseded",
    not [l for l in (r.stdout + r.stderr).splitlines() if "decisions/index" in l])
checks.fix_okf_indexes(ROOT)
t = INDEX.read_text(encoding="utf-8")
say("prototype fix moves appended live entry above ## Superseded",
    t.index("9999-spike-live.md") < t.index("## Superseded"))
a = INDEX.read_bytes(); checks.fix_okf_indexes(ROOT)
say("... and a second fix leaves it unchanged", a == INDEX.read_bytes())
new.unlink()

# 5c. Every record superseded: heading must not duplicate into the header.
tmp = Path(tempfile.mkdtemp()) / "decisions"
tmp.mkdir()
(tmp / "0001-a.md").write_text("---\ntitle: A\ndescription: d\nstatus: deprecated\n---\n\n# A\n", encoding="utf-8")
(tmp / "index.md").write_text("# Decisions\n\n## Superseded\n\n- [A](0001-a.md): d\n", encoding="utf-8")
x1 = proto_section_index(tmp); (tmp / "index.md").write_text(x1, encoding="utf-8")
x2 = proto_section_index(tmp)
say("all-superseded index: one heading, fixed point", x1 == x2 and x1.count("## Superseded") == 1, repr(x1))
shutil.rmtree(tmp.parent)

# 6. okf_mcp (pinned a8b96420): read_concept on the index, and its walks skip index.md.
src = OKF_MCP.read_text(encoding="utf-8")
sys.path.insert(0, str(OKF_MCP.parent))
import okf_mcp  # noqa: E402

INDEX.write_text(shaped, encoding="utf-8")
p = okf_mcp.concept_path(ROOT / ".okf", "decisions/index")
say("okf_mcp read_concept('decisions/index') returns the file verbatim",
    p.read_text(encoding="utf-8") == shaped)
ids = [c[0] for c in okf_mcp.concepts(ROOT / ".okf")]
say("okf_mcp concepts() walk skips index.md", not any(i.endswith("index") for i in ids), f"{len(ids)} concepts")
print("[INFO] okf_mcp RESERVED:", okf_mcp.RESERVED)

INDEX.write_bytes(before)
print("RESULT:", "risk does not hold" if ok else "risk holds")
sys.exit(0 if ok else 1)
