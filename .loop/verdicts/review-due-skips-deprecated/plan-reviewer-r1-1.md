---
type: verdict
title: 'Verdict: review-due-skips-deprecated plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of review-due-skips-deprecated: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-07T12:50:47+00:00'
slug: review-due-skips-deprecated
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The plan is small and fits the code. `_page` in `review_due.py` already reads each page's front matter before it adds the stale_after reason or any notice. So an early return on `status: deprecated` there drops both the entry and its notices, with or without a base, as the plan says. No risk I found could break it.

## Checked

- `packages/kmctl/src/kmctl/review_due.py`: `_page` parses front matter first, then adds the stale_after reason and the "source not resolved" notices, and adds the page to `checks`. Returning None before any of that removes all three. `review_due` already drops None entries, and `_keep_branch` only filters what is left, so base mode is covered too.
- Callers: the MCP tool in `mcp_server.py` and `test_summary.py`. `checks.py` imports only `added_files`, and the action's checks mode runs no review_due, so nothing else depends on deprecated pages being listed.
- docs/ pages carry no status, so they stay unchanged, as the plan says.
- 2.0 facts: one problem, one goal and one behaviour outcome, and they match the prose. The touches cover the code, the tests, the reference doc and the tool description, which matches eval row r3.
- Eval rows r1 to r3 test the outcome. r2's inline script uses `front_matter` and `Due.path`, which both exist, and it runs from the repo root, so the relative path resolves.

## Findings

None.

## Notes

ADR 0067 defines review_due's rules and is silent on status. Skipping on status is a detail inside that choice, and the new tests enforce it, so it needs no new record.
