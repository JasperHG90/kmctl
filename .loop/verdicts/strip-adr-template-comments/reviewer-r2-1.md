---
type: verdict
title: 'Verdict: strip-adr-template-comments reviewer round 2'
description: 'reviewer verdict for round 2 of strip-adr-template-comments: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-07T11:47:01+00:00'
slug: strip-adr-template-comments
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

This was a narrow round. Both findings are fixed and the fix broke nothing near it. `without_comments` now removes exactly one space around an inline comment wherever the comment sits on the line. The stamp is green.

## Checked

- gate_stamp strip-adr-template-comments: green, fingerprint 39557c02. lint, format, tests and integration all passed. Row test counts: r1 8, r2 89, r3 36, r4 5, r5 5 plus `kmctl check`.
- Read the new inline branch of `without_comments`. When there is a space after the comment and the comment starts the line or has a space before it, the space after goes. Otherwise, when there is a space before the comment and the comment ends the line, the space before goes. `body[start - 1]` cannot index before the string, because `start == line_start` is tested first.
- Reran my round-1 edge-case script. `<!-- x --> bar` now gives `bar`. Two comments on one line, a comment spread over several lines, a comment at the start of the body, one at EOF, one between list items and a backtick inside a comment give the same output as before.
- The new parametrized test covers a comment at the start, the end and the middle of a line, and asserts the exact kept line between newlines.
- The whole-file test is now named `test_accept_changes_the_status_line_adds_one_verified_entry_and_drops_html_comments`, so r1's `-k html_comment` selects it. r1 now runs 8 tests.
- checklist test-output-colour: yes. The new test reads file bytes and matches no CLI text.
- checklist cleanup-outside-tmp: yes. The new test writes only under tmp_path.

## Findings

- f1: resolved. r1 now runs the whole-file equality test at packages/kmctl/tests/test_decision_accept.py:61.
- f2: resolved. accept.py's inline branch drops the space after a comment that starts the line, and the new parametrized test asserts it.
