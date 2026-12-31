---
type: verdict
title: 'Verdict: superseded-records-stand-out reviewer round 1'
description: 'reviewer verdict for round 1 of superseded-records-stand-out: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-07T12:16:25+00:00'
slug: superseded-records-stand-out
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks. supersede writes the superseded-by line directly under the title and prefixes the description. check --fix backfills both into deprecated records once and is byte-stable on a rerun. The decisions index lists deprecated records under ## Superseded, and the briefing carries an 80-character rule within the 500-token budget. Only one thing remains: a test that claims to cover the index marker reading the top line does not actually cover it. That is non-blocking.

## Checked

- gate_stamp superseded-records-stand-out: green, fingerprint 4758889b. lint, format, tests and integration passed, and rows r1 to r6 passed (r6 ran 1221 tests).
- Read the source diff against HEAD in full: supersede.py (_with_top_line, _with_prefix, fix_superseded), checks.py (_SUPERSEDED, _concept_entry, section_index, _deprecated), __init__.py, mcp_server.py, briefing.py and kinds.py. section_index stays idempotent when every record is deprecated, because the heading is cut from the kept header. A whole supersede of an already-deprecated record is still refused.
- `kmctl check --base main` in the worktree prints "all checks passed", so the 25 edited accepted records raise no rewrite warning. I diffed 0004 and 0059: each gets one line under the title and a description prefix, and no existing line changes.
- Main has moved on (strip-adr-template-comments, a999e546), so `git diff main` shows that ticket's docs as removed. I applied the change onto current main in a scratch worktree: the patch applies cleanly, `kmctl check` passes, all 1233 kmctl tests pass and 0088 does not collide with another number. The scratch worktree was removed.
- Eval rows: r1 to r4 assert their fails_when (top line is the first body line and Corrections is not used; old line kept, second --fix changes no byte; prefix appears once; live entries above the heading, deprecated below, rerun stable, flat index passes check). r5 asserts the line length, that the briefing contains the line and that TOKEN_BUDGET == 500, and the budget test is still in place. r6 greps the real records.
- r7 (judgment): yes. ADR 0088 says where the marks go (under the title and in the description) and that kmctl's tools MAY add them to an accepted record. The Claude and Antigravity rule copies, the hook copy, commands.md, decision-records.md and mcp-tools.md all describe the top line. None of them still says the superseded-by line is the record's last. "The section is the record's last" now refers only to Corrections, which is still true.
- Mutation probe: I removed `> Superseded by|` from _SUPERSEDED, and every supersede/superseded test still passed (f1).
- checklist test-output-colour: yes. The only changed help-text match (test_docs) reads click's `command.help` attribute, which never carries colour. The new tests match "fixed PATH" from typer.echo, not Rich output.
- checklist cleanup-outside-tmp: yes. The new tests write only under tmp_path. _git runs `git -c user.*` with cwd=tmp_path and changes no global config or HOME.

## Findings

- f1 (test-strength, non-blocking): the plan's O1 says "the index marker still reads it", and the test named for that passes only because of the description prefix. Add a case where a record has only the top line and a description without the prefix (or no description), and assert the entry ends in "(superseded by ADR N)".

## Notes

The briefing wording ("use the one its top line names") differs slightly from the plan's example ("act on"). The meaning is the same.
