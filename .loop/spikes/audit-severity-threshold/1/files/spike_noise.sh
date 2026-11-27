#!/usr/bin/env bash
# How many findings would a pull request comment hold at min_severity low?
# Downloads the agent-report artifact of every successful "knowledge audit"
# pull_request run in JasperHG90/kmctl and counts findings by severity.
# Exit 0 when no run would post more than 10 findings at low or above.
set -euo pipefail
T=$(mktemp -d)
max=0
runs=$(gh run list -R JasperHG90/kmctl --workflow "knowledge audit" --event pull_request --status success --limit 50 --json databaseId -q '.[].databaseId')
for id in $runs; do
  if gh run download "$id" -R JasperHG90/kmctl -n agent-report -D "$T/$id" >/dev/null 2>&1 && [ -f "$T/$id/report.json" ]; then
    line=$(python3 - "$T/$id/report.json" <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
c = {s: sum(f["severity"] == s for f in r["findings"]) for s in ("high", "medium", "low", "info")}
low = c["high"] + c["medium"] + c["low"]
print(low, " ".join(f"{k}={v}" for k, v in c.items()), f"checked={len(r['checked'])}")
PY
)
    n=${line%% *}
    echo "run $id: at-low=$line"
    [ "$n" -gt "$max" ] && max=$n
  else
    echo "run $id: no report"
  fi
done
echo "most findings one comment would hold at low: $max"
[ "$max" -le 10 ]
