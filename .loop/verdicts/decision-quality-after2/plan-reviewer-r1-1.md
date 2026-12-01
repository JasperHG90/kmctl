---
type: verdict
title: 'Verdict: decision-quality-after2 plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of decision-quality-after2: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-01T08:58:09+00:00'
slug: decision-quality-after2
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The mechanics hold. The scripts take `after2` as an arm name, the README test
handles a third arm through an `### After2 arm` heading, r1's context checks
catch a run at the wrong ref, and the bar sentence stays word for word, so
score.py will not warn. One premise is open (p1). The plan's fallback says a
flat result clears "the wording". But the after arm already had the timing
language, so a flat result clears only "without being asked". This depends on
how decision-recall-under-the-bar resolves its own p4.

## Checked

- Arm name: run_arm.py (`main`, `ARM REF`), match.py (`ARM`) and score.py
  (globs results/*/records.jsonl, or takes `[ARM ...]`) accept any name and
  write results/ARM/. The plan changes no script.
- README test: test_readme_reports_every_number_of_each_arm globs
  results/*/scores.json and looks for `### {arm.capitalize()} arm`, which is
  "After2 arm". test_readme_gives_the_after_arm_command pins only the after
  arm's command. A third arm needs no test change.
- r1: arm.json holds `ref`, `commit` and `samples`, so the samples comparison
  with baseline works. The grep for 'without being asked' and the
  `cmp` against after's context catch a run at a ref without A's change, which
  closes decision-recall-under-the-bar's old p2.
- score.py:293-302 warns when an arm's context lacks the gold bar sentence.
  A keeps DECISION_BAR word for word, so after2 is scored against the bar it
  was given.
- r2's `git diff --quiet main -- scripts ...` holds once A, which adds
  recall_split.py, is on main, as `depends_on` requires.

## Findings

- p1 open: the null-result branch rules out more than after2 tests, because
  the after arm's context already said to record "in the same change".

## Notes

If decision-recall-under-the-bar changes its sentence after its p4, r1's
`grep -q 'without being asked'` must follow the new wording.
