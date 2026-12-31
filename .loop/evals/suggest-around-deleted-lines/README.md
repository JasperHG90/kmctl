---
type: eval
title: 'Eval: suggest-around-deleted-lines'
description: 'Definition of done for suggest-around-deleted-lines: 5 row(s).'
tags:
- eval
generated:
  by: process:loopctl/3.1.0
  at: '2026-12-06T16:14:40+00:00'
slug: suggest-around-deleted-lines
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: a53e90bba187ff5ad6e2029199a1f86b8e396e9fb95aa11b6be5606cf25525c3
  at: '2026-12-06T16:14:40+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: When a pull request returns an accepted record to draft and deletes lines inside the accept range (the Leo#7 shape), suggest posts one suggestion per edit, none of whose ranges holds a deleted row, each telling the author to batch them; applying them all gives accepted_text's bytes.
  Fails when: any posted suggestion's range holds a deleted row of the diff, a split suggestion's body does not say to add them to a batch, or applying the posted suggestions does not give accepted_text's bytes
- r2: When the record's status line is in the diff but an edit of the accept lies outside it, suggest posts one file comment that tells the author to run kmctl accept N, worded for a record the pull request returned to draft, and no suggestion.
  Fails when: a suggestion is posted for that record, the file comment does not name kmctl accept N, or it says the pull request adds the record
- r3: A second suggest run posts nothing for a record whose split suggestions are all current, and when one of the pair went outdated it removes the stale comments and posts the pair again.
  Fails when: the second run posts again for a current pair, or leaves a half-stale pair as it is
- r4: Every existing suggest test still passes: an added draft still gets one suggestion when its range holds no deleted row, and a base draft whose status line the diff does not show still gets nothing.
  Fails when: any test in tests/test_agent.py fails
- r5 (judgment): The how-to on accepting draft decisions tells the author to add split suggestions to a batch and commit them together.
  Fails when: docs/how-to/accept-or-drop-draft-decisions-before-review.md still says only to click Commit suggestion on one suggestion
