---
type: verdict
title: 'Verdict: renumber-lists-leftovers reviewer round 1'
description: 'reviewer verdict for round 1 of renumber-lists-leftovers: fail.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-02T22:15:19+00:00'
slug: renumber-lists-leftovers
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks for one move. It also tests the filtering properly, both before and after the merge, and in the CLI and the MCP tool. But it adds a crash when the branch has two clashing records and the second one cites the first by its old number. That is a likely case: two records written together on one branch, where the second builds on the first. Fail on f1.

## Checked

- Diff against 69f46922 for mv.py, __init__.py, mcp_server.py, test_check.py, and both docs pages, read in full along with `Mention`, `_mentions`, `summary._git` (returns None when it fails, so a file missing from the base keeps all its lines, as the docstring says) and `decision_renumbers`.
- r1: `test_fix_renumber_leftovers_before_merge` checks that the `left` lines are exactly the workflow line, so a missing line fails it. Holds.
- r2: `test_fix_renumber_leftovers_after_merge` checks the same exact list after the merge. Without `_on_base`, mv's mentions would include main's 0002 title and heading, its index entry, and notes.md (all match `ADR 0002`), so the test fails when any base line leaks through. Holds.
- r3: `test_fix_renumber_leftovers_mcp` checks that `mentions` equals the same (file, line, text) as the CLI test's line. Holds.
- r4: both docs pages describe the leftover lines. The grep row holds, and the text matches the code.
- Targeted pytest: `uv run pytest packages/kmctl/tests/test_check.py -k "leftovers or renumber"` gave 10 passed. As briefed, I did not run another full stamp; the stamp is 6285bebc.
- I reproduced f1 with a scratch test. main adds 0002-main and 0003-maintoo. topic adds 0002-alpha, plus 0003-beta, whose body says "This builds on ADR 0002." Running `kmctl check --fix --base main` gives FileNotFoundError at mv.py:466 (`_on_base`, called from line 511), after both moves were made.

## Findings

- f1 (bug, blocking): `fix_decision_numbers` collects each move's mentions, then calls `_on_base` once at the end against the final tree. The first move's mention of `.okf/decisions/0003-beta.md:N` is stale once the second move renames that file to 0005-beta.md, so `(root / mention.file).read_text()` raises. A fix should keep mentions valid across later moves. For example, rewrite a mention's file when a later move renames it, or recompute the mentions after the last move from every moved record's old terms. It should also add a test with two moves where the second record cites the first. The same stale path reaches `PartialRenumber`.

## Notes

- The commands.md cell now puts "change each one that means the moved record;" right before "when it cannot move a record ... it exits 2". Two sentences would read better. It also does not say that the `left` lines are printed on a partial refusal too.
