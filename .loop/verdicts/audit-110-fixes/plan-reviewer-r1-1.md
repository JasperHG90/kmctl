---
type: verdict
title: 'Verdict: audit-110-fixes plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of audit-110-fixes: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-02T22:31:21+00:00'
slug: audit-110-fixes
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

Fail. The plan's approach works, but two facts are wrong. P1 and O1 say review_due has a bug it does not have (p1). The contract for the MCP reference names a `mentions` field that `check` does not return (p2). Both can be fixed by revising the plan. Neither means it has to be rethought.

## Checked

- `packages/kmctl/src/kmctl/review_due.py` `_page` and `kmctl.okf.field`: plain string items in `sources` are already read as resources. I ran `review_due` on this checkout, and it lists the three upgrade guides.
- `packages/kmctl/tests/test_review_due.py:266,297`: already covers a docs page with plain-path sources.
- `action/agent.py` `changed_pages` (501-506) and `pages_touched` (530-533): read only dict `resource`, so they have the bug, as the audit says.
- `packages/kmctl/src/kmctl/checks.py` `_field_problems`: accepts both forms.
- `packages/kmctl/src/kmctl/mcp_server.py:494-511`: `check` returns `fixed` and `findings`.
- `packages/kmaudit` `field` and `lines.py` `area()`: already treat plain strings as sources.
- The eval rows against the current tree.
- The 2.0 facts against the prose: two behaviour outcomes, no needs, fixes and touches match. The exception is review_due in O1 (p1).

## Findings

- p1 (premise): review_due already reads plain-path sources. Narrow P1 and O1 to action/agent.py, and drop or reword r1, which passes today.
- p2 (premise): `check` returns `fixed` and `findings`, not `mentions`. Fix the Intent and r3.

## Notes

The approach holds once these two facts are fixed. With review_due
removed, O1 is a small change to two loops in action/agent.py. They can
reuse a plain-string branch like the one in `kmctl.okf.field`. O2 is
independent text work, so the two outcomes split cleanly. Both are behaviours
with no `needs` between them, which is correct.

Not findings, for the builder: r3's `grep -qi renumber
.okf/architecture/overview.md` already passes today (3 matches, from the part
description), and 0034 already has a `## Corrections` heading. Those checks do
not prove the edits happened. The ADR 0066 grep and the `returns what` check
do. Note too that kmaudit's `lines.py` `area()` and its `field` already treat
plain-path sources as resources, so no other reader needs the fix.
