---
type: verdict
title: 'Verdict: ci-renumber-comment reviewer round 1'
description: 'reviewer verdict for round 1 of ci-renumber-comment: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-02T21:16:59+00:00'
slug: ci-renumber-comment
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks. suggest posts one file comment per clashing decision record in the diff. The comment names the base's record, the new number, the CLI fix and the "Renumber this to NNNN" ask. Later runs keep, edit or delete it. The briefing and the MCP instructions map the ask to check with fix and base, or to mv. fix_decision_numbers now raises PartialRenumber, and the CLI and MCP tool report the files the earlier moves changed. The gates are green. Two small, non-blocking findings remain: the architecture page leaves out the new import, and a nit about the edit comparison.

## Checked

- `loopctl gate stamp` from the worktree: lint, format, tests and integration pass, and rows r1 to r6 pass, "stamp green: 20c7cafbb906fb74a97ee915118695d774d5af2bb579877050a7bc410fb80bc9". `kmctl check`: all checks passed.
- r1: test_suggest_renumber_comment_posted_with_the_cli_and_the_agent_fix unpacks exactly one comment from the store, so it fails on zero or on duplicates. It asserts the mark, the file subject, the base record 0003-use-a-bus.md, **0004**, git fetch origin, kmctl check --fix --base origin/main and "Renumber this to 0004". That covers fails_when.
- r2: the lifecycle test checks that a second run leaves the store unchanged, that a new clash on main edits the same comment id to 0005 with no 0004 left in the body past line 1, and that after fix_decision_numbers plus a commit no renumber comment remains. The fake gh marks its comments as type Bot, so bot_comments really filters them.
- r3: test_suggest_posts_no_renumber_comment_without_a_clash asserts an empty store, and the earlier suggest tests still pass.
- r4: both tests assert the ask, "check with fix and base" and "mv to the number the person names" against the real ROUTING output and INSTRUCTIONS.
- r5: _partial_repo makes mv refuse the second record (0003-Bad_X). The CLI test asserts exit 2 and "fixed .okf/decisions/0004-branch.md" on stdout. The MCP test asserts the ToolError names 0004-branch.md. The docstring now lists ConceptError and PartialRenumber.
- Code read: suggest's full body. _flag_renumbers runs after the draft loop, inside the GhFailed guard, and past the fork, bot and draft-PR early returns. decision_renumbers cannot raise ValueError there, because merge-base with args.base already succeeded. Stale marks are deleted, and extra copies of a mark are trimmed.
- Docs: action.yml, the install how-to, keep-decision-numbers-unique and mcp-tools.md agree with the code. No checklist lines were printed.

## Findings

- f1 (docs, non-blocking): .okf/architecture/overview.md lines 26-27 say suggest mode runs "with kmctl's accept.py". It now also uses kmctl.checks.decision_renumbers to find clashes. Add that so the page matches the code (CLAUDE.md duty 3).
- f2 (nit, non-blocking): at action/agent.py around line 1931, the edit check skips lines 0 and 1. That keeps the per-head link from forcing an edit on every push. But line 1 also lists the base's records holding the number (`taken`), so a change there alone never gets edited in. The code comment "The first two lines name the record and link it" also leaves this out. Either compare line 1 without the link, or fix the comment to say the held names are not compared.

## Notes

A draft record that clashes gets both the accept suggestion and the renumber comment. Committing the suggestion accepts the record under the old number, and the next run still asks for the renumber. This is consistent, and the plan does not ask for anything else.
