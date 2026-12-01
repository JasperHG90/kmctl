---
type: verdict
title: 'Verdict: accept-only-filled-decisions reviewer round 1'
description: 'reviewer verdict for round 1 of accept-only-filled-decisions: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-01T10:16:35+00:00'
slug: accept-only-filled-decisions
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks. `unfilled` finds empty sections and
uppercase TODO, TBD and FIXME outside code. `accepted_text` refuses on it,
so all three accept routes refuse. The MCP `_ask` refuses before any dialog
shows. `suggest` posts, edits and deletes one marked comment and removes a
stale suggestion. `kmctl check` reports `decision-unfilled` in the
`decision-length` scope. Gates and all three eval rows are green. One
non-blocking finding: the unfilled comment's text promises a suggestion that
one edge case never posts.

## Checked

- Gates: re-ran `loopctl gate stamp` from the worktree (result quoted in
  Notes).
- Row r1: ran the command, 16 passed. Mutations in a scratch copy:
  dropping the code-span blanking failed the wrapped-span and the
  TODO-in-code accept tests. Removing the `_ask` refusal, run through a
  wrapper `kmctl` binary because the MCP tests start the server as a
  subprocess, failed both `test_accept_elicit_refuses_an_unfilled_record_without_asking`
  cases on `seen == []`. The tests assert the row's fails_when.
- Row r2: ran the command, 5 passed. Changing the edit comparison to compare
  whole bodies, link line included, failed
  `test_suggest_unfilled_comment_is_edited_when_what_is_missing_changes`, so
  the ignore-the-link logic is tested. The outdated case is parametrized and
  the stale-suggestion case is tested. Both points in the plan review's notes
  are handled.
- Row r3: ran the command, 4 passed, then `kmctl check`: "all checks passed".
  `test_unfilled_every_record_in_this_repository_is_filled` runs `unfilled`
  on every record (75 on disk) and expects none.
- Edge cases, probed directly: a code span wrapped across lines, a lowercase
  `todo`, `TODOS`/`MYTODO`, a TODO in the front matter, a `## Decision`
  heading inside a fence and a missing section all give nothing. A span that
  crosses a blank line is not a span, so its TODO counts. A section with
  only an HTML comment is empty. CRLF works. A stray backtick pairs as
  CommonMark pairs it.
- Choice 1 (TODO inside an HTML comment counts): sound. The plan excludes
  only code, and a hidden TODO is still unfinished work. The docs say
  "outside code", which agrees.
- Choice 2 (post only where a comment would go): the code posts when the
  record has any hunk or is new. That is a bit wider than where a
  suggestion would go, because a base draft with a body-only hunk now gets a
  comment. The docstring says "adds or changes", which matches the code.
  The broader scope is fine; its text is f1.
- Choice 3 (`fill()` in fixtures): read each use. It only writes a line into
  a section that `unfilled` calls empty, and runs before the assertions that
  need a valid record. No assertion was removed or loosened. `_sized` padding
  moved from 6 to 8 to cover the two new words, so the length-cap counts
  stay exact (the decision-length tests pass). In the MCP `_make_repo`, the
  Decision section already holds SENTENCE, so the quoted sentence does not
  change.
- Choice 4: `test_new_decision_short_shape_template_counts_no_words` still
  asserts no `decision-length` finding at any level. It now also asserts
  that the only error is `decision-unfilled`, which is stricter than the old
  exit-code-0 check, not weaker.
- The import inside `check_unfilled_decisions` is sound. `kmctl.accept`
  imports `kmctl.supersede`, which imports `section_index` from
  `kmctl.checks` at module level, so a top-level import in checks would
  raise ImportError on a partial module.
- `_ask` reads `root / rel`. `rel` is relative to the root that
  `_record_text` used, and `_record_text` has already decoded the file.
- Consistency: action.yml, commands.md, decision-records.md, mcp-tools.md,
  the how-to pages and the docstrings in accept.py, checks.py and
  mcp_server.py agree with the code, apart from f1.

## Findings

- f1 (docs, non-blocking): `unfilled_body` ends "The next run deletes this
  comment and posts the suggestion", and
  docs/how-to/accept-or-drop-draft-decisions-before-review.md says the same.
  Take a draft already on the base whose diff has a hunk that does not
  cover its status line. It gets the unfilled comment. Once filled, the
  comment is deleted and suggest prints "not this pull request's to accept"
  instead of posting a suggestion. Fix either the wording ("posts the
  suggestion when this pull request adds the record", or similar) or the
  post condition. A plain fix is enough.

## Notes

- Gate stamp, re-run by me: lint, format, tests, integration and eval rows
  r1 to r3 all pass; "stamp green: 5c23ee7771fa1f2a8225637947ed21b4bc3e0e5785e81cf4ccd96e3a95dc3e00".
- `unfilled` treats an unclosed fence as code to the end of the document,
  as CommonMark does, so a TODO after an unclosed fence is not counted. A
  section holding only a `###` heading counts as filled. Both edge cases are
  acceptable.
