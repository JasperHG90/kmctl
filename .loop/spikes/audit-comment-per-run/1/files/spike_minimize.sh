#!/usr/bin/env bash
# Can a workflow's GITHUB_TOKEN with only pull-requests: write hide an issue
# comment on a pull request as outdated with GraphQL minimizeComment? Pushes
# a throwaway branch spike/minimize whose knowledge-audit.yml is a one-job
# dispatch-only workflow (pull-requests: write, no secret, no model), opens a
# draft pull request from it, dispatches the workflow with the pull request
# number; the job posts a comment with gh, then minimizes it with reason
# OUTDATED. Reads the comment's isMinimized and minimizedReason back, then
# closes the pull request and deletes the branch.
# Exit 0 when the comment is minimized as outdated.
set -euo pipefail
R=JasperHG90/kmctl
B=spike/minimize
W=$(mktemp -d)
pr=""
cleanup() {
  [ -n "$pr" ] && gh pr close "$pr" -R "$R" >/dev/null 2>&1 || true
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
    inputs:
      pr:
        required: true
permissions:
  contents: read
  pull-requests: write
jobs:
  post:
    runs-on: ubuntu-latest
    steps:
      - env:
          GH_TOKEN: ${{ github.token }}
          GH_REPO: ${{ github.repository }}
          PR: ${{ inputs.pr }}
        run: |
          id=$(gh api "repos/$GH_REPO/issues/$PR/comments" -f body="spike comment to hide" -q .node_id)
          gh api graphql -f query='mutation($id: ID!) { minimizeComment(input: {subjectId: $id, classifier: OUTDATED}) { minimizedComment { isMinimized } } }' -f id="$id"
Y
git -C "$W/wt" -c user.name=spike -c user.email=spike@example.invalid commit -qam "spike: minimize a comment" --no-verify
git -C "$W/wt" push -q origin "$B"
pr=$(gh pr create -R "$R" --draft --base main --head "$B" --title "spike: minimize comment (closes itself)" --body "Throwaway pull request for a loop spike; closed and deleted by the script." | sed 's#.*/##')
gh workflow run knowledge-audit.yml -R "$R" --ref "$B" -f pr="$pr"
id=""
for _ in $(seq 1 30); do
  id=$(gh run list -R "$R" --workflow knowledge-audit.yml --branch "$B" --event workflow_dispatch --limit 1 --json databaseId -q '.[0].databaseId // empty')
  [ -n "$id" ] && break; sleep 5
done
gh run watch "$id" -R "$R" --exit-status >/dev/null 2>&1 || true
got=$(gh api graphql -f query="{repository(owner:\"JasperHG90\",name:\"kmctl\"){pullRequest(number:$pr){comments(first:5){nodes{body isMinimized minimizedReason author{login}}}}}}" \
  -q '.data.repository.pullRequest.comments.nodes[] | "\(.author.login) minimized=\(.isMinimized) reason=\(.minimizedReason)"')
echo "run $id on pull request #$pr: ${got:-no comment}"
[[ "$got" == *"minimized=true reason=outdated"* ]]
