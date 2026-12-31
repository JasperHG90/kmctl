---
type: eval
title: 'Eval: kmctl-decision-quality'
description: 'Definition of done for kmctl-decision-quality: 6 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T17:15:23+00:00'
slug: kmctl-decision-quality
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 6f1776f4ec44df4ef2d260a2eded29eadf3f3920a3c9f6d338131ae3c205f8c9
  at: '2026-11-30T17:15:23+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: select_units.py (named so it does not shadow the standard select module) picks 30 units from decision-gaps' units.jsonl in the stated category counts (10 positives that stay decisions, 8 product-feature positives, 4 labelled gaps, 4 labelled false alarms, 4 plain negatives), always including the units of ADRs 0014, 0023, 0042 and 0043, and a rerun writes the same sample.json; drafts.py writes one draft per unit that has something to draft from and none for the plain negatives.
  Fails when: the category counts differ, one of the four ADR units is missing, a rerun changes sample.json, or a plain negative gets a draft or a draftable unit gets none
- r2: The labelling page saves each kind of answer (record or not, corrected Decision sentence, 1 to 5 readability, judge-match field) to gold.json at once, marked human:, stores the bar sentence it showed, and resumes from a saved file.
  Fails when: an answer posted to the server on a temporary copy is not in gold.json, lacks the human: mark, the shown bar sentence is not stored, or a restart loses saved answers
- r3: run_arm.py builds an arm's context from a git ref through the rule file, kmctl init, kmctl briefing and the library new_concept with a fixed now and normalised generated fields, so a rebuild from the same ref gives the same bytes; it adds each written record through new_concept and gives the writer one revise call only when the ref's kmctl check reports findings on the record's own content.
  Fails when: two builds from the same ref differ, the runner calls kmctl new, a record without content findings gets a revise call, or a record over a cap on a fixture ref gets no revise call carrying the finding
- r4: score.py prints and writes to results/ARM/scores.json the bar precision and recall with Wilson intervals, the Decision match rate, length against the caps, shape compliance, readability, records per change and cost; it prints the judge's agreement with the operator and each readability candidate's Spearman rho, marks a metric unvalidated below 85% or 0.6, and warns when a ref's rule lacks the pinned bar sentence.
  Fails when: on fixture results any listed number is missing from the print or scores.json, a metric below its bar is not marked unvalidated, or a rule without the bar sentence gives no warning
- r5: The prototype README reports every number in each results/ARM/scores.json that exists and gives the after-arm command; the bundle passes kmctl check and strict OKF validation.
  Fails when: a number in scores.json is missing from the README, the after-arm command is missing, or kmctl check fails
- r6 (judgment): The gold labels (1) to (3) are the operator's: gold.json holds answers (1) to (3) for all 30 units and about 20 ratings, every one marked human:. (4), the judge-validation answers, may be the operator's or delegated by the operator; delegated answers are marked delegated:<model> for human:<login>, and the README says which part is whose and that judge agreement then measures the judge against the delegate. The baseline arm ran after (1) to (3) existed.
  Fails when: an answer in (1) to (3) is missing or not marked human:, a delegated (4) answer is not marked as delegated, the README does not say who labelled (4), or results/baseline/scores.json was produced before (1) to (3) existed
