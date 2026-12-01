---
type: verdict
title: 'Verdict: decision-recall-under-the-bar reviewer round 1'
description: 'reviewer verdict for round 1 of decision-recall-under-the-bar: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-01T09:23:48+00:00'
slug: decision-recall-under-the-bar
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks. The new lead sentence sits ahead of the unchanged bar sentence in the block's duty 1 and in all three okf-bundle rule copies. The briefing's `new` entry says to write a draft decision unasked. `recall_split.py` reproduces 25/27 = 0.93 to 14/27 = 0.52 and 18/18 = 1.0 to 10/18 = 0.56. `label_stats.py` prints the same bytes as before. One small docs gap: the README's command block does not list the new script. It is not blocking, so the label is fix.

## Checked

- Gates: `loopctl gate stamp` from the worktree gave lint, format, tests, integration, r1 and r2 all pass, "stamp green: e820b61cd4fbd7d7b34929c453e9f676e2841b3c71399a2a98c8509e0a55d209".
- r1: `test_recall_split_reproduces_the_covered_and_product_feature_recall` runs the script as a subprocess and checks the header line and the full baseline and after lines by arm name, so wrong numbers or a wrong split fail it. I also ran the script by hand and got the same output. Its hit rule (`revised is not None`, hit when `revised` is non-empty) matches `score.py:212-215`.
- r2: I listed the 8 selected tests. The new tests check that the first line of each copy's Decisions section is exactly the lead sentence and that the flattened section starts with lead plus `DECISION_BAR`. They also check that the block holds `1. {LEAD} {BAR} Write it with the \`new\` tool`, that "Write one when you make such a choice" is gone and that "without being asked" appears once, and that the briefing holds the new `new` entry. The existing bar-sentence, same-bar (which bans "record each choice") and token-budget tests still run. The sync check and `kmctl check` pass.
- Bar sentence: the diff adds no change to any bar line. `DECISION_BAR` in helpers.py is unchanged, and the how-to and the prototype's `BAR` are untouched. No banned phrase appears.
- label_stats.py: I ran it in the worktree and on main (the primary checkout's scripts equal main's). `cmp` says the outputs are identical, 14 lines. `is_product_feature` keeps the same logic. `bool()` only changes a match object to True in a boolean context.
- Hash repin: `OLD_RULES["okf-bundle"]` pins the shipped body, which `test_package_rules_apply_to_the_old_globs_with_the_old_bodies` and the bar test check. The new hash passes against the new body. The comment above it adds a line naming this ticket and its reason, as earlier entries do for their ADRs. The only body change is the one added line, so the repin is honest.
- Rule copies: the one added line is in the claude and antigravity package copies and in `.claude/rules/okf-bundle.md`. `OKF_BUNDLE_COPIES` covers all three. The sync script reports no drift.
- Tests not weakened: the test-file diffs only add lines. No assertion was removed or loosened.
- Briefing cuts: the estimate is 477 of 500 tokens on this repo. Dropping "each with a generated README.md" loses nothing an agent needs. The same line still says "fix writes indexes; never edit one", block duty 4 says never to edit a folder README.md index, and the docs-layout rule covers it. "handoffs/ where work stopped" and "mv, supersede" keep their meaning. "candidates changes no decision covers" drops the old "may". That is close to the tool's own docstring ("changes since the newest decision record that may hold an unrecorded decision") and just as clear, so it is acceptable. No user doc quotes the cut wording, only frozen arm captures under results/.

## Findings

- f1 (docs, not blocking): `.okf/prototypes/decision-quality/README.md` adds `recall_split.py` as item 8, and the Read section now cites it. The reproduce block at line 125, which lists `label_stats.py`, does not have a `python3 .okf/prototypes/decision-quality/scripts/recall_split.py` line. Add it.

## Notes

The duty 1 sentence starts with "this bar" before the bar is stated, with a colon leading into it. The signed plan chose this wording on purpose, and it reads fine.
