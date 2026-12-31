---
type: verdict
title: 'Verdict: decision-recall-under-the-bar plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of decision-recall-under-the-bar: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-01T08:54:36+00:00'
slug: decision-recall-under-the-bar
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach can work. run_arm.py builds the writer's context from the exact
surfaces O2 changes, the scripts take a new arm name unchanged, and r1's
split reproduces from the committed results. The plan fails on one premise:
it does not say how the new "record each choice ..." lead fits ADR 0071 and
the tests that pin the bar sentence and forbid that phrase (p1). Two more
gaps: after2 can silently measure the old wording when O2 is not committed
first (p2), and the Outcomes facts miss a file and misstate `fixes` (p3).
None of this needs a rethink, and no split is needed.

## Checked

- What the writer sees: run_arm.py `build_context` reads
  packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md from
  a worktree of REF, and the CLAUDE.md block and briefing from that tree's
  `kmctl init` / `kmctl briefing`. So O2's changes to scaffold.py, briefing.py
  and the Claude rule copy reach the writer. The Antigravity copy and
  .claude/rules/okf-bundle.md do not reach it, which is fine because they are
  kept in sync. The catch is that it reads a worktree, never the working copy
  (p2).
- Pre-epic wording: `git show 798deb38:packages/kmctl/src/kmctl/scaffold.py`
  duty 1 is "Record each choice as a decision when you make it: `kmctl new
  decision ...`". The current duty 1 leads with "A decision record is written
  only when ...". The plan quotes both correctly. Baseline arm.json is at
  798deb38.
- r1's numbers: from gold.json, sample.json and each records.jsonl, using
  score.py's counting on the 15 gold "yes" changes, with product-feature
  changes {11, 12, 14, 15, 16, 24} as in the README and label_stats.py:
  baseline covered 25/27 = 0.93, product 18/18 = 1.0; after covered
  14/27 = 0.52, product 10/18 = 0.56. These reproduce.
- A third arm: run_arm.py, match.py and score.py take any ARM name and
  write results/ARM/. score.py scores every results/*/records.jsonl.
  No change is needed.
- The README test: test_readme_reports_every_number_of_each_arm globs
  results/*/scores.json and needs a "### After2 arm" section
  (`arm.capitalize()`) that holds every number in after2's scores.json. No
  test change is needed, only that heading. test_readme_gives_the_after_arm_command
  pins the after arm's command only.
- Briefing budget: a fresh `kmctl init` repo's briefing is 486 of 500
  estimated tokens, so the order has to replace text, for example the
  "decisions/ records choices on how the team builds that no lint
  enforces" line, rather than add a line. The plan's constraint covers this,
  and building will settle it.

## Findings

- p1: the new lead order collides with ADR 0071 and the DECISION_BAR /
  "record each choice" pins in test_apm_package.py and test_init.py. The
  plan must say whether the bar sentence stays word for word, and how the
  ADR changes.
- p2: run_arm.py reads REF from a worktree, so after2 needs O2 committed
  first. Nothing checks that after2's context holds the new wording.
- p3: O1's `fixes: P1` is wrong for a measurement script. O2's touches miss
  test_init.py and the ADR, and O3's touches miss arm.json and context.md.txt.

## Notes

The plan says recall_split.py reads gold.json, sample.json and records.jsonl,
but none of them marks change 24 as a product feature. label_stats.py gets
it from the decision-gaps labels (GAPS, FEATURE_NOTE). The script should
reuse that rule, or the split will be 5 and 10 rather than 6 and 9.
Precision on a subset of gold "yes" changes alone is always 1.0, so
"precision per split" only means something over the whole set. Building
will settle both.
