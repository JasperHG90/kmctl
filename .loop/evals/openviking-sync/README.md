---
type: eval
title: 'Eval: openviking-sync'
description: 'Definition of done for openviking-sync: 2 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-05T08:17:03+00:00'
slug: openviking-sync
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: c1ea68844622227d6f7edf52e2212180c41dd9e789a277766ffd7236faaafe5b
  at: '2026-12-05T08:17:03+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: openviking-sync.yaml runs only on a push to main that touches docs/ or .okf/, or by hand, in the lab environment with id-token write and contents read, one run at a time, and passes Vault role kmctl-openviking-sync to lab-auth before the openviking-sync step.
  Fails when: it has any other trigger (pull_request or pull_request_target included), a different paths filter, other permissions, no lab environment, a concurrency group that cancels a running sync, another Vault role, or the sync step before lab-auth
- r2: Every uses: in openviking-sync.yaml names a 40-character commit SHA with its version, or its branch and date, as a comment.
  Fails when: a uses: line in openviking-sync.yaml is not pinned that way
