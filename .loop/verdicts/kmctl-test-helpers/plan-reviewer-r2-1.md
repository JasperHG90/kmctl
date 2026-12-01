---
type: verdict
title: 'Verdict: kmctl-test-helpers plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of kmctl-test-helpers: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-01T02:07:31+00:00'
slug: kmctl-test-helpers
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

Both round-1 findings are settled, and I found no new risk that could break the plan.

## Checked

- p1: the plan's Intent and touches add `packages/kmaudit/tests/conftest.py` with `_uv_cache`. kmaudit's tests folder is a package (`__init__.py`), so its conftest imports as `tests.conftest` and clashes with nothing; nobody imports conftest by name after the change anyway.
- p2: the hook, `_network_failure`, `NETWORK_ERRORS`, `RUNS` and `RETRY_DELAY_SECONDS` stay in kmctl's conftest. `apm_install` moves, and the plan says `CONFTEST`'s AST check reads `helpers.py`.
- The dispatcher's question, whether the pytester copy of conftest needs anything that moves to helpers: the hook needs nothing from helpers. The copy does carry the fixtures, and `served` and `consumer` call `tree_repo`, `_git` and `_free_port`. `tree_repo` is imported by tests, so it moves to helpers.py, and the conftest will then hold `from helpers import ...`. That import still works in the pytester copy: the real conftest has already put `packages/kmctl/tests` on sys.path (prepend mode) and `helpers` in sys.modules, and pytester's in-process run snapshots and restores those without clearing what was already there. It is the same mechanism every test file relies on for `from helpers import`. This is a build detail, not a plan risk.
- Ruff: with `known-third-party` gone and no `conftest` imports left, `helpers` sorts as third party (ruff `src = [".", "packages/kmctl/src"]` does not cover packages/kmctl/tests). `ruff check --fix` sorts it either way.
- Nothing else names the root conftest: grep over .okf, docs, .github, scripts and justfile finds only the acceptance proposal that asks for this change, and ADR 0026's `tests/conftest.py` mention, which the move makes true again. `.okf/prototypes/audit-cli/tests/helpers.py` sits under a dot folder that pytest does not collect.
- 2.0 facts: one problem, one goal, one behaviour outcome that ships alone. Its touches now include the kmaudit conftest and test_network_retry.py, as the prose describes. No mismatch.

## Findings

- p1: resolved. kmaudit's tests get their own conftest with `_uv_cache`.
- p2: resolved. The retry hook stays in kmctl's conftest; the AST check reads helpers.py.

## Notes

No spike needed. One ticket is the right size.
