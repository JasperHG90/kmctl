#!/usr/bin/env bash
# Does a ruleset that requires {context: audit-spike, integration_id: 15368}
# accept a commit status a workflow_dispatch run posts with its GITHUB_TOKEN?
# Creates a throwaway base branch spike/gate-base from main, a temporary
# ruleset on it that requires audit-spike from the GitHub Actions app, a head
# branch spike/gate-head whose knowledge-audit.yml is a one-job dispatch-only
# workflow (statuses: write, no secret, no model) posting audit-spike on its
# commit, and a draft pull request head -> base. Reads the pull request's
# mergeStateStatus before the status and after the dispatched run posts it.
# Deletes the ruleset, the pull request and both branches after.
# Exit 0 when the state is BLOCKED before and not BLOCKED after.
set -euo pipefail
R=JasperHG90/kmctl
BASE=spike/gate-base
HEAD=spike/gate-head
W=$(mktemp -d)
pr=""; rs=""
cleanup() {
  [ -n "$rs" ] && gh api -X DELETE "repos/$R/rulesets/$rs" >/dev/null 2>&1 || true
  [ -n "$pr" ] && gh pr close "$pr" -R "$R" >/dev/null 2>&1 || true
  git push -q origin --delete "$HEAD" "$BASE" >/dev/null 2>&1 || true
  git worktree remove --force "$W/wt" >/dev/null 2>&1 || true
  git branch -D -q "$HEAD" >/dev/null 2>&1 || true
}
trap cleanup EXIT
git fetch -q origin main
git push -q origin FETCH_HEAD:refs/heads/$BASE
rs=$(gh api -X POST "repos/$R/rulesets" --input - -q .id <<JSON
{"name": "spike-gate", "target": "branch", "enforcement": "active",
 "conditions": {"ref_name": {"include": ["refs/heads/$BASE"], "exclude": []}},
 "rules": [{"type": "required_status_checks", "parameters": {
   "strict_required_status_checks_policy": false,
   "required_status_checks": [{"context": "audit-spike", "integration_id": 15368}]}}]}
JSON
)
git worktree add -q -b "$HEAD" "$W/wt" FETCH_HEAD
cat > "$W/wt/.github/workflows/knowledge-audit.yml" <<'Y'
name: knowledge audit
on:
  workflow_dispatch:
permissions:
  contents: read
  statuses: write
jobs:
  post:
    runs-on: ubuntu-latest
    steps:
      - env:
          GH_TOKEN: ${{ github.token }}
        run: >-
          gh api -X POST "repos/${{ github.repository }}/statuses/${{ github.sha }}"
          -f state=success -f context=audit-spike -f description=spike
Y
git -C "$W/wt" -c user.name=spike -c user.email=spike@example.invalid commit -qam "spike: required status gate" --no-verify
git -C "$W/wt" push -q origin "$HEAD"
pr=$(gh pr create -R "$R" --draft --base "$BASE" --head "$HEAD" --title "spike: required status gate (closes itself)" --body "Throwaway pull request for a loop spike; closed and deleted by the script." | sed 's#.*/##')
gh pr ready "$pr" -R "$R" >/dev/null
state() { gh pr view "$pr" -R "$R" --json mergeStateStatus -q .mergeStateStatus; }
before=UNKNOWN
for _ in $(seq 1 12); do before=$(state); [ "$before" != UNKNOWN ] && break; sleep 5; done
gh workflow run knowledge-audit.yml -R "$R" --ref "$HEAD"
id=""
for _ in $(seq 1 30); do
  id=$(gh run list -R "$R" --workflow knowledge-audit.yml --branch "$HEAD" --event workflow_dispatch --limit 1 --json databaseId -q '.[0].databaseId // empty')
  [ -n "$id" ] && break; sleep 5
done
gh run watch "$id" -R "$R" --exit-status >/dev/null 2>&1 || true
after=UNKNOWN
for _ in $(seq 1 12); do after=$(state); [ "$after" != UNKNOWN ] && [ "$after" != BLOCKED ] && break; sleep 5; done
echo "ruleset $rs requires audit-spike (integration 15368) on $BASE; pull request #$pr: before the status $before, after dispatched run $id posted it $after"
[ "$before" = BLOCKED ] && [ "$after" != BLOCKED ]
