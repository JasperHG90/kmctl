---
type: verdict
title: 'Verdict: ci-kmctl-paths-filter plan-reviewer round 3'
description: 'plan-reviewer verdict for round 3 of ci-kmctl-paths-filter: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-03T07:56:38+00:00'
slug: ci-kmctl-paths-filter
pass: plan-reviewer
round: 3
body_schema: verdict/1
---

## Summary

All three earlier findings are resolved. With kmaudit's pyproject.toml now on the run side, kmctl's job skips only when every changed file is in packages/kmaudit/src/, packages/kmaudit/tests/ or packages/kmaudit/LICENSE. I found no other kmctl test that reads those paths in a way a kmaudit-only change could break. The plan can go ahead.

## Checked

- The plan, rows.json and the round 2 verdict.
- p3: the prose, O1's touches and r4 now name test_no_old_bar_exemption, and r4's grep checks that none of the three stays under packages/kmctl/tests.
- Searched packages/kmctl/tests again for anything that reaches kmaudit's src/, tests/ or LICENSE: ROOT-based rglob/glob, git ls-files, git grep, copytree and 'kmaudit' strings.
  - test_starter.py:1275 runs ls-files over the whole tree, but only looks for 'gh:JasperHG90/kmctl-starter'. That string belongs to a kmctl docs page, and a kmaudit-only change adding it would be a far-fetched case. It is not worth a finding.
  - helpers.tree_repo copies the whole tracked tree, but the tests then install only packages/kmctl, and kmctl's pyproject.toml does not depend on kmaudit. A kmaudit src/ change cannot break that build. The root workspace pyproject.toml and kmaudit's pyproject.toml are both outside the skip list.
  - test_help.py's surfaces, test_docs.py's install-line files and docs/, test_apm_package.py's copytree (packages/kmctl and docs only), test_network_retry.py (the root pyproject and justfile) and the `kmctl check --path ROOT` runs read nothing under kmaudit's src/, tests/ or LICENSE. Where kmctl check does read the repo, the ungated knowledge job runs it too.
  - test_review_due.py:605 runs on this repository but checks only the kinds of reason, so a kmaudit source change that makes a concept due cannot break it.
- ci.yml: the existing changes job and the tests job's handling of the kmaudit result give a working pattern for the second filter and the kmctl condition. An `if:` on the kmctl job that compares the output keeps the implicit success() on knowledge.
- Problems, Goals and Outcomes match the prose. O1 is one behaviour that ships alone, it fixes P1, needs nothing, and its touches cover the workflow, both CI test files, the architecture page, the three source test files and the new tests/test_repo_scans.py.

## Findings

- p1 (resolved): kmaudit's apm/ is not skipped.
- p2 (resolved): the two whole-repository scans move to the ungated repo job.
- p3 (resolved): test_no_old_bar_exemption moves to the ungated repo job with the other two.
