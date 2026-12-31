---
type: verdict
title: 'Verdict: fix-renumbers-clash reviewer round 1'
description: 'reviewer verdict for round 1 of fix-renumbers-clash: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-02T20:19:08+00:00'
slug: fix-renumbers-clash
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks. `check --fix --base` and the MCP `check` tool with `fix` and `base` move the branch's clashing record through `mv`, before and after the merge, and leave a clash they cannot pin on one side alone. The refactor of `_check_decisions` into `_renumbers` keeps the old findings the same. All gates and rows pass. Two small fixes remain, and neither needs another review: the help text still says --fix changes no other file, and the CLI shows a traceback when mv refuses a record's name.

## Checked

- `loopctl gate stamp` from the worktree: lint, format, tests, integration and rows r1 to r6 all pass, stamp green ee215637dd84.
- Read the full diff of checks.py, mv.py, `__init__.py`, mcp_server.py, the tests, the docs and the architecture page. `_renumbers` is the old inline loop moved without changes. `decision_renumbers` builds `numbered` the same way `_check_decisions` does. New numbers come from `free`, which is past every number in the tree and on the base, so mv's checks that the target is free and the number untaken always pass.
- r1/r2: the tests assert the old file is gone, 0004-branch holds "ADR 0004: Branch" twice and no "ADR 0002", the link in docs/how-to/install.md is rewritten, exit 0, and a second `--base` check passes. After the merge they also assert 0002-main kept its title and heading. These assertions match fails_when.
- r3: both tests assert that both files still exist, exit 1, and that the mv call is in the output.
- r4: the CLI test asserts `fixed PATH` for the moved record, the index and the rewritten page. The MCP test asserts the moved record and the page are in `fixed` and that the move happened. It lives in test_check.py, and the row's `-k` filter picks it up.
- r5: read the how-to page. It names the setting, the CI check's `--base` and the fix command, and `kmctl check` passes.
- r6: the help and the MCP description mention the renumber, but see f1.
- Probes in the scratchpad: three branch records clashing with main all moved to 0005 to 0007 in one run, ending at exit 0. A non-kebab record name raised ConceptError out of the CLI (f2).
- No checklist lines were printed.

## Findings

- f1: The `--fix` help (`__init__.py` around line 260) and the `--fix` row in docs/reference/commands.md still end with "It changes no other file". commands.md goes on: "not docs/README.md ... not .okf/index.md". With `--base`, mv rewrites every page that links the moved record, which can include those files. Reword it to say which files the move may touch. Row r6 lists this exact sentence as a failure, though its gate command cannot see that.
- f2: `_RECORD` (`\d{4,}-.+\.md`) accepts names that mv's `_check_new` refuses as not kebab-case. `fix_decision_numbers` then raises ConceptError, which the CLI's `except ValueError` misses, so the user gets a traceback instead of `kmctl check: refused: ...` and exit 2. Catch ConceptError there as well, matching the MCP path. This only happens with hand-named records.

## Notes

The how-to's merge queue paragraph is accurate. Moves are staged with `git mv`, so the `Next:` line that names only the new paths is enough.
