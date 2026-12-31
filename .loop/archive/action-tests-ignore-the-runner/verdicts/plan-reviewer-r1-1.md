---
type: verdict
title: 'Verdict: action-tests-ignore-the-runner plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of action-tests-ignore-the-runner: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-01T09:40:09+00:00'
slug: action-tests-ignore-the-runner
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

No open risk could break this plan. The eval reproduces the CI failure,
no other test file leaks the runner's env in a way that fails, and
stripping every GITHUB_* variable matches the local setup the tests
already pass under.

## Checked

- **The eval reproduces the CI failure.** Running the eval's second half
  (GITHUB_EVENT_NAME=pull_request, GITHUB_BASE_REF=e2e-base,
  GITHUB_EVENT_PATH set) against the current code fails exactly the 10
  tests that failed in CI run 46616148225 (same names, same returncode 2
  from knowledge-ci.sh); 48 pass. So r1 fails before the fix, and its
  first half keeps the local baseline.
- **Other places.** The same runner env plus GITHUB_STEP_SUMMARY and
  GITHUB_OUTPUT, run over tests/scripts, tests/test_audit.py and
  tests/test_agent.py: 422 passed. In CI only test_action.py failed. The
  `os.environ` sites in tests/scripts/test_workflows.py (1435, 1494, 1603)
  run workflow steps that do not read the base ref or event. The plan
  needs no wider scope.
- **Removing every GITHUB_* variable.** Locally none is set and the file
  passes, so stripping them makes CI match local. The tests that need
  GITHUB_STEP_SUMMARY or GITHUB_OUTPUT already set their own (`_run`
  line 80, the event check at 453, the drafts helper at 804), and the
  helper adds what each test sets after the strip.

## Findings

None.

## Notes

For the builder, not a finding: the plan's line list (21, 77, 452, 558,
608, 747) misses other env builders in the same file: 798 (filters only
EVENT_NAME/EVENT_PATH, so GITHUB_BASE_REF leaks; the failing drafts tests
come from here), 1036 and 1399. The plan says "each place the file builds
one", and r1 runs the whole file, so the eval catches any site that is
missed.
