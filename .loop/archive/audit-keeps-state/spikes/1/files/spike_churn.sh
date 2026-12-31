#!/usr/bin/env bash
# How much does the reread churn between runs on one pull request?
# Downloads the agent-report of every successful "knowledge audit"
# pull_request run on the branch pr-reread-only (pull request #83), in run
# order, and for each run after the first counts its findings on pages the
# run before it had already reported as holding or flagged, and how many of
# the earlier run's findings it no longer reports. Exit 0 when at least one
# run reported a finding on a page the previous run had checked and passed,
# which a run that knew its previous report would not raise without a change.
set -euo pipefail
T=$(mktemp -d)
ids=$(gh run list -R JasperHG90/kmctl --workflow "knowledge audit" --branch pr-reread-only --event pull_request --status success --limit 50 --json databaseId,createdAt -q 'sort_by(.createdAt)|.[].databaseId')
for id in $ids; do
  gh run download "$id" -R JasperHG90/kmctl -n agent-report -D "$T/$id" >/dev/null 2>&1 || true
done
python3 - "$T" $ids <<'PY'
import json, pathlib, sys
root = pathlib.Path(sys.argv[1])
reports = []
for rid in sys.argv[2:]:
    p = root / rid / "report.json"
    if p.exists():
        reports.append((rid, json.loads(p.read_text())))
def page(s):
    return s.strip().split()[0].strip("`").split(":")[0]
churn = 0
for (pid, prev), (rid, cur) in zip(reports, reports[1:]):
    prev_flag = {page(f["path"]) for f in prev["findings"]}
    prev_pass = {page(c["subject"]) for c in prev["checked"]} - prev_flag
    cur_flag = [page(f["path"]) for f in cur["findings"]]
    on_passed = sum(p in prev_pass for p in cur_flag)
    gone = len(prev_flag - set(cur_flag))
    churn += on_passed
    print(f"run {rid} after {pid}: {len(cur['findings'])} findings, {on_passed} on pages the previous run passed, {gone} earlier flagged pages no longer flagged")
print(f"findings raised on pages the previous run had passed: {churn}")
sys.exit(0 if churn > 0 else 1)
PY
