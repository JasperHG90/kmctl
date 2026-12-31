---
type: eval
title: 'Eval: ci-kmaudit-paths-filter'
description: 'Definition of done for ci-kmaudit-paths-filter: 3 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-03T07:10:56+00:00'
slug: ci-kmaudit-paths-filter
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: e9573f7b7ff280197576cca602b5520e3ba6a5e42ed46b081347856868366423
  at: '2026-12-03T07:10:56+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: ci.yml has a changes job, after decide, that checks out the full history on a push and runs dorny/paths-filter pinned by a 40-character commit, with pull-requests: read and a kmaudit filter naming packages/kmaudit/**, pyproject.toml, uv.lock, .github/workflows/ci.yml, docs/reference/kmaudit-commands.md and ADR 0043, and outputs kmaudit.
  Fails when: the job is missing, the action is not pinned by commit, there is no checkout on push, a path is missing from the filter, or the output is not exposed
- r2: The kmaudit job needs changes and runs only when its kmaudit output is 'true'; the tests job needs changes and passes a skipped kmaudit only when the changes job succeeded with output 'false', failing every other kmaudit result that is not success; the existing job-graph tests in tests/test_ci.py pass.
  Fails when: kmaudit runs without the condition, the tests check accepts a skipped kmaudit when changes failed, was skipped or said true, or rejects it when changes succeeded with false
- r3 (judgment): On a real pull request that touches no kmaudit path, the kmaudit check is skipped and the required tests check passes.
  Fails when: kmaudit runs on that pull request, or tests fails or is missing
