---
type: verdict
title: 'Verdict: kmctl-okf-indexes reviewer round 3'
description: 'reviewer verdict for round 3 of kmctl-okf-indexes: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-30T16:48:00+00:00'
slug: kmctl-okf-indexes
pass: reviewer
round: 3
body_schema: verdict/1
---

## Summary

The staged tree holds exactly what round 2 passed. Its git tree object, c2a1a335, is the same one round 2's round-start recorded for fingerprint c45e4654. So the pre-commit hooks changed no file content: the regenerated indexes, the ack and the formatting were already in the tree round 2 reviewed. The fingerprint moved for some other reason, not because the content changed. The gates and rows r1 to r5 pass again on bfdb67aa.

## Checked

- `git write-tree` in the worktree gives c2a1a335f76d4889f4ef76fe4ffc930e53fc977a. That matches the `tree` field of both the round-2 round-start (binds c45e4654) and the round-3 round-start (binds bfdb67aa) in `.loop/events/kmctl-okf-indexes/lifecycle.jsonl`. HEAD's tree is 14f0b0eb, so the recorded tree is the work, not HEAD. Nothing is unstaged or untracked.
- `loopctl gate stamp` from the worktree: lint, format, tests and integration pass; eval rows r1, r2, r3, r4 and r5 pass; "stamp green: bfdb67aa753fa104cb2e4a067de9ffa2ea9934b1e6f69f8af35724fbaa42d318". After the stamp (r4 runs `kmctl check --fix`), the tree is still c2a1a335. A second `--fix` changes nothing.
- Files the hooks rewrite: `.okf/decisions/index.md` lists 0001 to 0065 in number order, with "(superseded by ADR N)" on the superseded records. `.okf/architecture/index.md` and `.okf/prototypes/index.md` are sorted by file name and use the one-line form. The prototypes index keeps its old heading without a blank line, as HEAD had it. The new ack file has the same format as the one it replaces. `okf_validate.py .okf --strict` passes (84 concepts, no issues) and `kmctl check` passes.
- I checked the eval rows' tests against `fails_when` in rounds 1 and 2. Those files are unchanged in this tree, so those checks still hold.
- No checklist lines were printed for this round.

## Findings

- f1: resolved in round 2. `_check_decisions` in checks.py looks at the merge base. The tree has not changed since.
- f2: resolved in round 2. The message for two new records is pinned by its test. The tree has not changed since.
