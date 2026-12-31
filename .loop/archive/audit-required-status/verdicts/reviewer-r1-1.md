---
type: verdict
title: 'Verdict: audit-required-status reviewer round 1'
description: 'reviewer verdict for round 1 of audit-required-status: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-28T09:55:35+00:00'
slug: audit-required-status
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks, and I found no path that lets an unaudited pull request show `audit` as success. The pending workflow posts on `pull_request.head.sha`, not on the merge commit, and only for a pull request from this repository. Its job is `mark`, named "mark the knowledge audit pending", never `audit`. Publish settles success only when `needs.audit.result == success`, and every other result (failure, skipped, cancelled) gives failure. A refused or cancelled dispatch skips publish, so the status stays pending. I found one non-blocking finding: the workflow header comments still tell the reader to require the check run.

## Checked

- Diff `main...HEAD` (c89fec1d). I read all the changed workflow, action, agent, starter and copier hunks, plus the whole knowledge-audit.yml, the starter audit template and action.yml's runs section.
- Settle under `always()`: in knowledge-audit.yml it runs after a failed publish step. If checkout or setup-uv fails first, uv is missing and the step fails, so pending stays. That fails safe. Publish's `if: !cancelled() && needs.previous.result == 'success'` means a refused dispatch (previous fails) or a cancelled run never reaches settle, so pending stays, as the plan says.
- Skipped audit: the audit job is `if: !cancelled()`. A skip only happens on cancel, and then publish is skipped too. If an audit result other than success did reach settle, it gives failure. The test covers cancelled and skipped.
- Settled head: `needs.previous.outputs.head`, which `previous --resolve github.sha` only outputs when the pull request's head equals the run's commit. So success lands on the commit that was audited. A push during the run gets its own pending.
- Composite `if: always() && inputs.mode == 'publish' && inputs.audit_result != '' && inputs.head != ''`: the expression is valid, and status functions work in composite steps. Pending and settle both set GH_REPO, so gh fills in `{owner}/{repo}` without a checkout (the starter's pending workflow has none). The `[ ... ] && state=success` line under `bash -e` is not the last command, so a false test does not end the step. The failure-case tests run it with `-eo pipefail`.
- Same-repository writers could edit either workflow on their branch and post success. That was already true of the check-run design, and the integration-15368 ruleset entry accepts any Actions token. Not a regression.
- `ready_for_review` and `reopened` post pending again on an already audited head. That blocks, never unblocks, and the plan lists those event types.
- Eval rows: r1/r2 (tests/test_agent.py) check the gh call path, the four fields and that an unknown state is refused with no call. r3 runs the step's script against a fake gh and checks the permissions, no checkout, no secrets, the guard, the job name, the head SHA and the URL. r4 parses the settle args with the real parser for success, failure and cancelled. r5 runs both composite steps and parses them, including skipped giving failure. r6 renders the starter with pr_audit on and off and checks the pin, permissions, guard and job name. r7: the grep targets are present, and the last Correction in ADR 0061 says commit status. Each test fails when its row's behavior breaks.
- The changed test_every_action_is_pinned_by_commit_sha regex `\s*-?\s*uses:` still matches every `uses:` key (both `- uses:` and an indented `uses:`). It only stops `statuses:` from matching.
- The docs' YAML example parses (yaml.safe_load), and its run line folds into one valid gh call. It uses gh api directly, so it adds no pinned kmctl line.
- Gates: I did not rerun the full stamp, as the briefing asked. I ran the targeted tests myself: `uv run pytest -q tests/test_agent.py tests/scripts/test_workflows.py packages/kmctl/tests/test_action.py packages/kmctl/tests/test_starter.py -k "status or pending or pinned or knowledge_audit or pr_audit"`, 34 passed. The stamp the briefing reports is green at c1a33f45.
- No checklist lines were printed for this round.

## Findings

- f1 (docs, non-blocking): `.github/workflows/knowledge-audit.yml` lines 5-11 and the same header in `starter/.github/workflows/{% if pr_audit %}knowledge-audit.yml{% endif %}.jinja` say "so its check lands on the pull request's head" and "Mark the audit check required: a refusal fails it". Under this change the required check is the `audit` commit status, a refusal leaves it pending, and the check run does not count. The starter copy ships in users' repositories. Change both headers to say that the pending workflow and publish set the required `audit` status, and that a refusal leaves it pending. The how-to's "Start it on the pull request's branch, so its check lands on the pull request's head commit" (around line 472) needs the same fix. The audit job's "Never skipped ... which a required check would count as passing" comment no longer carries the design, because settle maps skipped to failure. Reword it or leave it.

## Notes

The how-to's main copyable workflow (publish job around line 455) still shows publish without `statuses: write`, `head` or `audit_result`. The prose after it says to add them. A reader who copies only the block gets a status that stays pending. That fails safe, but adding the two `with:` keys and the permission to the block would add no new pin line.
