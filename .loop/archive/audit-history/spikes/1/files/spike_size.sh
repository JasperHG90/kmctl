#!/usr/bin/env bash
# How large would a pull request's full report history be, and its digest?
# Downloads the agent-report of every successful "knowledge audit" run on
# pr-reread-only (pull request #83) and prints each report.json's size, the
# total, and the lines a digest (one line per finding plus one per run) would
# take. Exit 0 when 100 runs at the largest size stay under 10 MB.
set -euo pipefail
T=$(mktemp -d)
for id in $(gh run list -R JasperHG90/kmctl --workflow "knowledge audit" --branch pr-reread-only --status success --limit 50 --json databaseId -q '.[].databaseId'); do
  gh run download "$id" -R JasperHG90/kmctl -n agent-report -D "$T/$id" >/dev/null 2>&1 || true
done
python3 - "$T" <<'PY'
import json, pathlib, sys
sizes, lines = [], 0
for p in sorted(pathlib.Path(sys.argv[1]).glob("*/report.json")):
    sizes.append(p.stat().st_size)
    lines += 1 + len(json.loads(p.read_text())["findings"])
print(f"reports: {len(sizes)}; bytes each: {sizes}; total: {sum(sizes)}; largest: {max(sizes)}")
print(f"digest lines for all of them: {lines}")
print(f"100 runs at the largest: {100 * max(sizes)} bytes")
sys.exit(0 if 100 * max(sizes) < 10_000_000 else 1)
PY
