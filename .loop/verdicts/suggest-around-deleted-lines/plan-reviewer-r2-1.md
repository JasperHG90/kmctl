---
type: verdict
title: 'Verdict: suggest-around-deleted-lines plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of suggest-around-deleted-lines: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-06T16:13:59+00:00'
slug: suggest-around-deleted-lines
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

The revision answers both round 1 findings. The plan now keeps the existing gate: a record the pull request adds, or one whose status line the diff shows. A base draft whose status line is outside the diff still gets nothing, and r4 runs the test that pins this. The fallback has its own wording for a record set back to draft. Each split suggestion tells the author to batch both, and the how-to is in touches, checked by r5. The half-stale pair from round 1's note is now a stated rule with its own row (r3). No open risk could break the plan.

## Checked

- Read the revised plan, facts.json and eval rows r1 to r5, and my round 1 verdict.
- Read suggest, diff_ranges, changed_lines, has_current, bot_comments, suggestion_body and file_comment_body in action/agent.py. The current gate is: the whole range inside one hunk gives a suggestion, otherwise an added record gets a file comment, otherwise nothing. The plan keeps the last two branches and adds the split plus a draft-back fallback for records whose status line is in the diff.
- Read test_suggest_base_draft_gets_a_suggestion_only_when_its_status_line_is_in_the_diff and test_suggest_second_run_posts_nothing_and_an_outdated_comment_is_reposted. The first is still met under the stated gate.
- Read the how-to: step 2 says to click Commit suggestion, and r5 checks that it gains the batch case.
- Facts: one behaviour outcome that can ship alone, fixes P1, goal G1, no needs. Touches now name agent.py, the tests and the how-to, which matches the prose.

## Findings

- p1: resolved. The Intent section names the records covered and cites the base-draft test. r2 limits the fallback to a record whose status line is in the diff and requires wording that does not say the pull request adds it.
- p2: resolved. The split suggestions tell the author to batch them (r1 checks this), and the how-to is in O1's touches with r5.

## Notes

A builder detail, not a plan risk: the existing test test_suggest_second_run_posts_nothing_and_an_outdated_comment_is_reposted expects the outdated single suggestion to stay after a repost (two comments). So the r3 rule (current only when every comment is current, and stale ones removed) must apply to the split pair only, or a lone suggestion would repost on every run. The builder should also decide whether a still-current half is kept or reposted, so a half-stale pair does not leave a duplicate. One way is to give each split suggestion its own mark. All split ranges are one head-side line, so none can hold a deleted row. Added records never need the split, because all their lines are added.
