#!/usr/bin/env bash
# Read-only. Does a commit status posted by a pull_request-event run's GITHUB_TOKEN
# satisfy main's ruleset? Find merged pull requests whose final head commit got its
# required `audit` success from a knowledge-audit.yml run started by pull_request.
set -euo pipefail
R=JasperHG90/kmctl
echo "ruleset required checks:"
gh api repos/$R/rules/branches/main --jq '.[]|select(.type=="required_status_checks")|.parameters.required_status_checks'
found=0
for row in $(gh api "repos/$R/actions/workflows/knowledge-audit.yml/runs?event=pull_request&status=success&per_page=30" --jq '.workflow_runs[]|"\(.id),\(.head_sha)"'); do
  IFS=, read id sha <<<"$row"
  pr=$(gh api "repos/$R/commits/$sha/pulls" --jq '[.[]|select(.merged_at!=null and .head.sha=="'"$sha"'")][0].number // empty')
  [ -n "$pr" ] || continue
  st=$(gh api "repos/$R/commits/$sha/statuses" --jq '[.[]|select(.context=="audit")][0]|"\(.state) \(.creator.login) \(.target_url)"')
  case "$st" in
    "success github-actions[bot] "*"/runs/$id"*) echo "PR #$pr merged at head $sha; latest audit status: $st (run $id, event pull_request)"; found=$((found+1));;
  esac
  [ "$found" -ge 3 ] && break
done
echo "found=$found"
[ "$found" -ge 1 ]
