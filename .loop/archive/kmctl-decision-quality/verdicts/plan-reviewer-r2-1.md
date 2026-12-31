---
type: verdict
title: 'Verdict: kmctl-decision-quality plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of kmctl-decision-quality: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-30T13:27:10+00:00'
slug: kmctl-decision-quality
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

Fail. The round 1 findings are resolved: the runner now uses only surfaces thin-cli keeps, the bar sentence is fixed, the revise turn brings the ref's check into the arm, and the drafts and touches are corrected. One new premise could skew both arms. The revise turn will fire on every baseline record, because a record file dropped into the scratch repository fails kmctl check's index check, which the writer cannot fix (p5). Also, O3's touches miss its test file and the results files (p6). Neither needs a rethink.

## Checked

- p1: `new_concept(root, kind, title, description, now=...)` exists in packages/kmctl/src/kmctl/concepts.py. kmctl-thin-cli keeps init, update, check, briefing, accept, mcp and doctor, and changes concepts.py only for messages. `kmctl init --path` and `kmctl briefing --path` run on a scratch git repository, and their output depends on the ref, not the day.
- p2: the fixed sentence matches kmctl-decision-bar's intent clause for clause: the four kinds of change, the "no code or lint already enforces it" clause, and "A product feature, or a detail of one, is not a decision by itself." Only the subject differs ("A decision record is written only when" against "an agent writes a decision record only when"), so decision-bar's O1 can ship it word for word. decision-bar's plan does not quote the exact text, so the match depends on its builder reading this plan. score.py's warning makes a drift visible.
- p3: kmctl-short-decisions puts `decision-length` in kmctl check and counts an untracked file as new, so caps reach the records in a scratch git repository. Then I ran it: init a scratch repository, add a decision file by hand, and `kmctl check` fails with `index ... not listed in .okf/decisions/index.md` (p5).
- p4: O1 drafts only for units with something to draft from; the test file is in O2's touches; no read-only inputs are in touches.
- Risk 1 still rests on spike:kmctl-decision-quality/1, which I checked in round 1.
- Problems, Goals and Outcomes match the prose. O5 is the one behaviour; O1 to O4 are support and cannot ship alone. The needs chains are right. Only the touches miss things (p6).

## Findings

- p1, p2, p3, p4: resolved, as listed under Checked.
- p5: the revise turn fires on index errors the writer cannot fix, so it changes the baseline records the plan says it leaves alone.
- p6: O3's touches miss the test file its checks need, and O1 to O4 miss the results files they write.

## Notes

The after-arm ticket's check needs this ticket's README test to cover every arm in results/, not only the baseline. Writing the test that way (one row per results/ARM/scores.json) avoids a test change in kmctl-decision-quality-after. See that ticket's verdict.
