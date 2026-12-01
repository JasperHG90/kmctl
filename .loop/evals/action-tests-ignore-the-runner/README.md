---
type: eval
title: 'Eval: action-tests-ignore-the-runner'
description: 'Definition of done for action-tests-ignore-the-runner: 1 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T09:38:03+00:00'
slug: action-tests-ignore-the-runner
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 8920c37e68aaa0cfee76c63beef943044bcb85fe3bb68f66c985a26f17cf8239
  at: '2026-12-01T09:38:03+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: packages/kmctl/tests/test_action.py passes with the runner's pull request variables set in the outer environment, as it does without them.
  Fails when: any test in the file fails with GITHUB_EVENT_NAME=pull_request, GITHUB_BASE_REF=e2e-base and GITHUB_EVENT_PATH pointing at a pull request payload set, or fails without them
