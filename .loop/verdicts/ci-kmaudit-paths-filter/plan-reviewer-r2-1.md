---
type: verdict
title: 'Verdict: ci-kmaudit-paths-filter plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of ci-kmaudit-paths-filter: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-03T07:11:45+00:00'
slug: ci-kmaudit-paths-filter
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

All four round 1 findings are answered, in the prose and in the eval rows. No new risk could break the plan.

## Checked

- p1: the prose and r2 accept a skipped kmaudit only when changes succeeded and its output is 'false'. If knowledge fails, kmaudit is skipped by its own implied success(), but kmctl and repo are skipped too, so tests still fails.
- p2: the changes job checks out full history on push. On a pull request, paths-filter reads the file list through the API with pull-requests: read.
- p3: I grepped packages/kmaudit/tests again for paths outside the package. Only test_mcp.py (docs/reference/kmaudit-commands.md), test_cli_slim.py (ADR 0043, .okf/decisions/0043-the-audit-is-its-own-library-kmaudit-served-over-mcp.md) and test_apm_package.py (packages/kmaudit/apm, inside the package) read outside their folder. The filter covers all of them.
- p4: tests/test_ci.py pins the job order list, the needs of each test job, the tests job's needs and if, and the env of the aggregate step. All of them change, and the file is in touches and in r2.
- ADR 0081: when decide says skip, changes and kmaudit are skipped and tests is skipped by its own condition. statuses does not depend on either job.
- 2.0 facts: one problem, one goal, one behaviour outcome. Its touches match the prose (ci.yml, test_ci.py, the architecture page). No mismatch.

## Findings

- p1: resolved. The tests check accepts a skip only when changes succeeded with output 'false'.
- p2: resolved. The changes job checks out full history on push.
- p3: resolved. Both paths are in the filter.
- p4: resolved. tests/test_ci.py is in touches and in r2.

## Notes

These are for the build, not findings:
- A job-level permissions block replaces the workflow's contents: read. If changes lists only pull-requests: read, its push-time checkout runs with no contents scope. Keep contents: read beside it, as decide does. Otherwise the job could fail on main, and a failed changes job now fails tests.
- The ADR 0043 filter entry should be a glob such as .okf/decisions/0043-*.md, or the exact file name, so a rename does not silently drop it.
