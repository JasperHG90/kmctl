---
type: eval
title: 'Eval: decision-recall-under-the-bar'
description: 'Definition of done for decision-recall-under-the-bar: 4 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T08:51:35+00:00'
slug: decision-recall-under-the-bar
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 14d638f0cb9d4783e96d9f4921b263ddb38339b0a0a55d04b0745119cabc3936
  at: '2026-12-01T08:51:35+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: scripts/recall_split.py prints bar recall and precision per arm on the 9 gold 'yes' changes the bar covers and the 6 product-feature ones, reproducing covered 0.93 -> 0.52 and product features 1.0 -> 0.56 for baseline -> after.
  Fails when: the script is missing, errors, or prints other numbers for the baseline and after arms
- r2: The CLAUDE.md block's duty 1, both okf-bundle rule copies' Decisions section and the briefing each lead with recording each team-level choice as a draft when it is made, then give the bar as what to skip; the briefing stays under 500 tokens; the Antigravity copies are in sync.
  Fails when: any of the three surfaces leads with the limit, omits 'draft', the briefing budget test fails, or the sync check fails
- r3: A third arm, after2, on the new wording, ran with the baseline's samples, writer and judge, and the README reports it beside baseline and after; kmctl check passes.
  Fails when: results/after2/scores.json is missing, its samples differ from the baseline's, a number of it is missing from the README, or kmctl check fails
- r4 (judgment): after2's bar recall is at least 0.85 and its bar precision at least 0.62, with no body over 400 words; or, if not, the README says the wording is not the cause and names the next lever for the operator.
  Fails when: recall or precision misses its bar and the README claims success, or the README hides the miss
