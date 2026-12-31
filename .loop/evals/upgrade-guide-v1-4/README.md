---
type: eval
title: 'Eval: upgrade-guide-v1-4'
description: 'Definition of done for upgrade-guide-v1-4: 2 row(s).'
tags:
- eval
generated:
  by: process:loopctl/3.1.0
  at: '2026-12-07T12:46:32+00:00'
slug: upgrade-guide-v1-4
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: d42531ec0b8046a36f16d2ae900ffd3265c763a595f833054c07f8022aeb064c
  at: '2026-12-07T12:46:32+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: docs/how-to/upgrade-from-v1-3-to-v1-4.md exists with description, stale_after and sources front matter, is listed in docs/how-to/README.md, and kmctl check passes.
  Fails when: the page is missing, unindexed, or kmctl check fails
- r2 (judgment): The guide tells a user to upgrade kmctl, run kmctl check --fix once before other work, review and commit its rewrite of .okf/decisions/index.md and their deprecated records on its own, and says what the rewrite adds and that their CI does not fail before they run it; it also says accept now strips HTML comments and check fails a new written record that keeps them.
  Fails when: any of those steps or facts is missing or wrong against the code
