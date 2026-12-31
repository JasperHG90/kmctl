---
type: verdict
title: 'Verdict: superseded-records-stand-out plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of superseded-records-stand-out: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-07T11:23:47+00:00'
slug: superseded-records-stand-out
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

The revised plan resolves all three round-1 findings, and I found no new risk that could break it. R1 and R2 stay settled by spikes 1 and 2.

## Checked

- p1: O7 and r5 now pin the rule's rendered line to 80 characters or fewer, which is about 20 tokens plus 1 for its newline. In round 1 I measured the worst-case briefing at 476 tokens, so the new total is about 497, still under the limit of 500. r5 fails if TOKEN_BUDGET changes, and the prose says to cut a ROUTING clause if the test still fails. That is enough.
- p2: r4 now says check still passes an index in the old flat order, and O4's checked-by says the same. This matches `_check_index` (checks.py:272), which checks only which entries are listed. No new CI failure reaches users.
- p3: O2's and O3's touches now include `.okf/decisions/0*.md`.
- r6 now also greps for a `> Superseded by` top line. The `_SUPERSEDED` regex (checks.py:143) does not match a line that starts with `> `. Records that supersede writes from now on will carry only the top line, so the regex has to change. O1's check that "the index marker still reads it" covers this, so it is building work, not a plan risk.

## Findings

- p1: resolved. The line is pinned to 80 characters, which fits the measured headroom, and the budget stays fixed.
- p2: resolved. Check does not fail on index order, and the eval agrees.
- p3: resolved. The touches now name the deprecated records.

## Notes

The format `> Superseded by` now appears only in r6 and the spike. Whoever builds O1 must make the `_SUPERSEDED` regex match it, or the index marker will drop off newly superseded records.
