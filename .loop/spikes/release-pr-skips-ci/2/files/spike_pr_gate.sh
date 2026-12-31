#!/usr/bin/env bash
# Does a ruleset that requires {context: pr-spike, integration_id: 15368}
# accept a commit status that a pull_request-event run posts with its
# GITHUB_TOKEN, when a person pushes the commit? Mirrors
# spike:audit-required-status/2 with the event changed. Creates a throwaway
# base branch spike/prgate-base from main, a temporary ruleset on it that
# requires pr-spike from the GitHub Actions app, and a head branch
# spike/prgate-head whose only pull_request workflow is a one-job workflow
# (statuses: write, no secret, no model) posting pr-spike on the pull
# request's head commit (ci.yml and the audit workflows are deleted on that
# branch so nothing else runs). Opens a pull request head -> base, which
# starts the workflow, and reads mergeStateStatus once the run is done.
# Deletes the ruleset, the pull request and both branches after.
# Exit 0 when the pull request is not BLOCKED after the run posted success.
set -euo pipefail
R=JasperHG90/kmctl
BASE=spike/prgate-base
HEAD=spike/prgate-head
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
{"name": "spike-prgate", "target": "branch", "enforcement": "active",
 "conditions": {"ref_name": {"include": ["refs/heads/$BASE"], "exclude": []}},
 "rules": [{"type": "required_status_checks", "parameters": {
   "strict_required_status_checks_policy": false,
   "required_status_checks": [{"context": "pr-spike", "integration_id": 15368}]}}]}
JSON
)
git worktree add -q -b "$HEAD" "$W/wt" FETCH_HEAD
git -C "$W/wt" rm -q .github/workflows/ci.yml .github/workflows/knowledge-audit.yml .github/workflows/knowledge-audit-pending.yml
cat > "$W/wt/.github/workflows/pr-spike.yml" <<'Y'
name: pr spike
on:
  pull_request:
    types: [opened, synchronize]
permissions:
  contents: read
  statuses: write
jobs:
  post:
    runs-on: ubuntu-latest
    steps:
      - env:
          GH_TOKEN: ${{ github.token }}
          SHA: ${{ github.event.pull_request.head.sha }}
        run: >-
          gh api -X POST "repos/${{ github.repository }}/statuses/$SHA"
          -f state=success -f context=pr-spike -f description=spike
Y
git -C "$W/wt" add .github/workflows/pr-spike.yml
git -C "$W/wt" -c user.name=spike -c user.email=spike@example.invalid commit -qm "spike: pull_request status gate" --no-verify
git -C "$W/wt" push -q origin "$HEAD"
head_sha=$(git -C "$W/wt" rev-parse HEAD)
pr=$(gh pr create -R "$R" --base "$BASE" --head "$HEAD" --title "spike: pull_request status gate (closes itself)" --body "Throwaway pull request for a loop spike; closed and deleted by the script." | sed 's#.*/##')
state() { gh pr view "$pr" -R "$R" --json mergeStateStatus -q .mergeStateStatus; }
id=""
for _ in $(seq 1 30); do
  id=$(gh run list -R "$R" --workflow pr-spike.yml --branch "$HEAD" --limit 1 --json databaseId -q '.[0].databaseId // empty' 2>/dev/null || true)
  [ -n "$id" ] && break; sleep 5
done
[ -n "$id" ] || { echo "no pull_request run started"; exit 1; }
event=$(gh run view "$id" -R "$R" --json event -q .event)
gh run watch "$id" -R "$R" --exit-status >/dev/null 2>&1 || true
st=$(gh api "repos/$R/commits/$head_sha/statuses" --jq '[.[]|select(.context=="pr-spike")][0]|"\(.state) by \(.creator.login)"')
after=UNKNOWN
for _ in $(seq 1 12); do after=$(state); [ "$after" != UNKNOWN ] && [ "$after" != BLOCKED ] && break; sleep 5; done
echo "ruleset $rs requires pr-spike (integration 15368) on $BASE; pull request #$pr; run $id (event $event) posted: $st; mergeStateStatus after: $after"
[ "$event" = pull_request ] && [ "${st%% *}" = success ] && [ "$after" != BLOCKED ]
