---
type: eval
title: 'Eval: ci-kmctl-paths-filter'
description: 'Definition of done for ci-kmctl-paths-filter: 4 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-03T07:55:25+00:00'
slug: ci-kmctl-paths-filter
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 4e3db1a97a49c4deb912536b3ce630584d060c7d87ee5baa996cc7854e9f8e3e
  at: '2026-12-03T07:55:25+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: ci.yml's changes job runs a second dorny/paths-filter step, pinned by commit, with predicate-quantifier every and a kmctl filter that matches every path except kmaudit's src/, tests/ and LICENSE, and outputs kmctl.
  Fails when: the step or output is missing, the quantifier is not every, or the filter excludes anything beyond those kmaudit paths
- r2: The kmctl job runs only when the kmctl output is 'true'; the tests check passes a skipped kmctl only when the changes job succeeded with output 'false', and every existing job-graph test passes.
  Fails when: kmctl runs without the condition, or the tests check accepts a skipped kmctl when changes failed, was skipped or said true
- r4: The three scans that read kmaudit's code with the rest of the tree (no 'kmctl audit' mention outside history, no old repository name outside the records, no old decision-bar exemption) live in tests/test_repo_scans.py, which the ungated repo job runs, and no longer in packages/kmctl/tests.
  Fails when: any of the three is still under packages/kmctl/tests, or tests/test_repo_scans.py does not hold all three or they fail
- r3 (judgment): On a real pull request that touches only kmaudit's code, the kmctl check is skipped and the required tests check passes.
  Fails when: kmctl runs on that pull request, or tests fails
