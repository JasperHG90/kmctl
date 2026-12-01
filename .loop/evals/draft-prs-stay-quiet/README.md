---
type: eval
title: 'Eval: draft-prs-stay-quiet'
description: 'Definition of done for draft-prs-stay-quiet: 2 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T08:50:31+00:00'
slug: draft-prs-stay-quiet
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 8342d630f89b54898ec7a2df284c918cb5ebf93fb405d49451e93de655fbde1f
  at: '2026-12-01T08:50:31+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: On a draft pull request's event, pending posts no commit status and suggest posts no comment; each exits 0 and prints that the pull request is a draft. On a ready pull request both act as before.
  Fails when: a draft payload leads to a status or comment call, either mode exits non-zero on a draft, the skip line is missing, or a ready payload no longer posts
- r2: kmctl check (the checks mode) still runs on a draft pull request, and the how-to page says pending and suggest wait for ready for review.
  Fails when: the checks mode skips a draft, or the how-to page does not say the two modes skip drafts
