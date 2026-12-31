---
type: verdict
title: 'Verdict: ci-kmaudit-paths-filter reviewer round 1'
description: 'reviewer verdict for round 1 of ci-kmaudit-paths-filter: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-03T07:22:36+00:00'
slug: ci-kmaudit-paths-filter
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks. A `changes` job runs dorny/paths-filter, pinned by commit. The `kmaudit` job runs only when the filter says a kmaudit path changed. The required `tests` check accepts a skipped kmaudit only when `changes` succeeded and output `false`. The tests pass, and the logic holds on every path I traced. One non-blocking docs finding: a comment moved onto the wrong job.

## Checked

- Gates: ran `uv run pytest tests/test_ci.py tests/scripts/test_workflows.py -q`, 171 passed. `-k paths_filter` selects 2 tests and both pass. Did not run a full `loopctl gate stamp`, as the briefing said.
- Pin: `gh api repos/dorny/paths-filter/git/ref/tags/v4.0.3` resolves to ceb8a2b8f2d89434be7ff52d3de7ec3738c5cc9d, the pinned commit.
- Filter paths: kmaudit's tests open only `docs/reference/kmaudit-commands.md` (test_mcp.py:284) and ADR 0043 (test_cli_slim.py:14-17) outside `packages/kmaudit/`. test_apm_package.py's ROOT reaches only into packages/kmaudit/apm. Root pyproject.toml holds the pytest config, and uv.lock is listed. The list is complete.
- Implicit success(): an `if:` without a status function gets `success()` added. So a failed knowledge job (or a failed changes job) skips kmaudit. `tests` then sees kmaudit=skipped with changes=success/true, or with changes=failure, and fails. That is safe.
- Push to main: the default base is the default branch, the same branch that was pushed, so paths-filter diffs against `github.event.before`. fetch-depth 0 makes that commit available. If a force push left `before` unreachable, the filter fails, so changes fails and `tests` fails. That is also safe.
- Pull request: paths-filter lists the files through the API without a checkout, using `pull-requests: read`, which the job grants.
- The step's shell: `A && B || exit 1` stops on a failed kmctl or repo check under `bash -e`. The last line's status is the step's exit code. I traced it by hand, and the parametrized test runs it under `bash -e`.
- r1: test_ci_paths_filter_job_says_whether_kmaudit_changed checks needs, if, permissions, outputs, the push-only checkout with fetch-depth 0 and the exact filter list. test_ci_paths_filter_names_files_that_exist guards against path rot. The commit pin is checked by test_ci_actions_pinned_and_uv_cache_off, which runs under r2's whole-file command, not under `-k paths_filter`. Taken together the rows cover r1's fails_when.
- r2: the kmaudit `if` is asserted exactly. The parametrized test runs the real step under `bash -e` for changes in success/false (pass), success/true, failure, skipped and cancelled (all fail). The existing test still fails each non-success result for kmctl, kmaudit and repo.
- r3 (judgment): it cannot be observed until a pull request lands after this change. Nothing I see stops it from holding: on a pull request that touches only kmctl, the filter gives `false`, kmaudit is skipped and `tests` passes.
- Consistency: the overview.md paragraph matches the workflow. The test_workflows.py edit falls outside the plan's touches, but the change forced it, because that test pinned kmaudit's needs.

## Findings

- f1 (docs, non-blocking): at ci.yml:98-100, the prek comment now sits above the changes job. Move it back above `prek:`, and add `changes` to the run-order comment at the top of `jobs:`.
