---
type: verdict
title: 'Verdict: renumber-lists-leftovers plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of renumber-lists-leftovers: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-02T21:17:13+00:00'
slug: renumber-lists-leftovers
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

The revised exclusion holds. After a merge, every line base holds about the kept record is
in base's version of its file, so comparing against `git show BASE:FILE` drops them all, not
just the record file and index entry. Lines that cite the moved record were written on the
branch and are not on base, so they stay. Before a merge, base's lines are not in the tree at
all, so the rule changes nothing there. No new risk could break the plan.

## Checked

- The `base` that `fix_decision_numbers` gets is the base branch tip (`origin/BASE` in
  action.yml and the documented local command), not the merge-base. So base lines added after
  the fork are in BASE:FILE. `decision_renumbers` already needs that ref to resolve, so the
  plan needs no new fetch.
- In the ci-renumber-comment worktree, `mv` builds mentions after it rewrites links (including
  "ADR OLD" in link labels, which covers the moved record's index entry) and renumbers the
  moved record's title and heading. So the moved record's own renumbered lines do not show up
  as noise. Its remaining body lines that say the old number are real leftovers.
- facts.json matches the prose: one behaviour outcome, O1, which fixes P1, with needs none.
  Its touches cover mv.py, the CLI, MCP, test_check.py and the two reference pages, all of
  which exist.

## Findings

- p1: resolved. The base-line exclusion (`git show BASE:FILE`) and the extra base page in the
  test cover what round 1 found.

## Notes

These are build details, not plan risks.

- Compare the full line against base's lines, not `Mention.text`, which is stripped and may be
  cut to an excerpt.
- A file missing from base (`git show` fails) means none of its lines are on base.
- A few false positives are possible, and the output flags them as lines to check by hand:
  a branch line that cites the kept record, or a base line edited after the CI merge commit
  when origin/BASE has moved on. A false negative is also possible: a branch line citing the
  moved record whose exact text already sits in the same file on base. It is rare.
- If a later move raises PartialRenumber, the mentions from earlier moves are lost (noted in
  round 1).
