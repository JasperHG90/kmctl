#!/usr/bin/env bash
# Does a workflow_dispatch run started with --ref on a branch leave its check on
# that branch's head commit, which is the commit a pull request's required
# check reads? Pushes a throwaway branch, spike/dispatch-check, whose
# knowledge-audit.yml is a one-job dispatch-only workflow that calls no model
# and holds no secret, dispatches it with --ref, waits for the run, lists the
# check runs on the branch's head commit, then deletes the branch.
# Exit 0 when the run's "audit" check is on the branch's head commit.
set -euo pipefail
R=JasperHG90/kmctl
B=spike/dispatch-check
W=$(mktemp -d)
cleanup() { git push -q origin --delete "$B" >/dev/null 2>&1 || true; git worktree remove --force "$W/wt" >/dev/null 2>&1 || true; git branch -D -q "$B" >/dev/null 2>&1 || true; }
trap cleanup EXIT
git fetch -q origin pr-reread-only
git worktree add -q -b "$B" "$W/wt" FETCH_HEAD
cat > "$W/wt/.github/workflows/knowledge-audit.yml" <<'Y'
name: knowledge audit
on:
  workflow_dispatch:
    inputs:
      pr:
        description: The pull request to audit.
        required: true
permissions:
  contents: read
jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - run: echo "spike for pull request ${{ inputs.pr }} at $GITHUB_SHA"
Y
git -C "$W/wt" -c user.name=spike -c user.email=spike@example.invalid commit -qam "spike: dispatch-only workflow" --no-verify
sha=$(git -C "$W/wt" rev-parse HEAD)
git -C "$W/wt" push -q origin "$B"
gh workflow run knowledge-audit.yml -R "$R" --ref "$B" -f pr=0
id=""
for _ in $(seq 1 30); do
  id=$(gh run list -R "$R" --workflow knowledge-audit.yml --branch "$B" --event workflow_dispatch --limit 1 --json databaseId -q '.[0].databaseId // empty')
  [ -n "$id" ] && break; sleep 5
done
[ -n "$id" ] || { echo "no dispatched run appeared"; exit 1; }
gh run watch "$id" -R "$R" --exit-status >/dev/null 2>&1 || true
run_sha=$(gh api "repos/$R/actions/runs/$id" -q .head_sha)
names=$(gh api "repos/$R/commits/$sha/check-runs" -q '[.check_runs[].name] | join(",")')
echo "branch head $sha; dispatched run $id ran at $run_sha; check runs on the branch head: $names"
[ "$run_sha" = "$sha" ] && [[ ",$names," == *",audit,"* ]]
