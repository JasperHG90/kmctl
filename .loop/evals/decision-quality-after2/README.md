---
type: eval
title: 'Eval: decision-quality-after2'
description: 'Definition of done for decision-quality-after2: 3 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T08:59:13+00:00'
slug: decision-quality-after2
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 93214e2b735f0fcdb1a9bba7807214f12506bfd93bcf352b326e7403756cc168
  at: '2026-12-01T08:59:13+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: Arm after2 ran at a commit that holds the lead sentence: results/after2/ holds context.md.txt, records.jsonl, matches.jsonl, scores.json and arm.json; its samples equal the baseline's; its context holds 'without being asked' and differs from the after arm's.
  Fails when: a file is missing, the samples differ, the context lacks the timing sentence, or it equals the after arm's context
- r2: The README reports every after2 number beside the baseline and after arms; scripts, gold and sample files are unchanged; kmctl check passes.
  Fails when: an after2 number is missing from the README, a script or gold/sample/drafts file changed, or kmctl check fails
- r3 (judgment): The README reads after2 honestly: whether recall reached 0.85 with precision at least 0.62 and no body over 400 words, and if not, only that leading with the instruction is not enough, listing what is left untested for the operator; cost recorded; the unvalidated judge kept out of the comparison.
  Fails when: the README claims a recovery the numbers do not show, hides a miss, concludes more than a flat result shows, omits the cost, or uses the unvalidated match rate to compare
