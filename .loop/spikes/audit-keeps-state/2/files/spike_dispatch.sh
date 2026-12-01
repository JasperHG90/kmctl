#!/usr/bin/env bash
# Does a workflow_dispatch run's check show on the commit it ran at, the way
# a pull request's required check needs, and is the dispatched workflow on the
# default branch? Takes the newest workflow_dispatch run of any workflow in
# JasperHG90/kmctl, lists the check runs on its head commit, and looks for one
# from that run's check suite. Also checks that knowledge-audit.yml exists on
# the default branch, which dispatching it by name needs.
# Exit 0 when the check shows on the commit and the file is on main.
set -euo pipefail
R=JasperHG90/kmctl
read -r id sha suite name < <(gh api "repos/$R/actions/runs?event=workflow_dispatch&per_page=1" \
  -q '.workflow_runs[0] | "\(.id) \(.head_sha) \(.check_suite_id) \(.name)"')
echo "newest workflow_dispatch run: $id ($name) at $sha, check suite $suite"
n=$(gh api "repos/$R/commits/$sha/check-runs?per_page=100" \
  -q "[.check_runs[] | select(.check_suite.id == $suite)] | length")
echo "check runs from that run on commit $sha: $n"
gh api "repos/$R/contents/.github/workflows/knowledge-audit.yml?ref=main" -q .path >/dev/null \
  && echo "knowledge-audit.yml is on main" || { echo "knowledge-audit.yml is not on main"; exit 1; }
[ "$n" -gt 0 ]
