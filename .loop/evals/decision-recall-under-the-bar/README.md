---
type: eval
title: 'Eval: decision-recall-under-the-bar'
description: 'Definition of done for decision-recall-under-the-bar: 2 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T08:56:29+00:00'
slug: decision-recall-under-the-bar
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 4ab0fecc8a7e16416e57fe948e7b2529a6adce56ec2fb68b436fa6088d8123fa
  at: '2026-12-01T08:56:29+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: scripts/recall_split.py prints bar recall per arm on the 9 covered and the 6 product-feature gold 'yes' changes, taking the product-feature set as label_stats.py does, and reproduces covered 0.93 -> 0.52 and product features 1.0 -> 0.56 for baseline -> after.
  Fails when: the script is missing, errors, uses another split, or prints other numbers
- r2: The CLAUDE.md block's duty 1 and the Decisions section of every okf-bundle rule copy hold the bar sentence word for word followed by 'When you make such a choice, write its draft record in the same change, without being asked.'; the briefing says to write a draft decision when a choice meets the bar; the briefing stays under 500 tokens; the same-bar-sentence test passes; the Antigravity copies are in sync.
  Fails when: the bar sentence changed, the timing sentence is missing from any surface, the briefing lacks it or passes its budget, or the sync check fails
