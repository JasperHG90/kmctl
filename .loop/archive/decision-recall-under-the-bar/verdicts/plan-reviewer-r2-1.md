---
type: verdict
title: 'Verdict: decision-recall-under-the-bar plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of decision-recall-under-the-bar: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-01T08:57:53+00:00'
slug: decision-recall-under-the-bar
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

p1, p2 and p3 are settled. The bar sentence stays word for word, the timing
sentence passes every ban list, the measurement now lives in
decision-quality-after2, and the Outcomes facts match the prose. One new
premise risk is open (p4). The after arm's context already told the writer to
record a decision "at the moment it is made, in the same change" and to
"Write one when you make such a choice". So the timing sentence mostly repeats
text the after arm already had. It does not address what actually changed from
the baseline: the block's imperative lead became a restrictive one. The plan
needs a revision, not a rethink, and no split.

## Checked

- Ban lists: test_apm_package.py:345-352 bans "record each choice" (lowercased)
  in every okf-bundle copy, the how-to and the block. test_init.py:342-351 bans
  "Record each choice as a decision" and "one record per choice" in the block
  and "record each choice" in init's output. test_briefing.py:65 bans "records
  each choice" and pins the decisions/ line. The timing sentence and the
  planned briefing `new` entry match none of these. DECISION_BAR (helpers.py:26)
  is unchanged, so score.py's bar-in-context warning will not fire.
- r2's `-k` selectors: `bar_sentence` and `decision_bar` pick the existing
  pins in all three test files, and `draft_unasked` names the new tests.
- Outcomes: O1 (script, fixes P2) and O2 (wording, fixes P1) each ship alone
  with `needs: none`, and the touches cover the surfaces the prose names.
- The after arm's context: `grep` on results/after/context.md.txt and
  results/baseline/context.md.txt finds the rule's "at the moment it is made,
  in the same change" in both, and the block's "Write one when you make such a
  choice" right after the bar in after. That is where p4 comes from.

## Findings

- p1 resolved: the bar stays, ADR 0071 stays, and no ban is tripped.
- p2 resolved: the measurement moved to decision-quality-after2, which checks
  that its context holds the new sentence.
- p3 resolved: `fixes` and touches now match.
- p4 open: the timing the plan adds was already in the after arm's context, so
  the stated cause and the fix do not fit the evidence.

## Notes

recall_split's test should pin the baseline and after numbers by arm name,
not the whole output. Otherwise the after2 results from decision-quality-after2
will break it.
