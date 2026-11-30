---
type: verdict
title: 'Verdict: kmctl-okf-indexes reviewer round 2'
description: 'reviewer verdict for round 2 of kmctl-okf-indexes: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-30T15:20:23+00:00'
slug: kmctl-okf-indexes
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

Both findings sent back are fixed, and the fix broke nothing I could find. Before the merge, `_check_decisions` now treats a record as added only when no record held its number at `git merge-base HEAD BASE`, so a rename that keeps the number passes on either side, while a real clash still fails with the right `kmctl mv`. The builder's claim holds: a rename never leaves two records on one number after a clean merge, so picking by file name after the merge is safe.

## Checked

- `loopctl gate stamp` from the worktree: lint, format, tests and integration pass; eval rows r1 to r5 pass; "stamp green: c45e4654fcf7e28c73678ad862716844876d4fa7bc0c59a2fd7d96504678c1a4". I also ran r3 by hand: 11 passed.
- I reproduced f1's scenario in a scratch repo with the worktree's kmctl. (A) A branch that runs `kmctl mv decisions/0002-use-a-queue decisions/0002-use-a-job-queue`, checked with `--base main`, gives no decision error. (B) A stale branch that still holds the old name, checked against a base that renamed it, gives no error. (C) Two branches that each add a 0003 still fail before the merge with "number 0003 is taken on mainnew by 0003-main-thing.md ... kmctl mv decisions/0003-feat-thing decisions/0004-feat-thing". (D) After merging those branches, the check names the record the base lacks. (E) After merging the rename branch into main, only `0002-use-a-job-queue.md` is left, and the check passes.
- The builder says picking by name after the merge is safe. Git's rename detection, or delete plus add when the files are too different, leaves one file on a clean merge. Renames on both sides end in a rename/rename conflict, which a person resolves before CI matters. In CI, actions/checkout checks out the pull request's merge commit, so the clash shows up in the after-merge path, which still matches by name. The script unshallows first, so `merge-base` works.
- Tests: `test_number_clash_not_reported_for_a_slug_rename_with_base` and `..._when_base_renamed_a_slug_the_branch_keeps` build a repo whose topic branch split before main moved, so base and branch differ by name. Both fail under the round-1 logic and assert exit 0 with no decision findings. `test_number_clash_with_base_when_both_records_are_new_on_the_branch` asserts the exact new message for both records.
- Docs: the `--base` text in docs/reference/commands.md (the merge-base wording, and "a rename that keeps the number" is no clash) and the `_check_decisions` and `base_records` docstrings match the code.
- No checklist lines were printed for this round.

## Findings

- f1: resolved. `_check_decisions` (checks.py around line 700) decides "added" before the merge by number at the merge base, from the fork names `base_records` returns. The two new rename tests and my scratch scenarios A, B and E confirm it.
- f2: resolved. The new branch (checks.py around line 735) says both records are new on this branch and either one may move, and drops the `--base` hint. It is pinned by the new test.

## Notes

When `git merge-base` finds no common commit (a grafted or partly fetched history), `fork_names` is None and the before-merge check quietly reports nothing. The CI path does not depend on it, because it checks out the merge commit and unshallows first, so I am not raising it as a finding.
