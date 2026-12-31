---
type: verdict
title: 'Verdict: audit-on-demand reviewer round 2'
description: 'reviewer verdict for round 2 of audit-on-demand: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-27T19:59:09+00:00'
slug: audit-on-demand
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

Round 2 fixes f1, f2 and f4, and the fixes break nothing they touch. f3 is still open as non-blocking hardening, which the coordinator will raise with the operator. Hardening alone does not hold the ticket, so the verdict is pass.

## Checked

- `loopctl gate fingerprint` gives 7cbf02d3, which matches the green stamp the coordinator named.
- I read `git diff a5c8efef HEAD`, which touches three files: action.yml (comments only), the how-to and test_starter.py. The workflow file is as it was in a5c8efef.
- I reran `test_pr_audit_runs_on_dispatch` and `packages/kmctl/tests/test_action.py`: 38 passed.
- Eval row r2 now reads "exits 2", which matches the code.

## Findings

- f1 resolved. The how-to's input tables now list `base` and `head` for audit mode and `pr` for publish mode. A new paragraph covers previous mode's `pr` input and its `pr`, `base` and `head` outputs. "That push costs nothing" now says "that run".
- f2 resolved. The event-check comment covers a dispatch with base (ADR 0061), the previous-mode comment says a refusal on a dispatch fails it, and the mode description says the comment is "replaced on each run".
- f3 open, hardening, non-blocking. The coordinator reverted the change and leaves it to the operator. The fix is small: `type: number` on the `pr` input, or pass it through `env:`.
- f4 resolved. `test_pr_audit_runs_on_dispatch` now asserts the audit step's `base` and `head`, publish's `pr` and previous's `pr`.

## Notes

The new previous-mode paragraph lists `pr` and `title` but not `report_name`, which previous mode also reads. The table above it describes `report_name` only for audit and publish mode. It is a small gap, not a finding.
