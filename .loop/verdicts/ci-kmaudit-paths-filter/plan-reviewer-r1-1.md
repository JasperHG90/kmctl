---
type: verdict
title: 'Verdict: ci-kmaudit-paths-filter plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of ci-kmaudit-paths-filter: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-03T07:10:18+00:00'
slug: ci-kmaudit-paths-filter
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach works: a paths-filter job, a condition on kmaudit, and a tests check that accepts a skip only when the filter said nothing changed. Two gaps combine into the failure the plan says it prevents. The tests check accepts a skip whenever the output is empty (p1), and on a push to main the changes job has no checkout, so its output would be empty (p2). Together they would skip kmaudit on every push to main and still pass tests. The path list also misses two files outside the package that kmaudit's tests read (p3), and the touches miss tests/test_ci.py, which pins the job graph this changes (p4). All four are revisions, not a rethink.

## Checked

- Read .github/workflows/ci.yml: decide, statuses, kmaudit and tests jobs, and the comments for ADR 0081.
- Grepped packages/kmaudit/tests for paths outside the package. test_mcp.py reads docs/reference/kmaudit-commands.md, test_cli_slim.py reads ADR 0043, and test_apm_package.py reads only packages/kmaudit/apm. No root conftest.py exists, and tests/conftest.py is not on kmaudit's path. test_independent.py confirms kmaudit has no kmctl imports. The root pyproject.toml holds the pytest config (pythonpath, -p pytester), so listing it is right.
- Read tests/test_ci.py: its job-graph and aggregate-step assertions contradict the plan's outcome.
- ADR 0081 paths: when decide says skip=true, tests is already skipped by its own if, and statuses does not depend on changes or kmaudit, so neither breaks as long as tests keeps its decide condition. Giving changes the same skip condition as prek is harmless.

## Findings

- p1: a skipped kmaudit is accepted when the changes job failed or was skipped. Require changes success and output 'false'.
- p2: on a push to main, paths-filter needs a git checkout, and the plan gives the job only pull-requests: read.
- p3: the filter misses docs/reference/kmaudit-commands.md and .okf/decisions/0043-*.md, which kmaudit's tests read.
- p4: touches miss tests/test_ci.py, whose existing assertions pin the job graph and the aggregate step.

## Notes

The "Could invalidate this plan" section says none. p2 is the one question best settled by running code, for example a spike that runs the pinned action on a push event without a checkout.
