---
type: eval
title: 'Eval: starter-pr-audit'
description: 'Definition of done for starter-pr-audit: 6 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T13:11:49+00:00'
slug: starter-pr-audit
signoff:
  signer: delegated:jasperginn@gmail.com/claude
  hash: ea59b72a3e7abfa6b9ccefe54e47c31fa4649d7d4b4e7030ad117b9ab33bbf80
  at: '2026-11-27T13:11:49+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: pr_audit=true writes .github/workflows/knowledge-audit.yml: pull_request trigger, the same-repository condition on both jobs, pull-requests: write on publish only, persist-credentials: false and fetch-depth: 0 on the audit checkout, both kmctl pins at kmctl_ref, and the model and base URL answers wired into the audit step
  Fails when: the file is missing or any of those differs
- r2: the default and pr_audit=false write no audit workflow, and the answers file holds no audit_model or audit_base_url
  Fails when: the file is written, or the model questions are recorded
- r3: the audit job's key check skips the kmctl step with a notice when AUDIT_API_KEY is empty, and runs it when it is set
  Fails when: the step runs without the key, fails the job, or is skipped with the key
- r4: copier update to a new kmctl_ref moves both audit pins and keeps a step a project added below each anchor, with no conflict
  Fails when: a pin keeps the old ref, a project's step is lost, or copier leaves a conflict
- r5: the starter how-to names pr_audit, audit_model, audit_base_url and the AUDIT_API_KEY secret, and the install how-to points to pr_audit without a new pinned install line
  Fails when: either how-to lacks the names, or test_release.py's pinned-line count breaks
- r6: the repository's hooks pass on every file
  Fails when: prek run --all-files exits nonzero
