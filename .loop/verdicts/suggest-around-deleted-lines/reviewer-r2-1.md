---
type: verdict
title: 'Verdict: suggest-around-deleted-lines reviewer round 2'
description: 'reviewer verdict for round 2 of suggest-around-deleted-lines: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-06T16:56:03+00:00'
slug: suggest-around-deleted-lines
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

All three findings sent back are fixed. The fallback now fires only when the edit holding the status line is fully inside the diff, and a new test catches the round 1 regression. f4 stays open as non-blocking hardening, deferred to a stub ticket. The change can be committed.

## Checked

- `gate_stamp suggest-around-deleted-lines`: green. lint, format, tests and integration passed, and eval rows r1 to r4 passed (r4: 145 tests).
- Read the round's diff of `action/agent.py` and the new test `test_suggest_base_draft_with_only_its_last_lines_in_the_diff_gets_nothing`.
- f1 mutation: in a scratch copy of the worktree I put back the round 1 condition (`shown(first, last, hunks)` with no status line check) and ran the suggest tests. The new test failed (1 failed, 33 passed), so it pins the plan's rule. Then I deleted the copy.
- f2: the `suggest` docstring now says a base draft gets a suggestion when the diff shows its accepting lines, a `kmctl accept` file comment when the diff shows its status line but not every accepting line, and otherwise nothing. That matches the code and the plan.
- f3: `grep` finds no `diff_ranges` left in Python or markdown outside `.loop/`.
- checklist test-output-colour: yes, it holds. The new test checks the posted comment store, not CLI help or error text, so there is no colour to strip.
- checklist cleanup-outside-tmp: yes, it holds. The new test uses the `pr_repo` and `tmp_path` fixtures and the fake gh from `_review_gh` under tmp_path, and changes PATH through monkeypatch.

## Findings

- f1 (resolved): `suggest` now requires `first <= status_line <= last and shown(first, last, hunks)` for the fallback. The new test covers the case of a base draft with only the end of its front matter in the diff.
- f2 (resolved): the `suggest` docstring states the fallback rule once and correctly.
- f3 (resolved): `diff_ranges` is gone, and its docstring now lives in `diff_hunks`.
- f4 (open, hardening, not blocking): not changed in this round. It was deferred to a stub ticket, and that follow-up is enough.

## Notes

A record with no `status:` line gets `status_line = 0`, so the fallback never fires for it and it gets nothing, which is the safe default.
