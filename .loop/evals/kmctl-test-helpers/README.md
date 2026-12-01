---
type: eval
title: 'Eval: kmctl-test-helpers'
description: 'Definition of done for kmctl-test-helpers: 2 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T02:04:05+00:00'
slug: kmctl-test-helpers
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: c4163120641ccc5e7605d6c0558900349a4cbb2534f1f1a6d8d25bfb1a73e3cc
  at: '2026-12-01T02:04:05+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: No test imports from conftest, the root holds no conftest.py, tests/conftest.py and packages/kmctl/tests/helpers.py exist, and pyproject.toml has no isort exception for conftest.
  Fails when: a grep finds 'from conftest import' or 'import conftest' under packages/ or tests/, conftest.py exists at the root, either new file is missing, or pyproject.toml names conftest under known-third-party
- r2: One pytest call that collects both test folders passes, and so does each folder alone.
  Fails when: any of the three pytest runs fails or errors on collection
