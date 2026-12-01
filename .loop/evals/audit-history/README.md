---
type: eval
title: 'Eval: audit-history'
description: 'Definition of done for audit-history: 8 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-28T09:45:12+00:00'
slug: audit-history
signoff:
  signer: delegated:jasperginn@gmail.com/claude
  hash: 61643aacb038254de3f7f1c081f193a763ae0148000fa5c2eb9361d926cfb3af
  at: '2026-11-28T09:45:12+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: run --previous copies the history beside the previous report and the report itself into --out/history/, numbered from the highest existing number with the commit or nocommit
  Fails when: an earlier report is missing, renumbered over another, or misnamed
- r2: a run without --previous writes an empty history/; the empty-scope path and an ignored previous report (no commit, or a commit gone) still carry the history
  Fails when: history/ is missing or wrong on any of those paths
- r3: an earlier report in the history that does not parse is copied but left out of the digest
  Fails when: the run fails, drops the file, or puts it in the digest
- r4: the prompt carries one digest block per earlier run with its commit and each finding's severity, title and page and the fixed ones, and no finding's summary, fix or citations
  Fails when: a run is missing, or full report text reaches the prompt
- r5: the digest stays within 60 lines, dropping the oldest runs first and cutting the newest run's lines when it alone runs over
  Fails when: the digest runs over the cap, or drops a newer run before an older one
- r6: the comment names how many earlier runs the trail holds, from the history_count field run sets
  Fails when: the count is missing or wrong
- r7: the how-to says the artifact's history/ holds every earlier report and the agent gets a digest; the tutorial's artifact list names history/
  Fails when: a page lacks it
- r8: the repository's hooks pass on every file
  Fails when: prek run --all-files exits nonzero
