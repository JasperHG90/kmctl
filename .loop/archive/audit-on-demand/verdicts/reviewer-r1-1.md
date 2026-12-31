---
type: verdict
title: 'Verdict: audit-on-demand reviewer round 1'
description: 'reviewer verdict for round 1 of audit-on-demand: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-27T19:47:23+00:00'
slug: audit-on-demand
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks. A dispatch resolves the pull request in the previous job, refuses a closed, merged, draft, fork or stale one with exit 2 before it fetches anything, and writes pr, base and head to `$GITHUB_OUTPUT`. The audit job cannot skip, and publish cannot run after a failed previous job. The wiring is right in this repository's workflow, the starter and the action. I found nothing that would ship a defect. Four non-blocking findings: two doc gaps, one hardening and one weak row test.

## Checked

- Fingerprint: `loopctl gate fingerprint` gives 4c9c3732, which matches the green stamp the briefing names; `loopctl gate verify` allows the tree. As briefed, I did not rerun the whole stamp. I ran the eval-row tests for r1 to r8 and r11, plus the related action and workflow tests: 23 passed.
- Composite outputs: a composite step with `id: fetch` that writes `$GITHUB_OUTPUT` (here from the `uv run` child process, which inherits the variable) surfaces through `outputs.<name>.value: ${{ steps.fetch.outputs.<name> }}`. That is supported. The starter's `id: kmctl` on the `uses:` step plus job outputs `steps.kmctl.outputs.*` wire correctly, and so does the how-to example. This repository's workflow uses `steps.fetch.outputs.*` on its own run step.
- Dispatch semantics: on `workflow_dispatch`, GITHUB_SHA is the last commit of GITHUB_REF, so with `--ref BRANCH` it is the branch head, and resolve compares it with headRefOid. actions/checkout with no ref checks out that SHA. With fetch-depth 0 it fetches every branch, so `origin/BASE` exists. If someone pushes between dispatch and resolve, headRefOid moves and resolve refuses, so the checkout always matches the resolved head.
- Audit on a dispatch: the event check requires BASE_INPUT. The download of previous-report works inside the same run. The agent step uses `inputs.base || github.base_ref` and `inputs.head || ...head.sha`; an empty head becomes `--head ""`, which `run` treats as HEAD (agent.py:949).
- Publish with an empty pr: `needs: [previous, audit]` with `!cancelled() && needs.previous.result == 'success'` in both workflows, so a failed previous job never reaches publish. The action's publish step also refuses an empty PR_NUMBER.
- Gate step: run in bash by both refusal tests for success, failure, skipped and cancelled. The how-to's one-liner `'[ "$RESULT" = success ] || { ...; exit 1; }'` is valid YAML and bash.
- Eval rows. r1 asserts the exact `$GITHUB_OUTPUT` text. r2 is parametrized over closed, merged, draft, fork and stale, and asserts exit 2, the reason, empty output and only `pr view` calls. r3 covers a dispatch with and without base. r4 runs the step with dispatch values. r5 checks the outputs map, PR_NUMBER and --resolve only on a dispatch, and parses it with the real parser. r7 substitutes the `needs.previous.outputs.*` expressions and parses, so a miswired expression fails. r11 covers the gates, the if conditions and the key check. r8 is weaker (f4). r9 is a grep row; I read the pages and they say what the row asks.
- Consistency: ADR 0061 is a draft and matches the code. ADR 0060's Correction links it. The how-to example matches the action's inputs and outputs. The starter how-to matches the template.

## Findings

- f1 (docs, non-blocking): add `pr`, `base` and `head` rows to the how-to's input tables, matching action.yml's descriptions.
- f2 (docs, non-blocking): update the three stale action.yml comments named in the claim so they cover the dispatch path.
- f3 (hardening, non-blocking): add `type: number` to the `pr` input, or pass it through `env:`, in `.github/workflows/knowledge-audit.yml`.
- f4 (test-strength, non-blocking): make `test_pr_audit_runs_on_dispatch` also assert the audit step's `base`/`head` and publish's `pr`, so row r8 covers the wiring it claims.

## Notes

- Plan O1 and eval row r2 say "exits 1"; the code, its `--help` and the test use exit 2, which is how agent.py reports every UsageError. The row's fails_when does not depend on the number and a nonzero exit fails the step either way, so I did not raise a finding. The operator may want the row text corrected.
- The how-to still says "so that push costs nothing" (section 5, first paragraph), a leftover of the push trigger.
- A dispatched run reads the workflow file from the pull request's branch, so the branch can rewrite the audit job and make the required check pass. That was already true under `pull_request`. Code review of workflow changes is the guard.
