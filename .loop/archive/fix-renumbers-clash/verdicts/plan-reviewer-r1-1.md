---
type: verdict
title: 'Verdict: fix-renumbers-clash plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of fix-renumbers-clash: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-02T19:55:48+00:00'
slug: fix-renumbers-clash
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach holds. Spike fix-renumbers-clash/1 shows that the move `_check_decisions` works out is one `mv` accepts and finishes, both before and after merging main, and that `check --base` then passes. That settles R1. One premise finding stays open: O1 turns `check --fix` from "writes the indexes only" into "may rename records and rewrite links", but its touches leave out the reference docs and the help text that state the old promise.

## Checked

- R1 against the spike: README outcome, stdout.txt (case A and case B both PASS, one attributed move each, check exit 0 after mv), run.json (exit 0, head 0c978c7e, matches main), and files/spike_r1.py. The script takes only the moves `check` attributes to one side, which is the same split the plan draws. The note that `Moved.mentions` lists the other record's correct "ADR 0002" lines in case B is real and already in the plan.
- checks.py `_check_decisions`: the `moves` dict holds exactly the attributed moves (an added record whose number is taken). The "both new" and "no --base" messages call `_move` without adding to `moves`, so "leave unattributable clashes alone" maps onto existing structure. `free` starts above the highest number in both the tree and base and goes up by one per move, so several moves never collide with each other or with mv's "number taken" refusal (mv.py `_check_new`).
- `_check_index` does not check entry order, so an index entry that mv rewrites in place does not fail the check after the move.
- __init__.py `check` and mcp_server.py `check`: both run the index fix and then `run_checks`, so the move has a clear place to go. The CI action (action/knowledge-ci.sh) never passes --fix, and the pre-commit hook passes --fix without --base, so neither starts renaming files.
- ADR 0034 (mv): the one-move-per-call rule is kept, because --fix calls mv once per attributed record.
- 2.0 facts: P1/P2, G1/G2 and O1/O2 match the prose. O1 is a behaviour that ships alone. O2 is support and needs O1, because the page names the `--fix --base` command. touches miss the reference docs (p1).

## Findings

- p1 (premise): O1's touches and prose leave out the documented `--fix` contract ("changes no other file") in the CLI help, docs/reference/commands.md, docs/reference/mcp-tools.md and the MCP server instructions. Once this behaviour lands, all four would be wrong.

## Notes

Not findings, for the builder: run the index fix again after the moves, or confirm it is not needed. Do not print `Moved.mentions` as leftovers in case B, as R1 already says.
