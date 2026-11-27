#!/usr/bin/env bash
# Would a comment that shows only the first sentence of each field stay short?
# Downloads the agent-report artifact of every successful "knowledge audit"
# pull_request run in JasperHG90/kmctl and renders, for each, the part above
# the <details> block: a counts line, the summary's first sentence, one
# bullet per finding (mark, title, short claim, first sentence of summary;
# the fix goes into <details>) and a holds line with short page names. Prints its size per run.
# Exit 0 when every run's visible part is under 3,000 bytes.
set -euo pipefail
T=$(mktemp -d)
for id in $(gh run list -R JasperHG90/kmctl --workflow "knowledge audit" --event pull_request --status success --limit 50 --json databaseId -q '.[].databaseId' | sort -u); do
  gh run download "$id" -R JasperHG90/kmctl -n agent-report -D "$T/$id" >/dev/null 2>&1 || true
done
python3 - "$T" <<'PY'
import json, pathlib, re, sys
END = re.compile(r"(?<=[.!?])\s+(?=[A-Z`(\[])")
def first(text):
    return END.split(text.strip())[0]
def short(p):
    p = p.split(" ")[0]; path, _, line = p.partition(":")
    name = path.rsplit("/", 1)[-1].removesuffix(".md")
    m = re.match(r"(\d{4})-", name)
    s = f"ADR {m.group(1)}" if "/decisions/" in path and m else name
    return s + (f":{line}" if line else "")
worst = 0
for path in sorted(pathlib.Path(sys.argv[1]).glob("*/report.json")):
    r = json.loads(path.read_text())
    flagged = {f["path"] for f in r["findings"]}
    lines = [f"**{len(flagged)} of {len(r['checked'])} pages need a look** · counts", "", first(r["summary"]), ""]
    for f in r["findings"]:
        lines.append(f"- X **{f['title']}** ({short(f['claim'])}): {first(f['summary'])}")
    holds = [short(c["subject"]) for c in r["checked"] if c["subject"].split(" ")[0] not in flagged]
    lines += ["", "Still hold: " + ", ".join(holds) + ". Confirm with `kmctl verify ...`."]
    size = len("\n".join(lines).encode())
    worst = max(worst, size)
    print(f"run {path.parent.name}: findings {len(r['findings'])}, visible {size} bytes (report.md today: {len((path.parent / 'report.md').read_bytes())})")
print(f"largest visible part: {worst} bytes")
sys.exit(0 if worst < 3000 else 1)
PY
