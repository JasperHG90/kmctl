---
type: eval
title: 'Eval: kmctl-decision-quality-after'
description: 'Definition of done for kmctl-decision-quality-after: 4 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T23:44:27+00:00'
slug: kmctl-decision-quality-after
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: a0dd2d12c40124ca6b915ceb35812fc1dd7790b9587f2142a783e08c77d2d80d
  at: '2026-11-30T23:44:27+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: The after arm ran on the post-epic rules: results/after/ holds context.md.txt, records.jsonl, matches.jsonl, scores.json and arm.json, with the same sample count as the baseline arm and a commit that contains kmctl-short-decisions' caps.
  Fails when: any of those files is missing, arm.json's samples differ from the baseline's, or its commit does not contain the short-decisions merge
- r2: The prototype README reports every number in each arm's scores.json, the after arm beside the baseline, and kmctl check passes.
  Fails when: a number in results/after/scores.json or results/baseline/scores.json is missing from the README's arms section, the after-arm section still says pending, or kmctl check fails
- r3: The ticket changes no rule, gold label or script: the scripts, gold.json, sample.json and drafts.json are byte-identical to main's.
  Fails when: git diff against main shows a change under scripts/ or to gold.json, sample.json or drafts.json
- r4 (judgment): The README says the after arm measures the whole epic's writing context at that ref, records both arms' cost, names each metric that got worse with a follow-up ticket for it, and reads the result honestly (judge agreement unvalidated stays marked unvalidated).
  Fails when: the README claims an improvement the numbers do not show, a worse metric has no follow-up ticket, the cost is missing, or an unvalidated metric is presented as validated
