---
type: verdict
title: 'Verdict: ci-kmctl-paths-filter reviewer round 1'
description: 'reviewer verdict for round 1 of ci-kmctl-paths-filter: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-03T08:22:27+00:00'
slug: ci-kmctl-paths-filter
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan says. The kmctl filter, the kmctl job's condition and the tests check behave as intended, and the three whole-tree scans moved over verbatim. I found nothing to fix.

## Checked

- Diff against HEAD, read in full: ci.yml, tests/test_ci.py, tests/scripts/test_workflows.py, the new tests/test_repo_scans.py, the three trimmed kmctl test files and .okf/architecture/overview.md.
- predicate-quantifier is a per-step input of dorny/paths-filter. Only the `kmctl` step sets it; the `filter` step keeps the default `some`, so kmaudit's filter is unchanged.
- Picomatch semantics: I ran picomatch 4 with dot:true and the four patterns, using `every`. ci.yml, README.md, kmaudit's pyproject.toml, apm/apm.yml and README.md all give true. kmaudit's src/** (dotfiles too), tests/** and LICENSE give false. This matches the plan.
- Do kmctl's tests read kmaudit's src/, tests/ or LICENSE? I grepped packages/kmctl/tests. Only helpers.tree_repo copies the whole tree, and it installs kmctl from its own subdirectory. The three scans that do read kmaudit's code now live in tests/ (ungated repo job).
- Tests step under bash -e: `[ "$REPO" = success ] || exit 1` and the kmctl line's `|| exit 1` stop the script on failure. The kmaudit line comes last, so its status is the script's status. When kmctl is skipped because knowledge failed, repo is skipped too, so the check fails on REPO.
- Eval rows. r1: test_ci_paths_filter_kmctl_runs_unless_only_kmaudit_code_changed asserts the id, quantifier `every` and the exact filter list, so an extra exclusion fails it, and the outputs test asserts the kmctl output. r2: the condition is asserted exactly. The parametrized test runs the real step under bash -e for changes success/false (pass), success/true, failure, skipped and cancelled (fail). The both-skipped test covers mixed answers. r4: I ran the row's grep; none of the three test functions are left under packages/kmctl/tests. r3 is judged after landing, as the briefing says.
- I ran the briefing's targeted pytest command myself: 307 passed, 3 deselected. ruff check and ruff format --check are clean on tests/ and packages/kmctl/tests. `kmctl check`: all checks passed. Per the briefing I did not run a full `loopctl gate stamp`; the stamp d53df7c8 is green.
- Consistency: the ci.yml header and tests-job comments, and the architecture overview, now describe the kmctl gate. No docs/ page describes the CI job graph. This is a detail inside the recorded paths-filter choice, so it needs no new decision record.

- checklist test-output-colour (draft): yes. No new or moved test matches CLI help or error text. The new tests/test_ci.py tests read ci.yml and exit codes, and the three scans read files and git output. Looked at tests/test_ci.py, tests/test_repo_scans.py and the trimmed kmctl test files.
- checklist workflow-input-injection (draft): yes. The new changes output reaches the tests step's script only through env: KMCTL_CHANGED, and the kmctl job reads it only in `if:`. No `${{ }}` was added inside a run: script. Looked at .github/workflows/ci.yml, changes, kmctl and tests jobs.
- checklist cleanup-outside-tmp (draft): yes. The moved scans only read the tree and git output. The new aggregate tests run bash with an env dict and write nothing. Looked at tests/test_repo_scans.py and the _aggregate_exit callers in tests/test_ci.py.

## Findings

None.

## Notes

The trailing `|| exit 1` on the kmctl line is redundant under bash -e, since a failed final command in an `||` list exits anyway. It is harmless and matches the REPO line.
