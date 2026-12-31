---
type: verdict
title: 'Verdict: release-pr-skips-ci reviewer round 2'
description: 'reviewer verdict for round 2 of release-pr-skips-ci: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-02T20:56:23+00:00'
slug: release-pr-skips-ci
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

All three findings are fixed and the fixes broke nothing I could find. The real v2.1.0 range test now fails, not skips, on a clone that lacks the commit, and CI runs it on full history in the starter job. The job-level permissions on decide grant more than the workflow default, not less. The gates are green.

## Checked

- Gates: I ran `loopctl gate stamp` in the worktree myself. Lint, format, tests, integration and eval rows r1 to r6 all pass: "stamp green: 47c34c2170e992adbf3325dbdaafadb53b577070aeb39d969845423dba3fcec3".
- f1: test_shared_check_passes_the_real_v2_1_0_version_pull_request is marked integration and asserts that `git cat-file -e a85df003^{commit}` succeeds, so a shallow clone fails it with a message. ci.yml's starter job checks out with fetch-depth 0 (all refs, so main's a85df003 is present on a pull request's merge ref) and ends with `uv run pytest tests/scripts/test_release.py -m integration -k real_v2_1_0`. The CLI `-m integration` overrides the addopts `-m "not integration"`, and if `-k` ever matched nothing pytest exits 5, which also fails the step. I ran that exact command locally: 1 passed, 84 deselected. test_ci_starter_job_runs_the_real_range_check_on_full_history asserts both the fetch-depth and the last step. check-range uses only git, so the test needs no network.
- f3: job-level permissions replace the workflow's `contents: read`, and decide's block keeps `contents: read` and adds `statuses: read`. checkout needs contents read, setup-uv needs no token rights, `gh api .../commits/SHA/statuses` needs statuses read, and scripts/release.py only reads git. Nothing decide does is dropped. No test pins the permissions block; it is hardening, so I do not ask for one.
- f2: the comment at tests/scripts/test_release.py:942 now cites ADR 0081.
- When decide skips, starter is skipped too (it needs knowledge, which needs prek), so the new step adds nothing to a skipped run.
- No checklist lines were printed for this round.

## Findings

- f1: resolved in tests/scripts/test_release.py:1135 and the starter job of .github/workflows/ci.yml, pinned by tests/scripts/test_workflows.py.
- f2: resolved at tests/scripts/test_release.py:942.
- f3: resolved by decide's job-level permissions in .github/workflows/ci.yml.

## Notes

- The starter job is not among the required checks (the tests aggregate needs kmctl, kmaudit and repo only), so a broken real range now shows as a red check on the pull request but does not block a merge by itself. That meets f1's ask, a red pull request rather than a failed release run. Adding starter to the tests aggregate would make it block, at the cost of tying merges to the slower bootstrap test.
- Eval row r1's command (`-k shared_check`, no `-m integration`) no longer selects the real-range case, since the integration marker now deselects it. The integration gate and CI's starter job still run it.
