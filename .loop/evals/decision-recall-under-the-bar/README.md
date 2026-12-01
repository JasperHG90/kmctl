---
type: eval
title: 'Eval: decision-recall-under-the-bar'
description: 'Definition of done for decision-recall-under-the-bar: 2 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T08:59:11+00:00'
slug: decision-recall-under-the-bar
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 5d7d8189fac72054db48ced2b1c1966843883bdafff0fa04cafcf6ea1c8b501f
  at: '2026-12-01T08:59:11+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: scripts/recall_split.py prints bar recall per arm on the 9 covered and the 6 product-feature gold 'yes' changes, taking the product-feature set as label_stats.py does, and reproduces covered 0.93 -> 0.52 and product features 1.0 -> 0.56 for baseline -> after.
  Fails when: the script is missing, errors, uses another split, or prints other numbers
- r2: The CLAUDE.md block's duty 1 and the first line of every okf-bundle rule copy's Decisions section open with 'When a choice meets this bar, write its draft record in the same change, without being asked:' followed by the bar sentence word for word; the block no longer holds 'Write one when you make such a choice'; the briefing says to write a draft decision unasked when a choice meets the bar and stays under 500 tokens; the same-bar-sentence test passes; the Antigravity copies are in sync.
  Fails when: the bar sentence changed, a surface does not open with the lead sentence, the block repeats the old clause, the briefing lacks it or passes its budget, or the sync check fails
