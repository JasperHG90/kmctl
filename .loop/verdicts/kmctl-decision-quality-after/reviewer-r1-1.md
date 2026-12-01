---
type: verdict
title: 'Verdict: kmctl-decision-quality-after reviewer round 1'
description: 'reviewer verdict for round 1 of kmctl-decision-quality-after: fail.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-01T01:21:06+00:00'
slug: kmctl-decision-quality-after
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The after arm ran as planned at 27305dd4, with the same 90 samples as the
baseline. Every README number matches both arms' scores.json. No script, gold
label or rule changed. Cost is recorded for both arms, the whole-epic scope is
stated, and the unvalidated Decision match rate is left out of the comparison.
The length win and the recall loss are both stated plainly. One part of r4
does not hold: the README's guess about why recall fell is contradicted by
data the ticket already has (f1). That guess also shapes the follow-up's
plan, so the fix needs another look. There is also one small wording fix (f2).

## Checked

- Gates: `loopctl gate stamp` from the worktree gave lint, format, tests and
  integration all passing, plus eval rows r1, r2 and r3 passing.
  Result: `stamp green: 6cf037daa51eb07515df3e15ad243e66dfc6671db7cfe04508c669649deee0f8`.
- r1, r2 and r3 re-run by hand: all exit 0, and `uv run kmctl check` says
  "all checks passed". The change is staged, not committed, so
  `git diff main...HEAD` is empty. I read `git diff --cached` and the
  working tree against main. r3's `git diff --quiet main -- ...` compares
  against the working tree, so it covers the staged files. I also ran the same
  check over `.claude`, `.apm` and `src`: no change.
- r2 test strength: `test_readme_reports_every_number_of_each_arm` globs every
  `results/*/scores.json`, looks for each number in that arm's
  `### X arm` section, and has a negative test
  (`test_readme_check_finds_a_missing_number`). It asserts the row's
  fails_when.
- Numbers: I compared every value in results/after/scores.json and
  results/baseline/scores.json with the README table by hand. All 30 match.
  "1 revise call" matches records.jsonl: 1 of 90 samples had findings, a
  203-word body. arm.json records commit 27305dd4 and samples 3.
- r4 (judgment):
  - Whole-epic scope is stated in the After arm intro.
  - Cost is $6.46 / $5.42.
  - Length is reported as fixed (true).
  - Precision is reported as "barely moved, intervals overlap" (true, not
    claimed as a win).
  - Recall fell, and has the follow-up decision-recall-under-the-bar.
  - Shape compliance is 0.29. It did not get worse (0.0 before), but it got
    a follow-up anyway: decision-shape-compliance.
  - Flesch fell 61.6 to 58.3, but it was already dropped (rho -0.18).
  - Decision match is marked unvalidated and kept out of the comparison.
  - Both follow-up stubs exist in the primary checkout, as draft plans with
    empty eval rows.
  - The recall guess is labelled "not measured yet". I measured it from
    results/gold.json, sample.json and both records.jsonl, using score.py's
    rule (a sample writes when `revised` is non-empty). The data refute the
    guess. See f1.
- No checklist lines were printed for this round.

## Findings

- f1 (premise, blocking): README line 308 and the Conclusion's framing. Using
  score.py's counting rule, recall on gold-yes samples is:
  baseline 1.0 on the 6 flagged changes (11, 12, 14, 15, 16, 24) and 0.93 on
  the other 9; after 0.56 and 0.52. The drop does not depend on the
  product-feature labels. The README should either say this, with the
  analysis as a committed script in the prototype, or drop the label
  explanation. It should not keep a guess the data already refute. Adding a
  script under scripts/ would break r3, so the cleanest fix is to drop the
  guess and say the cause is unknown. The follow-up stub
  .loop/plans/decision-recall-under-the-bar/README.md (primary checkout) has
  the same premise and its success line leans on relabelling. Correct it
  too, so it looks first at why the writer skips changes the bar covers.
- f2 (docs, not blocking): move "Readability held at 4" out of the
  "Not used to compare" bullet, or say it is validated and unchanged.
