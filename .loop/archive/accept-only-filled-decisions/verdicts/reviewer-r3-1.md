---
type: verdict
title: 'Verdict: accept-only-filled-decisions reviewer round 3'
description: 'reviewer verdict for round 3 of accept-only-filled-decisions: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-01T10:54:40+00:00'
slug: accept-only-filled-decisions
pass: reviewer
round: 3
body_schema: verdict/1
---

## Summary

f2 is fixed. The how-to now says a draft already on `main` gets a Commit
suggestion only when the diff shows its status line, and otherwise names
`kmctl accept N`. That matches `suggest`, its test and its help text. The
round changed that one sentence and nothing else. The change passes.

## Checked

- Narrow scope: diffed the round 2 tree (8b37fe61) against the worktree's
  index tree (46a2b15e). One file changed,
  `docs/how-to/accept-or-drop-draft-decisions-before-review.md`, lines 95-97,
  two insertions and one deletion. No code or test moved.
- The new sentence against `suggest` in `action/agent.py` (about lines
  1955-1977): an inline suggestion posts when the status-line change falls in
  a hunk, whatever the base holds; a file comment posts for an added draft
  outside the hunks; a base draft outside the hunks gets nothing. The
  sentence describes exactly the first and third cases for base drafts.
- The test
  `test_suggest_base_draft_gets_a_suggestion_only_when_its_status_line_is_in_the_diff`
  (tests/test_agent.py:2544) asserts both halves: no comment when the edit is
  far from the status line, and an applied suggestion equal to
  `accepted_text` when the edit touches it. The `suggest` subcommand help
  (agent.py:2200) uses the same wording.
- `uv run kmctl check`: "all checks passed".
- `loopctl gate stamp` from the worktree: result quoted in Notes.

## Findings

- f1 (resolved): fixed in round 2; `unfilled_body` at
  `action/agent.py:1811-1813` is unchanged this round and still correct.
- f2 (resolved):
  `docs/how-to/accept-or-drop-draft-decisions-before-review.md:95-97` now
  reads "A draft that was already on `main` gets one only when the diff
  shows its status line; otherwise accept it with `kmctl accept N`." This
  agrees with `suggest` and its test.

## Notes

- Gate stamp: re-run by me; eval rows r1 to r3 pass and it ends "stamp green: ea5329c35978b68266a405f5e90bfeb2b366ee6464936342447260ffb4f11579".
