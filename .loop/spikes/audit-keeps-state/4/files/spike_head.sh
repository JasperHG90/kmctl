#!/usr/bin/env bash
# On a pull_request run, is the previous run's pull request head commit in the
# full-history checkout, so a report that records the head (not the merge
# commit GitHub builds per run) can be diffed against on the next run?
# Takes the two newest successful "knowledge audit" pull_request runs on
# pr-reread-only, reads the newer run's checkout log for the refspecs it
# fetched, and checks that the older run's head commit is an ancestor of the
# newer run's head on GitHub (so a fetch of the branch brings it).
# Exit 0 when the checkout fetched refs/heads/* and the older head is an
# ancestor of the newer.
set -euo pipefail
R=JasperHG90/kmctl
mapfile -t runs < <(gh run list -R "$R" --workflow "knowledge audit" --branch pr-reread-only --event pull_request --status success --limit 2 --json databaseId,headSha -q '.[] | "\(.databaseId) \(.headSha)"')
read -r new_id new_sha <<<"${runs[0]}"
read -r old_id old_sha <<<"${runs[1]}"
echo "newer run $new_id at head $new_sha; older run $old_id at head $old_sha"
log=$(gh run view "$new_id" -R "$R" --log 2>/dev/null | grep -E "git .*fetch" | head -3 || true)
echo "newer run's fetch: $log"
heads=0; [[ "$log" == *"refs/heads/*"* ]] && heads=1
status=$(gh api "repos/$R/compare/$old_sha...$new_sha" -q .status)
echo "older head relative to newer head: $status"
[ "$heads" = 1 ] && { [ "$status" = ahead ] || [ "$status" = identical ]; }
