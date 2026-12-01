---
type: verdict
title: 'Verdict: action-tests-ignore-the-runner reviewer round 1'
description: 'reviewer verdict for round 1 of action-tests-ignore-the-runner: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-01T10:07:43+00:00'
slug: action-tests-ignore-the-runner
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks. `_env()` in `packages/kmctl/tests/test_action.py` drops every `GITHUB_*` variable from `os.environ`, and every place the file builds a subprocess environment now starts from it. The file failed 10 tests under the runner's pull request variables before the change and passes 58 of 58 with and without them after it. No assertion changed.

## Checked

- Diff (staged, against main): one file, `packages/kmctl/tests/test_action.py`. `_env()` replaces `os.environ` in `_git`, `_run`, `_run_check`, `_run_step`, `test_publish_step_refuses_without_a_pull_request`, `test_audit_step_passes_previous_only_when_present`, `_run_drafts` (which now drops all `GITHUB_*` plus `KMCTL_DRAFTS`, not only two variables), `_run_with_agent` and `test_suggest_step_refuses_without_a_pull_request`.
- No place still inherits the runner's variables in a way that matters: I grepped every `subprocess.run` and `os.environ` use. The only calls without an explicit env are plain `git clone` and `git rev-parse` at lines 197 and 209; git reads no `GITHUB_*` variable. The remaining `os.environ['PATH']` reads only take PATH.
- Tests that need `GITHUB_STEP_SUMMARY` or `GITHUB_OUTPUT` set their own: `_run` and `_run_drafts` set `GITHUB_STEP_SUMMARY` to a temp file, `_run_check` sets `GITHUB_OUTPUT`, and the pull request helpers (`_ready_pull_request`, lines 138 and 1253) set the event name, path and base ref.
- No assertion changed: the staged diff has no `+`/`-` line with `assert`, and the assert count matches main's file.
- Eval row r1: ran its command by hand from the worktree: 58 passed bare, then 167 passed for `test_action.py` plus `tests/test_agent.py` with `GITHUB_EVENT_NAME=pull_request`, `GITHUB_BASE_REF=e2e-base`, `GITHUB_HEAD_REF=e2e-head` and `GITHUB_EVENT_PATH` set. The row's test is the whole file, so it asserts the row's `fails_when` directly. I also ran main's unchanged file under the same variables from the primary checkout: 10 failed, 48 passed, which matches CI run 46616148225. The row would catch the bug.
- Plan's "check the other tests" step: ran `tests/scripts/test_workflows.py` and `packages/kmctl/tests/test_starter.py` under the same runner variables: 150 passed. `tests/test_agent.py` already clears the event variables with its autouse fixture.
- Consistency: `_env()`'s docstring is accurate. No user docs or design docs describe these test helpers.
- `loopctl gate stamp` from the worktree: lint, format, tests, integration and eval-row r1 all pass; "stamp green: b45b5f180169ca51b5d22b54a5a2fe8b666b63ffdb30293c8c7d7dd5fd760209".

## Findings

None.
