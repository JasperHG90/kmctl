---
type: verdict
title: 'Verdict: decision-record-template reviewer round 3'
description: 'reviewer verdict for round 3 of decision-record-template: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-04T10:00:05+00:00'
slug: decision-record-template
pass: reviewer
round: 3
body_schema: verdict/1
---

## Summary

The f6 fix holds. init's ADR 0001 now writes its **MUST** and **SHOULD** requirements as separate `- ` bullets after the decision prose, and the tutorial's sample writes its **MUST** as a bullet. test_init.py asserts a `- ... **MUST**` bullet in both places. The fix broke nothing nearby, and the stamp is green.

## Checked

- Gates: I ran `loopctl gate stamp` from the worktree. Every gate and row passed: "stamp green: 637ed468dbc6f15adb662a7afe4c2bd66d74bf1490804bb2771bf7c213ce78e3".
- scaffold.py lines 118-129: the Decision prose, then two bullets, each with one bold key word. ADR 0001 still passes unfilled() and the decision-length check (r9 green).
- get-started-with-kmctl.md lines 178-184: the sample's requirement is a `- ` bullet under ## Decision.
- test_init.py line 738 checks the init Decision section (cut between ## Decision and ## Consequences) for a line that starts with `- ` and holds **MUST**. Line 762 does the same for the tutorial's code block. Both would fail if the requirement went back into prose.
- Checklist test-output-colour: yes. The changed assertions read file contents, not CLI help or error output (test_init.py lines 738 and 762).
- Checklist cleanup-outside-tmp: yes. The changed test runs init under tmp_path and reads the repo's tutorial. It writes nothing outside tmp_path.

## Findings

- f6 resolved: scaffold.py lines 126-128 and get-started-with-kmctl.md line 184 now write the requirements as bullets, and test_init.py lines 738 and 762 enforce it.
- f1, f2, f3, f4, f5: resolved in round 2 and carried over unchanged. This narrow round did not reopen them, and the f6 fix does not touch them.
