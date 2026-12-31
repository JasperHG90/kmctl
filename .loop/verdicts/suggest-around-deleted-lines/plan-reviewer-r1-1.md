---
type: verdict
title: 'Verdict: suggest-around-deleted-lines plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of suggest-around-deleted-lines: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-06T16:12:01+00:00'
slug: suggest-around-deleted-lines
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The diagnosis holds and the approach works. On Leo#7 the posted comment is side RIGHT, lines 9 to 14, and its diff_hunk has `-verified:` and its entry between head lines 13 and 14. So the cause is deleted rows inside a RIGHT range, as the plan says, not the LEFT anchoring the issue guessed. accepted_text changes only the status line and adds the verified entry at the end of the front matter, so each edit after the split is one line (a pure insertion takes the line before it). A one-line range on the head side cannot hold a deleted row. Two gaps remain: the plan does not say which records the kmctl accept fallback applies to, which makes r2 contradict r4 and an existing test; and the scope leaves out the how-to that tells authors to click Commit suggestion once.

## Checked

- Read the plan, facts.json, eval rows r1 to r4, and issue #134.
- Fetched the Leo#7 review comment: side and start_side RIGHT, original_line 14, a range running from status: draft to related: [], with the deleted verified block between them.
- Read suggest, changed_lines, diff_ranges, has_current, bot_comments and file_comment_body in action/agent.py, and accepted_text in packages/kmctl/src/kmctl/accept.py (it edits status and appends the verified entry; every other byte stays).
- Read the existing suggest tests, especially the base-draft test that expects nothing posted when the status line is outside the diff, and the how-to page for accepting drafts.
- Facts: one behaviour outcome, fixes P1, goal G1, no needs. These match the prose except for touches (p2).

## Findings

- p1: Once the 'whole range inside one hunk' test is gone, the plan must state the gate that keeps drafts already on the base, whose status line the pull request does not touch, from getting a comment. Otherwise r2 (fall back whenever an edit is outside the diff) conflicts with r4 and test_suggest_base_draft_gets_a_suggestion_only_when_its_status_line_is_in_the_diff. The existing file comment's wording ('a draft decision this pull request adds') is also wrong for a base record set back to draft.
- p2: Authors now have to batch two suggestions. The how-to's step 2 and the suggestion body tell them to click Commit suggestion, and committing just one leaves a half-accepted record. The docs page belongs in O1's touches.

## Notes

No spike is needed. The plan assumes GitHub commits a batch of one-line RIGHT-side suggestions on added or context lines that sit next to deleted rows, which is standard GitHub behaviour, and the operator sees it on a real pull request (seen by: operator). An edge case for the builder: has_current is true while any one of the split comments is current, so if one goes outdated and the other stays current, the outdated one is never reposted. r3 covers only the all-current case.
