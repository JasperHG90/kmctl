---
type: verdict
title: 'Verdict: renumber-comment-minimize reviewer round 1'
description: 'reviewer verdict for round 1 of renumber-comment-minimize: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-02T22:36:03+00:00'
slug: renumber-comment-minimize
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks. Once a record no longer clashes, `_flag_renumbers` calls `_resolve`, which minimizes the comment as RESOLVED on its `node_id`, then rewrites its first line to the resolved marker with a "**Resolved:**" line, and keeps the old body. If the minimize fails, it deletes the comment. The resolved marker does not match the open-mark prefix, so later runs leave the comment alone, and a new clash posts a fresh comment. The tests assert each row's failure condition. Nothing blocks.

## Checked

- Diff against HEAD, read in full: `action/agent.py` (`minimize`, `hide_outdated`, `RESOLVED_MARK`, `_resolve`, `_flag_renumbers`, `renumber_body`, the `suggest` docstring), `action.yml`, the how-to, and `tests/test_agent.py`.
- The f-string in `minimize` renders the same mutation text as before for OUTDATED, so `hide_outdated` behaves the same.
- `bot_comments` matches with `startswith("<!-- kmctl:renumber ")`. `<!-- kmctl:renumber-resolved ` does not match that prefix (a dash where the prefix has a space), so a resolved comment is never minimized or edited again. The test helper `_renumber_comments` uses the same prefix.
- Order of calls: the minimize runs first, so a refused minimize leaves the open mark in place for the delete, or for the next run if the delete fails too. If the edit fails after a successful minimize, GhFailed reaches the caller just as a failed delete did before, and the next run tries again. The docstrings say so.
- r1: `test_suggest_renumber_resolved_minimized_not_deleted` asserts the same comment id (not deleted), the body starting with the resolved marker and the **Resolved:** line, the old body kept, and exactly one graphql call with `classifier: RESOLVED` and `id=<node_id>`. It fails in every case the row's fails_when lists.
- r2: `..._left_alone_and_a_new_clash_posts_again` asserts that the store does not change on a second run, that the graphql call count stays at 1, and that a new clash on 0004 adds a second comment with an open marker.
- r3: `..._minimize_refused_deletes_the_comment` sets the fake to fail graphql and asserts the store is empty.
- r4: ran the grep command myself: passes. The architecture overview and keep-decision-numbers-unique.md say nothing about deleting the comment, so neither went stale.
- Ran `uv run pytest tests/test_agent.py -k renumber -q`: 7 passed. Ran `ruff check` and `ruff format --check` on both Python files: clean. Per the briefing, I did not run a full gate stamp. The stamp on this tree is green (2029ebaf).

## Findings

None.

## Notes

The resolved body keeps the old closing line ("The next run marks this comment resolved and minimizes it once the number is free."). That reads fine as history under the Resolved line, so I raise no finding.
