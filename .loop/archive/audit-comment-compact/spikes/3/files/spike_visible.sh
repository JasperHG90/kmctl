#!/usr/bin/env bash
# Would a comment that shows only the first sentence of each field stay short?
# Downloads the agent-report artifact of every successful "knowledge audit"
# pull_request run in JasperHG90/kmctl and renders, for each, the part above
# the <details> block: a counts line, the summary's first two sentences, one
# bullet per finding (mark, title, claim, first sentence of summary, first
# sentence of fix) and a holds line. Prints its size per run.
# Exit 0 when every run's visible part is under 3,000 bytes.
set -euo pipefail
T=$(mktemp -d)
for id in $(gh run list -R JasperHG90/kmctl --workflow "knowledge audit" --event pull_request --status success --limit 50 --json databaseId -q '.[].databaseId' | sort -u); do
  gh run download "$id" -R JasperHG90/kmctl -n agent-report -D "$T/$id" >/dev/null 2>&1 || true
done
python3 - "$T" <<'PY'
import json, pathlib, re, sys
END = re.compile(r"(?<=[.!?])\s+(?=[A-Z`(\[])")
def first(text, n=1):
    return " ".join(END.split(text.strip())[:n])
worst = 0
for path in sorted(pathlib.Path(sys.argv[1]).glob("*/report.json")):
    r = json.loads(path.read_text())
    flagged = {f["path"] for f in r["findings"]}
    lines = [f"{len(flagged)} of {len(r['checked'])} pages need a look", "", first(r["summary"], 2), ""]
    for f in r["findings"]:
        lines.append(f"- X **{f['title']}** (`{f['claim']}`): {first(f['summary'])} Fix: {first(f['fix'])}")
    holds = [c["subject"].split(" ")[0] for c in r["checked"] if c["subject"].split(" ")[0] not in flagged]
    lines += ["", "Still hold: " + ", ".join(f"`{h}`" for h in holds)]
    size = len("\n".join(lines).encode())
    worst = max(worst, size)
    print(f"run {path.parent.name}: findings {len(r['findings'])}, visible {size} bytes (report.md today: {len((path.parent / 'report.md').read_bytes())})")
print(f"largest visible part: {worst} bytes")
sys.exit(0 if worst < 3000 else 1)
PY
