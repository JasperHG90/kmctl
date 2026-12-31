---
type: verdict
title: 'Verdict: kmctl-cut-ceremony plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of kmctl-cut-ceremony: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-30T13:23:16+00:00'
slug: kmctl-cut-ceremony
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

Removing verify and making accept write `verified` are sound, and the code claims hold. One part of the design breaks, though: review due still compares a page that has a `verified` entry with its verification commit. Once verify is gone, nothing can clear such a page, and seven pages here are already stuck that way. The plan has to choose a baseline that an edit can move. Two smaller fact mismatches (a `fixes` entry and some missing `touches`) also need fixing for plan.split.

## Checked

- `verify.py` callers: `review_due.py:53` imports `outside_verify`, `summary.py:40` imports `_block` and `outside_verify`, `accept.py:17` imports `_PERSON`, `__init__.py:40` imports `verify_all`. `action/agent.py:763-842` builds the PR comment's `kmctl verify` command (covered by O6). kmaudit does not import it.
- `review_due.py`: the `unverified` reason (line 452), the summary reason (lines 440-444), and the history baseline (lines 285-297). Ran `kmctl review due` on main: 12 due, 4 for `unverified`, 7 verified pages due for source changed or edited after verification.
- `accept.py`: writes only the status line plus `append_log`, and defaults `--by` to git `user.email`. O3's change to `gh api user` and `verified` is new code with no blocker. drop-log-writes handles the shared `append_log` call for either order.
- depends_on `[]` is right. drop-summary-ack depends on this ticket because review_due imports `changed_concepts` from summary.py, and the summary reason goes here.
- No outcome is duplicated in drop-log-writes, briefing-ci-explainer or drop-summary-ack. The verify docs and CLI help lines for `summary ack` (`__init__.py:916`) stay until drop-summary-ack, which is fine.

## Findings

- p1: a page with a `verified` entry cannot leave review due once verify is gone. Seven are already stuck, and every accepted decision joins them on its first source change.
- p2: the summary reason's removal sits under P1, which does not cover it.
- p3: `touches` leave out the shared helper module and its callers, the audit tutorial, and `__init__.py` for the `Next:` line.

## Notes

The 25/8 figure in the plan is from earlier in the day; it was not re-derived.
