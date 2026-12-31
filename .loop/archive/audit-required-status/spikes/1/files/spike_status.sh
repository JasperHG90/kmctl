#!/usr/bin/env bash
# Does a commit status that a workflow_dispatch run posts with its own
# GITHUB_TOKEN show in a pull request's checks, attributed to the GitHub
# Actions app (integration 15368, the id main's ruleset names for its required
# checks)? Pushes a throwaway branch spike/status-check whose knowledge-audit.yml
# is a one-job dispatch-only workflow (statuses: write, no secrets, no model)
# that posts the status "audit-spike" on the commit it ran at, dispatches it,
# opens a draft pull request from the branch, and reads the status rollup the
# pull request sees. Closes the pull request and deletes the branch after.
# Exit 0 when the pull request's rollup holds "audit-spike" as success, created
# by the github-actions app.
set -euo pipefail
R=JasperHG90/kmctl
B=spike/status-check
W=$(mktemp -d)
pr=""
cleanup() {
  [ -n "$pr" ] && gh pr close "$pr" -R "$R" --delete-branch >/dev/null 2>&1 || true
  git push -q origin --delete "$B" >/dev/null 2>&1 || true
  git worktree remove --force "$W/wt" >/dev/null 2>&1 || true
  git branch -D -q "$B" >/dev/null 2>&1 || true
}
trap cleanup EXIT
git fetch -q origin main
git worktree add -q -b "$B" "$W/wt" FETCH_HEAD
cat > "$W/wt/.github/workflows/knowledge-audit.yml" <<'Y'
name: knowledge audit
on:
  workflow_dispatch:
permissions:
  contents: read
  statuses: write
jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - env:
          GH_TOKEN: ${{ github.token }}
        run: >-
          gh api -X POST "repos/${{ github.repository }}/statuses/${{ github.sha }}"
          -f state=success -f context=audit-spike -f description="spike"
          -f target_url="${{ github.server_url }}/${{ github.repository }}/actions/workflows/knowledge-audit.yml"
Y
git -C "$W/wt" -c user.name=spike -c user.email=spike@example.invalid commit -qam "spike: post a commit status from a dispatch" --no-verify
sha=$(git -C "$W/wt" rev-parse HEAD)
git -C "$W/wt" push -q origin "$B"
gh workflow run knowledge-audit.yml -R "$R" --ref "$B"
id=""
for _ in $(seq 1 30); do
  id=$(gh run list -R "$R" --workflow knowledge-audit.yml --branch "$B" --event workflow_dispatch --limit 1 --json databaseId -q '.[0].databaseId // empty')
  [ -n "$id" ] && break; sleep 5
done
[ -n "$id" ] || { echo "no dispatched run appeared"; exit 1; }
gh run watch "$id" -R "$R" --exit-status >/dev/null 2>&1 || true
pr=$(gh pr create -R "$R" --draft --base main --head "$B" --title "spike: status check (closes itself)" --body "Throwaway pull request for a loop spike; closed and deleted by the script." | sed 's#.*/##')
sleep 5
rollup=$(gh api graphql -f query="{repository(owner:\"JasperHG90\",name:\"kmctl\"){pullRequest(number:$pr){commits(last:1){nodes{commit{statusCheckRollup{contexts(first:30){nodes{__typename ... on StatusContext{context state creator{login}}}}}}}}}}}" \
  -q '.data.repository.pullRequest.commits.nodes[0].commit.statusCheckRollup.contexts.nodes[] | select(.__typename=="StatusContext") | "\(.context) \(.state) \(.creator.login)"')
app=$(gh api "repos/$R/commits/$sha/statuses" -q '[.[] | select(.context=="audit-spike")][0].creator.login')
echo "dispatched run $id at $sha; pull request #$pr rollup statuses: ${rollup:-none}; status creator: $app"
[[ "$rollup" == *"audit-spike SUCCESS github-actions"* ]]
