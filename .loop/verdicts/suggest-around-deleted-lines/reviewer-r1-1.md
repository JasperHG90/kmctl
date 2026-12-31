---
type: verdict
title: 'Verdict: suggest-around-deleted-lines reviewer round 1'
description: 'reviewer verdict for round 1 of suggest-around-deleted-lines: fail.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-06T16:39:33+00:00'
slug: suggest-around-deleted-lines
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The split works for the Leo#7 shape, and the three new tests check what rows r1 to r3 ask for. But the new kmctl accept fallback is too broad. It now posts a file comment on a record that was a draft on the base whose status line the diff does not show, which the plan says must still get nothing. I reproduced this. That is a blocking regression (f1). The rest are small.

## Checked

- `gate_stamp suggest-around-deleted-lines`: green. lint, format, tests, integration and eval rows r1 to r4 all passed (r4: 144 tests).
- Read the full uncommitted diff (the branch has no commits ahead of main; the changes are in the working tree) and the whole of `suggest`, `has_current`, `bot_comments`, `diff_hunks`, `edits`, `clean` and `shown`.
- `diff_hunks` cut tracking: a `-` row records the head line it sits before, and the range check `first < n <= last` matches how GitHub shows deletions before additions. Header lines are skipped while `header` is set.
- `edits`: a pure insertion takes in the line before it, so its range is one line and has no cut inside it. Two edits cannot overlap, because an equal line always sits between them.
- r1: `test_suggest_splits_around_deleted_lines` works out the deleted rows on its own (`_deleted_rows`), checks that no range holds one, checks for "batch" in each body, and checks that applying the suggestions together gives `accepted_text`'s bytes. It asserts the row's fails_when.
- r2: `test_suggest_falls_back_to_kmctl_accept` checks for one file comment, `kmctl accept 2` in it, no suggestion block, and no "this pull request adds". It runs twice, so the comment is not posted again.
- r3: `test_suggest_split_pair_is_posted_once_and_again_when_half_goes_stale` checks that a second run leaves the pair alone. It then outdates one half (line None) and checks for exactly two current comments that apply correctly, so both a skipped repost and a repost that leaves the old comments fail it.
- r5 (judgment): the how-to now has a paragraph telling the author to add both parts to a batch and commit them together, and warns that committing one alone leaves the record half accepted. That meets the row.
- f1 repro: a scratch test (`/tmp/claude-1000/s/038493398671/scratchpad/test_repro.py`) makes a base draft 0002 with a long front matter and has the pull request add one field at its end. suggest posts the `split_fallback_body` file comment. On main the same diff posts nothing.
- checklist test-output-colour: yes, it holds. The new tests match text in comment bodies the agent builds, not CLI help or error output, so there is no colour to strip. Looked at the three new tests and their helpers.
- checklist cleanup-outside-tmp: yes, it holds. The repos, the fake gh and review.json all live under tmp_path, and PATH is changed through monkeypatch. Nothing is written outside tmp_path.

## Findings

- f1 (bug, blocking): in `suggest`, the fallback `elif any(shown(...) for ... in parts)` fires when any edit is shown. For a base draft whose status line is outside the diff but whose end of front matter is inside it, the verified-insertion edit is shown, so a kmctl accept comment is posted. That breaks the plan's rule that such a record gets nothing. The fix is to require the status line edit (the first edit) to be shown, with a test for this shape.
- f2 (docs): the `suggest` docstring still says a base draft gets nothing unless the diff shows its lines, and its new sentence states the fallback rule more broadly than the plan does. Align both with the fix for f1.
- f3 (nit): `diff_ranges` has no callers left. Remove it as an orphan of this change.
- f4 (hardening): `has_current` matches by prefix, so a current half of an old pair counts as current for a single post. Old comments are deleted only when `len(posts) > 1`, so a half-stale pair can survive a change back to one post.

## Notes

The `split_fallback_body` wording ("sets to draft or leaves unaccepted") does not claim the pull request adds the record, which is what r2 asks for.
