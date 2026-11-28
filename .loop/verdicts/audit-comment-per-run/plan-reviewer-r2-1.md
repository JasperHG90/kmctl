---
type: verdict
title: 'Verdict: audit-comment-per-run plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of audit-comment-per-run: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-28T17:49:38+00:00'
slug: audit-comment-per-run
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

Both round 1 findings are fixed, and no open risk could break the plan. With the needs reversed, previous is fixed before publish starts posting a new comment per run. Hiding only the predecessor means no comment is minimized twice in normal use, and since a failed hide leaves publish green, even the odd case cannot turn the job red.

## Checked

- The revised plan's Intent, Outcomes and needs: O2 needs none, O1 needs O2, O3 needs both. This matches how the work really depends: previous picking the last marker match is harmless on its own, and publish posting new comments depends on it.
- Hiding only the predecessor: publish lists comments before it posts, so the newest earlier match is the comment the previous run posted and left visible. Two cases can leave extra comments: a run whose hide failed leaves an older comment visible, and a person may have hidden the predecessor by hand. In the first case the plan accepts the extra comment as noise. In the second, a repeated minimize can at worst warn, because a failed hide exits 0. A run that posts nothing (a failed audit, or a first empty run) leaves the predecessor unchanged, which is correct.
- Eval rows: r1 now covers the third run and the failed minimize. r2 to r6 are unchanged from round 1 and still match the checked-by lines.
- Round 1 checks still hold: spike 1 settles the permission risk, the settle step reads the audit job's result and not publish's, the run link stays last in the body, and ADR 0062 is free.

## Findings

- p1: resolved. O1 now needs O2.
- p2: resolved. Only the predecessor gets hidden, and a failed hide warns and exits 0.

## Notes

None of these block. A person who pastes the raw marker at the very start of their own comment would still match. Checking that the author is a bot would close that.
