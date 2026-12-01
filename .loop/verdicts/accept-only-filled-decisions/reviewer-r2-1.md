---
type: verdict
title: 'Verdict: accept-only-filled-decisions reviewer round 2'
description: 'reviewer verdict for round 2 of accept-only-filled-decisions: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-01T10:32:37+00:00'
slug: accept-only-filled-decisions
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

f1 is fixed: the comment no longer promises a suggestion for a draft
already on the base. The fix touched only `unfilled_body` and one how-to
paragraph. Its new doc sentence overcorrects in one case: a filled draft
already on `main` does get a Commit suggestion when the diff shows its
status line, and the doc says it never does. That is f2, a plain wording
fix that does not need to come back.

## Checked

- Narrow scope: diffed the round 1 tree (802a4a4b) against the round 2 tree
  (8b37fe61, equal to the worktree's index tree). Only `action/agent.py`
  (`unfilled_body`, 1 line to 3) and
  `docs/how-to/accept-or-drop-draft-decisions-before-review.md` (1 line to
  3) changed. Nothing else moved.
- The wording against `suggest` in `action/agent.py`. An unfilled draft gets
  the comment when it has a hunk or is not on the base. Once filled, the
  `not missing` branch deletes the comment in every case. Then:
  - Added record (not on the base): its whole file is in the diff, so the
    status line sits in a hunk and the inline Commit suggestion posts.
    The comment and doc say so.
  - Base draft whose hunk misses the status line: nothing posts ("not this
    pull request's to accept"). The new text says to use `kmctl accept N`,
    so the false promise from round 1 is gone. f1 resolved.
  - Base draft whose hunk covers the status line: an inline suggestion
    posts (`test_suggest_base_draft_gets_a_suggestion_only_when_its_status_line_is_in_the_diff`
    and the `suggest` docstring say so). The comment's "otherwise accept it
    with `kmctl accept N`" is still true advice there. The how-to's "A draft
    that was already on `main` gets no suggestion" is false. That is f2.
- `uv run pytest -q tests/test_agent.py -k unfilled`: 5 passed, 109
  deselected.
- `uv run kmctl check`: "all checks passed".
- `loopctl gate stamp` from the worktree: result quoted in Notes.

## Findings

- f1 (resolved): `action/agent.py:1811-1813` now says the next run deletes
  the comment, posts the Commit suggestion only if the pull request adds the
  record, and otherwise names `kmctl accept N`. The how-to paragraph at
  lines 93-96 agrees. That matches `suggest` for the round 1 case.
- f2 (docs, non-blocking):
  `docs/how-to/accept-or-drop-draft-decisions-before-review.md:95-96` says
  "A draft that was already on `main` gets no suggestion". `suggest` posts
  one for such a draft when the pull request's diff shows its status line
  (see the test named above). Suggested wording: "A draft that was already
  on `main` gets one only when the diff shows its status line; otherwise
  accept it with `kmctl accept N`." The comment text in `unfilled_body` may
  stay as is, since `kmctl accept N` works in every case.

## Notes

- Gate stamp: re-run by me, lint, format, tests, integration and eval rows r1 to r3 all pass; "stamp green: ec63cb178274383179d5d0207b3abc4476f17b41d233d78e4e20ba4c7cfbf994", the fingerprint this round binds.
