#!/usr/bin/env bash
# How long are the live reread reports' text fields, against the planned caps
# (summary 400 characters, a finding's summary 300, its fix 300)?
# Downloads the agent-report artifact of every successful "knowledge audit"
# pull_request run in JasperHG90/kmctl and prints, per field, the longest
# value and how many values are over the cap. Exit 0 when no value is more
# than twice its cap, so meeting a cap never takes more than halving a field.
set -euo pipefail
T=$(mktemp -d)
for id in $(gh run list -R JasperHG90/kmctl --workflow "knowledge audit" --event pull_request --status success --limit 50 --json databaseId -q '.[].databaseId' | sort -u); do
  gh run download "$id" -R JasperHG90/kmctl -n agent-report -D "$T/$id" >/dev/null 2>&1 || true
done
python3 - "$T" <<'PY'
import json, pathlib, sys
caps = {"summary": 400, "finding.summary": 300, "finding.fix": 300}
seen = {k: [] for k in caps}
for path in sorted(pathlib.Path(sys.argv[1]).glob("*/report.json")):
    r = json.loads(path.read_text())
    seen["summary"].append(len(r["summary"]))
    for f in r["findings"]:
        seen["finding.summary"].append(len(f["summary"]))
        seen["finding.fix"].append(len(f["fix"]))
    print(f"run {path.parent.name}: summary {len(r['summary'])}, findings {len(r['findings'])}")
worst = 0.0
for k, cap in caps.items():
    v = seen[k]
    over = sum(x > cap for x in v)
    print(f"{k}: n={len(v)} max={max(v)} over cap {cap}: {over}")
    worst = max(worst, max(v) / cap)
print(f"worst ratio to cap: {worst:.2f}")
sys.exit(0 if worst <= 2 else 1)
PY
