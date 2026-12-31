---
type: verdict
title: 'Verdict: ci-kmctl-paths-filter plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of ci-kmctl-paths-filter: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-03T07:54:34+00:00'
slug: ci-kmctl-paths-filter
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

p1 and p2 are settled. The moved scans can run from tests/: neither needs the imports from kmctl or scripts.release that test_repo_name.py has (those serve the other tests in that file, which stay). One more kmctl test, test_no_old_bar_exemption, scans all of packages/ including kmaudit's src/ and tests/, so a kmaudit-only change could break it while kmctl's job is skipped. Handle it the same way as the other two scans. This is a revision, not a rethink.

## Checked

- Plan, rows.json and the round 1 verdict.
- test_no_audit.py and test_repo_name.py: the two scans use only subprocess, pathlib and git. When they move, ROOT changes from parents[3] to parents[1]. The 'kmctl audit' scan's exclude list names its own file (packages/kmctl/tests/test_no_audit.py), so the new file has to exclude itself. The old-name scan already skips any path with /tests/, which covers tests/test_repo_scans.py. Both are build details that the first run will show.
- The repo job runs pytest on tests/ with no gate. tests/conftest.py only sets a uv cache, and tests/ already has tests that run git, so the scans fit there.
- Grepped packages/kmctl/tests for more reads of kmaudit paths and for rglob, git ls-files and git grep. Only test_apm_package.py's LIVE_SURFACES ('packages', ...) reaches kmaudit's src/ and tests/ (p3). test_help.py's surfaces, test_docs.py's kmaudit README and apm/ reads, and the `kmctl check --path ROOT` runs are either outside the excluded paths or also run by the ungated knowledge job.
- Problems, Goals and Outcomes still match the prose, except that the touches will need test_apm_package.py once p3 is fixed.

## Findings

- p1 (resolved): kmaudit's apm/ is no longer skipped.
- p2 (resolved): the two whole-repo scans move to tests/test_repo_scans.py, and they need neither kmctl nor scripts.release.
- p3 (open): test_no_old_bar_exemption scans all of packages/, kmaudit's src/ and tests/ included. Move it as well, or have the operator accept the gap.
