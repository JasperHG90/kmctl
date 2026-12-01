---
type: verdict
title: 'Verdict: kmctl-okf-indexes reviewer round 1'
description: 'reviewer verdict for round 1 of kmctl-okf-indexes: fail.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-30T14:54:08+00:00'
slug: kmctl-okf-indexes
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The index rebuild (O1), the supersede path through `section_index`, the docs (O3) and the CI wiring are sound, and every gate and eval row is green. One blocking bug remains in the new `--base` check. A record counts as "added by the branch" whenever its file name is missing on the base. So a slug rename (`kmctl mv decisions/0002-use-a-queue decisions/0002-use-a-job-queue`, which the okf-bundle rule tells people to use) fails CI, and the fix it names renumbers an accepted decision.

## Checked

- `loopctl gate stamp` from the worktree gave: lint, format, tests and integration pass; eval rows r1 to r5 pass; "stamp green: 4234fc72a25d792f1ce07b88e39a9f21a332088d8129537c3b54a2645538c1a3". I also ran r1, r2, r3 and r5 by hand, and they passed.
- r1: the `okf_index` tests compare against the exact text `kmctl new` wrote. They check that conflict lines are fixed in one run, that a second run writes nothing, and that check without `--fix` fails on a missing entry and on a dead link. Each one asserts its row's fails_when.
- r2: one test asserts the marker on the deprecated record with the line, and another asserts it is absent on a deprecated record without the line and on a stable record with the line. The supersede test runs supersede, then `check --fix`, and asserts the index is unchanged and the marker is in place.
- r3: the tests check the pre-merge finding and its exact mv, and that running that mv makes `--base` pass. They check both post-merge findings, the exit 2 on an unknown ref, and the action test. The action test fails without `--base`, because the branch alone has no clash.
- r4: the tree's decisions index holds 7 markers, and `kmctl check` passes.
- I reproduced f1 in a scratch repo. After `kmctl init`, a new decision 0002 on main, and a branch that renames its slug, `kmctl check --base main` reports "number 0002 is taken on main by 0002-use-a-queue.md; move this branch's record ... with kmctl mv decisions/0002-use-a-job-queue decisions/0003-use-a-job-queue".
- Docs: the reference page, manifesto, overview table and edges, okf-bundle rule copies, `--help` text and the summary all agree with the code. No rule or skill still tells agents to write hand notes into the index.
- Builder deviations:
  1. Supersede through `section_index`, with the refusal dropped: fine, and it is the plan's intent.
  2. Hand notes dropped, including ADR 0014's: fine, since the plan says the operator agreed. Narrowing the test to 0012 is justified, and 0014's Correction is still tested.
  3. A per-record mv plus a pointer to `--base`: reasonable.
  4. Check compares entries, not exact wording: fits the plan's "disagrees with its folder".
  5. Ack rewritten: needed because the manifesto changed.
  6. Action passes `--base` when the ref resolves: correct, and the fetch logic only moved.

## Findings

- f1: `_check_decisions` treats `record.name not in base_names` as "the branch added this record". A rename keeps the number but changes the name, so the base's old file looks like another file that took the number. The same happens when main renamed a decision that a stale branch still holds under its old name. CI then fails the pull request and tells the person to renumber an existing decision, which breaks the links and references to it. Fix: decide "added" by number at the merge base, not by name. A record whose number already had a file at `git merge-base HEAD BASE` was not added by the branch. Add a test for a slug rename under `--base`.
- f2: In the branch at checks.py:693, when `--base` is set but both clashing records are missing on the base, the message still says "kmctl check --base origin/main says which record the branch added". Say instead that both records are new on this branch and either one may move.
