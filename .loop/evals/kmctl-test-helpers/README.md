---
type: eval
title: 'Eval: kmctl-test-helpers'
description: 'Definition of done for kmctl-test-helpers: 3 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T02:06:18+00:00'
slug: kmctl-test-helpers
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: ae63d6ecac360557e8243d03f30d952a0b146973da43f3a16e8fafa2902320de
  at: '2026-12-01T02:06:18+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: No test imports from conftest, the root holds no conftest.py, tests/conftest.py and packages/kmctl/tests/helpers.py exist, and pyproject.toml has no isort exception for conftest.
  Fails when: a grep finds 'from conftest import' or 'import conftest' under packages/ or tests/, conftest.py exists at the root, either new file is missing, or pyproject.toml names conftest under known-third-party
- r2: One pytest call that collects every test folder passes, the integration tests pass, and so does each folder alone, kmaudit's included.
  Fails when: any of the three pytest runs fails or errors on collection
- r3: Each test folder (tests/, packages/kmctl/tests/, packages/kmaudit/tests/) has a conftest with the autouse session _uv_cache fixture, and the network-retry test reads apm_install from helpers.py and passes.
  Fails when: a folder's conftest lacks _uv_cache, or test_network_retry fails
