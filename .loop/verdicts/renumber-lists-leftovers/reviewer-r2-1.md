---
type: verdict
title: 'Verdict: renumber-lists-leftovers reviewer round 2'
description: 'reviewer verdict for round 2 of renumber-lists-leftovers: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-02T22:26:35+00:00'
slug: renumber-lists-leftovers
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

f1 is fixed. `fix_decision_numbers` now records each moved record's old id. After the last move it collects the leftover lines once with `_left`, which runs `_mentions` on the final tree. Every mention therefore points at a file that exists, at its current line, before `_on_base` reads it. PartialRenumber goes through the same path. The new test covers the case from round 1. Pass.

## Checked

- Narrow round: read the mv.py diff against 69f46922 (`Renumbered`, `PartialRenumber`, `_on_base`, `fix_decision_numbers`, `_left`) next to `mv` and `_mentions`.
- `_left` builds the same terms `mv` used: the old id, `NAME.md` and the old number for `ADR NNNN`. `decision_renumbers` yields `decisions/NNNN-slug` ids for file records, and a renumber always changes the number, so `mv` always passed `numbers[0]`. The lists match, and duplicate mentions are dropped.
- PartialRenumber path: a refused `mv` writes nothing, so `_left` on the moves already done reads a consistent tree.
- New test `test_fix_renumber_leftovers_after_a_later_move_renames_their_file`: 0002-branch moves to 0004 first, then 0003-beta, which cites ADR 0002, moves to 0005. The test asserts exit 0, that 0005-beta.md exists, and a `left .okf/decisions/0005-beta.md:` line holding the citation. On the old code the crash gives a nonzero exit, so the test fails there.
- Targeted pytest, as briefed: `uv run pytest packages/kmctl/tests/test_check.py packages/kmctl/tests/test_mcp_server.py -k "leftovers or renumber or check"` gave 124 passed. Ruff check and format pass on mv.py and test_check.py. I did not run a full stamp; the briefing gives it as efc96d89.

## Findings

- f1: resolved at packages/kmctl/src/kmctl/mv.py:499-527. Leftovers are collected once after the last move, through `_left`, for both the normal return and PartialRenumber. The new test in packages/kmctl/tests/test_check.py:1204 covers it.
