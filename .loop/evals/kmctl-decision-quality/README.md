---
type: eval
title: 'Eval: kmctl-decision-quality'
description: 'Definition of done for kmctl-decision-quality: 6 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T13:31:35+00:00'
slug: kmctl-decision-quality
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: f2920d72c96a8e5bbbcb9962fc3e11c51b37588eb6c1c44e062aafd803e3e87a
  at: '2026-11-30T13:31:35+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: select.py picks 30 units from decision-gaps' units.jsonl in the stated category counts (10 positives that stay decisions, 8 product-feature positives, 4 labelled gaps, 4 labelled false alarms, 4 plain negatives), always including the units of ADRs 0014, 0023, 0042 and 0043, and a rerun writes the same sample.json; drafts.py writes one draft per unit that has something to draft from and none for the plain negatives.
  Fails when: the category counts differ, one of the four ADR units is missing, a rerun changes sample.json, or a plain negative gets a draft or a draftable unit gets none
- r2: The labelling page saves each kind of answer (record or not, corrected Decision sentence, 1 to 5 readability, judge-match field) to gold.json at once, marked human:, stores the bar sentence it showed, and resumes from a saved file.
  Fails when: an answer posted to the server on a temporary copy is not in gold.json, lacks the human: mark, the shown bar sentence is not stored, or a restart loses saved answers
- r3: run_arm.py builds an arm's context from a git ref through the rule file, kmctl init, kmctl briefing and the library new_concept with a fixed now and normalised generated fields, so a rebuild from the same ref gives the same bytes; it adds each written record through new_concept and gives the writer one revise call only when the ref's kmctl check reports findings on the record's own content.
  Fails when: two builds from the same ref differ, the runner calls kmctl new, a record without content findings gets a revise call, or a record over a cap on a fixture ref gets no revise call carrying the finding
- r4: score.py prints and writes to results/ARM/scores.json the bar precision and recall with Wilson intervals, the Decision match rate, length against the caps, shape compliance, readability, records per change and cost; it prints the judge's agreement with the operator and each readability candidate's Spearman rho, marks a metric unvalidated below 85% or 0.6, and warns when a ref's rule lacks the pinned bar sentence.
  Fails when: on fixture results any listed number is missing from the print or scores.json, a metric below its bar is not marked unvalidated, or a rule without the bar sentence gives no warning
- r5: The prototype README reports every number in each results/ARM/scores.json that exists and gives the after-arm command; the bundle passes kmctl check and strict OKF validation.
  Fails when: a number in scores.json is missing from the README, the after-arm command is missing, or kmctl check fails
- r6 (judgment): The gold labels are the operator's: gold.json holds answers (1) to (3) for all 30 units and about 20 ratings, then (4) for about 20 written records, every one marked human:, and the baseline arm has run against them.
  Fails when: gold.json is missing answers, any answer is marked by a model, or results/baseline/scores.json was produced before the labels existed
