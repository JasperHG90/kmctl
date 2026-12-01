---
type: eval
title: 'Eval: draft-prs-stay-quiet'
description: 'Definition of done for draft-prs-stay-quiet: 3 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T08:52:22+00:00'
slug: draft-prs-stay-quiet
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: df18050e1618313b3f7d160479f4cbf0d48922ad5f10659786ad035a11632f62
  at: '2026-12-01T08:52:22+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: On a draft pull request's event, pending posts no commit status and suggest posts no comment; each exits 0 and prints that the pull request is a draft. On a ready pull request both act as before.
  Fails when: a draft payload leads to a status or comment call, either mode exits non-zero on a draft, the skip line is missing, or a ready payload no longer posts
- r2: kmctl check (the checks mode) still runs on a draft pull request, and the how-to page says pending and suggest wait for ready for review.
  Fails when: the checks mode skips a draft, or the how-to page does not say the two modes skip drafts
- r3: This repository's knowledge-audit-pending workflow skips a draft pull request: its mark job's if requires the pull request not to be a draft.
  Fails when: the workflow's mark job runs on a draft pull request, or the workflow test does not pin the draft condition
