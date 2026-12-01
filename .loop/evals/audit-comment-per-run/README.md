---
type: eval
title: 'Eval: audit-comment-per-run'
description: 'Definition of done for audit-comment-per-run: 6 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-29T07:58:39+00:00'
slug: audit-comment-per-run
signoff:
  signer: delegated:jasperginn@gmail.com/claude
  hash: 07bea9b8fca8fc5b6d949f63368a35777655dea89cc9640b49c1ac5aa943c960
  at: '2026-11-29T07:58:39+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: a second publish adds a new comment and minimizes the first audit comment with reason OUTDATED; a third minimizes only the second; a failed minimize warns and exits 0
  Fails when: an earlier comment is edited, deleted, left visible by the next run, minimized twice or without OUTDATED, or a failed minimize fails publish
- r2: a comment that only quotes the marker is never minimized
  Fails when: a person's quoting comment is hidden
- r3: a run with nothing at the threshold and an earlier comment posts the compact report with its delta and trail; a first run with nothing at the threshold posts nothing
  Fails when: the follow-up is the one-line message, or a first empty run posts
- r4: with two audit comments the previous command downloads the newer one's run
  Fails when: the older run is downloaded
- r5: ADR 0062 is a draft, ADR 0057's last Correction links it, and the how-to says each run posts a new comment and hides the old as outdated
  Fails when: a record or the page lacks it
- r6: the repository's hooks pass on every file
  Fails when: prek run --all-files exits nonzero
