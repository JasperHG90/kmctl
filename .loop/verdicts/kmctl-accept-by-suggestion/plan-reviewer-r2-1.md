---
type: verdict
title: 'Verdict: kmctl-accept-by-suggestion plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of kmctl-accept-by-suggestion: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-30T13:40:35+00:00'
slug: kmctl-accept-by-suggestion
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

Both round 1 findings are resolved. The draft check now fails only on drafts the PR adds, which meets the operator's hard requirement: an edit to a base draft, including a link that `kmctl mv` rewrites, never brings that draft into scope. O1 and O5 test that case. O4's touches now include the explainer and the new record. The one listed risk (where suggestions are posted) is still the operator's call, and the plan already puts it in a separate `suggest` mode. No open risk could break the plan.

## Checked

I re-read the revised plan and checked it against the repo:
- `check_drafts` (`checks.py:688`) walks every record with no base.
- `branch_changes` (`review_due.py:351`) returns only file names from `git diff --name-only base...HEAD`. It does not say whether a file was added.
- `knowledge-ci.sh` unshallows history and fetches `origin/$GITHUB_BASE_REF` only when the ref is missing.
- This repo's `ci.yml` and the starter workflow check out with `fetch-depth: 0`.

A pull_request checkout is GitHub's merge commit, so the split point is the current base. A draft merged to main after the branch was cut is in both base and HEAD, so it is never counted as added.

The Problems, Goals and Outcomes match the prose:
- O1 and O3 are the behaviours that ship alone. O2, O4 and O5 are support.
- O3 needs O2 for the shared accept function, and O4 needs O1 and O3.
- The O3 rule (a base draft gets a suggestion only when its status line is in the diff) is the same in the prose and the outcome.
- The touches cover `__init__.py` for the flag, `action.yml` for both the drafts input and the new mode, and the docs and records.

## Findings

- p1 (resolved): the check is scoped to drafts the branch adds, not files it changes, so a base draft edited by `kmctl mv` passes (O1, O5).
- p2 (resolved): O4's touches list the explainer through `docs/explanation/*.md` and the new record.

## Notes

These are for the builder and are not findings:
- `branch_changes` gives only names. "Added" needs `--diff-filter=A`, or a check that the file is missing at the merge base, so "reuses `branch_changes`" means a new helper beside it.
- A branch that renames a base draft file shows up as an added path and would fail. That is rare, and the PR touched that draft on purpose.
- When `--base` is passed but git cannot compare (base fetch failed, shallow clone), `branch_changes` raises `ValueError`. The check must not fall back to every draft there, or the hard requirement breaks. The plan does not say which way it goes. Pick it at build time and test it.
- If `kmctl-briefing-ci-explainer` lands first and drops the unshallow and base-fetch steps with the review due sections, O1 must add them back.
