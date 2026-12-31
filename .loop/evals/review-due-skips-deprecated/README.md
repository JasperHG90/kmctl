---
type: eval
title: 'Eval: review-due-skips-deprecated'
description: 'Definition of done for review-due-skips-deprecated: 3 row(s).'
tags:
- eval
generated:
  by: process:loopctl/3.1.0
  at: '2026-12-07T12:50:12+00:00'
slug: review-due-skips-deprecated
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: e5074737ec9ae42ebf1ea7fef9e27a986b23148a3e6b336414e564a4a147f1c5
  at: '2026-12-07T12:50:12+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: review_due leaves out a .okf/ concept with status deprecated, both its due entry and its notices, with and without base, while a stable concept with the same changed source and passed stale_after is still due.
  Fails when: the deprecated concept is listed or noticed in either mode, or the stable one is not due
- r2: On this repository review_due lists no deprecated decision record, every existing review_due test passes, and kmctl check passes.
  Fails when: any listed id is a deprecated record, a test fails, or check fails
- r3 (judgment): docs/reference/mcp-tools.md and the review_due tool's description say a deprecated concept is never listed.
  Fails when: either leaves it out
