---
type: eval
title: 'Eval: audit-comment-compact'
description: 'Definition of done for audit-comment-compact: 6 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T16:04:49+00:00'
slug: audit-comment-compact
signoff:
  signer: delegated:jasperginn@gmail.com/claude
  hash: 11a17c0ca4aadc3f30882f49c75bfa4026548e0290155fcd2575ee72374823b7
  at: '2026-11-27T16:04:49+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: the last live run's report renders to a comment whose part above <details> is under 3,000 bytes, opens with the counts line, has one bullet per finding with its short claim, one holds line with a kmctl verify command, no ## heading, and every fix and citation inside <details>; an empty report and an all-hold report render without an empty holds line or a bare verify command
  Fails when: any of those differs
- r2: render names a decision ADR NNNN:line and another page by its file name, and reads a checked subject as a bare path
  Fails when: a long path or a note reaches a bullet or the holds line
- r3: the prompt asks for a one-sentence summary per finding, a summary of one or two sentences without the holding pages or the verify command, a bare path as a checked subject and the in-scope reason in against; the tutorial quotes the new empty-report output
  Fails when: the prompt still asks the agent to list holding pages or the verify command
- r4: publish with --min-severity medium and a report of one medium and one low finding (on different pages) posts the medium finding, leaves the low one out, says one finding below medium was left out, counts only the medium finding's page, and leaves the low finding's page off the holds line; a run with nothing at the threshold replaces an earlier comment with one saying how many it left out
  Fails when: the low finding or its page shows, the counts disagree with the bullets, or either note is missing
- r5: ADR 0060's last Correction says review due --base also lists pages the branch edited and compares a docs page's sources without a verified entry, that this repository's workflow runs the pull request's own script and prompt, and that the scope is every page except handoffs, the log and index.md; ADR 0057's last Correction says every stable decision now has a verified entry and corrects the pinned-script claim
  Fails when: either Correction misses one of those
- r6: the repository's hooks pass on every file
  Fails when: prek run --all-files exits nonzero
