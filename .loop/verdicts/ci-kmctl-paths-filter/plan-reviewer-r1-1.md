---
type: verdict
title: 'Verdict: ci-kmctl-paths-filter plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of ci-kmctl-paths-filter: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-03T07:52:24+00:00'
slug: ci-kmctl-paths-filter
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The mechanism works: dorny/paths-filter v4.0.3 with predicate-quantifier every and a filter of `**` plus negated patterns matches a file only when it matches all of them, so kmctl's output is true for any changed file outside the excluded paths. The plan fails on its premise about what kmctl's tests read. They read kmaudit's apm/ manifests directly (p1), and two whole-repository scans read kmaudit's src/ (p2). Both gaps would let a kmaudit-only change break kmctl's tests with nothing running them, on the pull request and on main. Revise the exclusion list and settle the scan gap; no rethink needed.

## Checked

- Read the plan, rows.json, ci.yml (changes, kmctl, kmaudit, repo, tests jobs) and tests/test_ci.py's current kmaudit-filter tests.
- Fetched src/filter.ts at the pinned commit ceb8a2b8: EVERY returns patterns.every(rule matches); each pattern is a picomatch matcher with dot: true, and a leading '!' pattern returns true for files it does not name. So ['**', '!packages/kmaudit/src/**', ...] behaves as the plan says, and dotfiles such as .github/ match `**`. No spike needed for this.
- Grepped packages/kmctl/tests for kmaudit paths and for repository-wide reads (git ls-files, git grep, rglob, check --path ROOT). Found the apm/ reads in test_docs.py:232-238 and the scans in test_no_audit.py and test_repo_name.py. `kmctl check --path ROOT` (test_docs.py:105, test_summary.py:370) also runs over the whole repo, but the ungated knowledge job runs the same check, so that is covered.
- kmaudit's pyproject.toml changing also changes uv.lock, which stays outside the exclusion, so a dependency change still runs kmctl.
- The repo tests job is not gated today and the plan leaves it alone; nothing forces it to change. It is also the natural home for the scans in p2.
- Problems, Goals and Outcomes match the prose: one behaviour outcome, fixes P1, touches cover the workflow, its tests and the architecture page.

## Findings

- p1: kmaudit's apm/ is read by kmctl's test_install_lines_pass_after_a_kmaudit_pin, so it cannot be in the exclusion list.
- p2: test_no_audit.py and test_repo_name.py scan kmaudit's src/ and tests/; the plan needs a home for those scans or an operator acceptance of the gap.

## Notes

The kmctl job will need `changes` added to its needs, as the kmaudit job has; the existing test_ci.py assertions on the changes job's outputs and its single filter step will need updating for the second step. Both are build details.
