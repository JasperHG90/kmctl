---
type: verdict
title: 'Verdict: decision-quality-after2 reviewer round 1'
description: 'reviewer verdict for round 1 of decision-quality-after2: fail.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-01T10:30:27+00:00'
slug: decision-quality-after2
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The run is sound: arm after2 ran at 59c2336e, which holds the new lead
sentence, and every number in the new section matches scores.json and
recall_split.py. The recall bullet reads the miss honestly. But two passages
claim more than the numbers show. The precision bullet states a gain as fact
that its own intervals do not support, and gets the record count wrong. The
Conclusion calls the rise caused by the change and picks one next lever
where the plan asks for a list. Both are r3 failures and need a second look,
so the verdict is fail.

## Checked

- Gates: `loopctl gate stamp` re-run from the worktree: lint, format, tests,
  integration, r1 and r2 all pass; "stamp green: cf76656c2041...b895e0".
- r1, re-run by hand: exit 0. All five after2 files exist and are non-empty.
  The context holds "When a choice meets this bar, write its draft record in
  the same change, without being asked:" at lines 106 and 218, ahead of the
  unchanged bar sentence, and differs from the after arm's context. Samples
  equal the baseline's. arm.json records commit 59c2336e, the landing of
  decision-recall-under-the-bar.
- r2, re-run by hand: exit 0 (11 passed, `git diff --quiet main` over
  scripts, gold.json, sample.json and drafts.json clean, `kmctl check` all
  passed). I read `test_readme_reports_every_number_of_each_arm`. It globs
  every `results/*/scores.json`, so it covers after2 with no edit, and it
  matches whole number tokens only within the arm's own section, so it
  asserts the row's fails_when.
- Every after2 number checked by hand against scores.json: precision 0.69
  [0.54, 0.81], recall 0.64 [0.5, 0.77], 42 records, 0.47 per change, body
  median 159.5, 0.0/0.0, description 19.0, 0.0/0.0, shape 0.55, match 0.28,
  agreement 0.72 over 36, readability 4.0, rho 0.67, Flesch 59.3, rho -0.18,
  20 ratings, $5.39. All match.
- `scripts/recall_split.py` prints "after2: covered 17/27 = 0.63, product
  features 12/18 = 0.67", which matches the split table. "Skips 10 of 27"
  is 27 - 17. The "90 samples, 0 unparsed, 0 revise calls" line matches
  records.jsonl under run_arm.py's own formulas.
- r3, judged:
  - The recall miss is stated plainly, with the overlapping interval
    ("even the rise may be noise"). Good.
  - The cost is recorded ($5.39). Good.
  - The match rate (0.28) is reported but kept out of the comparison. It
    even fell from 0.35, which the README does not use. Good.
  - ADR 0071 is a draft, as the README says.
  - The precision bullet and the Conclusion overclaim (f1, f2).
- No checklist lines were printed for this round.

## Findings

- **f1** (contract, blocking). Precision rose 0.62 to 0.69, but the
  intervals [0.46, 0.75] and [0.54, 0.81] overlap widely, and they are
  understated besides, as the README's footnote says. Recall's rise is also
  inside the noise. So "records more of the right changes, not more
  changes" is a hypothesis, not a finding. "The same number of records
  (42)" is wrong: the after arm wrote 41. "Both intervals are too narrow to
  call the precision gain certain" is muddled. Shape compliance has no
  interval. And the reason the gain is not certain is that the intervals
  overlap, not that they are narrow. A fair reading would be: precision
  0.62 to 0.69 and shape 0.29 to 0.55 on about the same number of records
  (42 against 41); the precision intervals overlap and are too narrow
  besides, so the gain may be noise.
- **f2** (contract, blocking). The Conclusion says the lead sentence
  "raised recall to 0.64", stated as cause. It should say recall was 0.64,
  short of 0.85, with an interval overlapping the after arm's. "The bar's
  own scope is the operator's next lever" picks a lever. The plan asks the
  README to list what is left untested for the operator to choose from, and
  the Read bullet does list two things (the bar's scope under ADR 0071, and
  how the writer reads "already enforced"). The Conclusion should keep both
  and leave the choice to the operator.
- **f3** (docs, not blocking). The front matter `description` still
  summarises two arms. Add after2's headline (recall 0.64, short of 0.85).

## Notes

The diff against main also shows .loop/ files and
packages/kmctl/tests/test_action.py. Those come from main moving on since
the branch point. They are not this ticket's work, which is the staged
README and results/after2/ only.
