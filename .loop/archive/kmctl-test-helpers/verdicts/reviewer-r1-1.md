---
type: verdict
title: 'Verdict: kmctl-test-helpers reviewer round 1'
description: 'reviewer verdict for round 1 of kmctl-test-helpers: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-01T02:46:12+00:00'
slug: kmctl-test-helpers
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks. Every name in the old kmctl conftest now sits in exactly one of `helpers.py` or `conftest.py`, with its AST unchanged. The 17 test files change only their import line, and `test_network_retry.py` changes only which file its source check reads. The root `conftest.py` is back in `tests/`, kmaudit has its own `_uv_cache`, and the isort exception is gone. I re-ran the gates and got a green stamp. Nothing blocks.

## Checked

- Gates: `loopctl gate stamp` from the worktree printed lint, format, tests and integration as pass, eval rows r1, r2 and r3 as pass, and `stamp green: c2cdad369a4993847525ac2fb09f96d5a37ec242dc0b149eeb14f3e6c531e2e9`. `kmctl check --base main` printed "all checks passed".
- No assertion changed: I parsed the old `packages/kmctl/tests/conftest.py` from HEAD and compared each top-level def and assignment, by `ast.unparse`, with the new `helpers.py` plus `conftest.py`. Nothing is missing, nothing is extra, nothing changed and no name is in both files. Across `packages/kmctl/tests/test_*.py` the only changed lines are the `from conftest import` to `from helpers import` swaps and, in `test_network_retry.py`, the new `HELPERS` constant that the apm_install source check now parses. That check still asserts `proc.returncode` and `result.exit_code` on the real `apm_install`.
- Per-run uv cache: `tests/conftest.py`, `packages/kmctl/tests/conftest.py` and `packages/kmaudit/tests/conftest.py` each define the same autouse session `_uv_cache`. Each fixture serves its own folder, so a single-folder run of any of the three gets a temporary cache. In a full run each one saves the current value and puts it back when it ends, so the env var always points at a per-run cache. This matches how the root and kmctl copies already sat side by side before the change. kmaudit's `test_apm_package.py` and `test_independent.py` do start uv/uvx, so its docstring is accurate.
- The pytester copy works for a real reason. `run_generated` copies kmctl's real conftest into the pytester folder and runs it with `runpytest_inprocess`. The copy now runs `from helpers import _free_port, _git, tree_repo`. That import is reliable: pytest's default prepend import mode puts `packages/kmctl/tests` on `sys.path` when it loads kmctl's conftest, which always happens before `test_network_retry.py` runs, and that conftest has already imported `helpers` into `sys.modules`. Pytester's snapshots put state back after the run but clear nothing before it. So the copy resolves `helpers` the same way on every in-process run, whatever order the folders load in. I ran the file alone (15 passed) and after `tests` and `packages/kmaudit/tests` in one call (913 passed).
- Order across folders: `uv run pytest -q packages/kmctl/tests/test_help.py tests` passed (638), and the single-folder runs passed: kmctl 1093, tests 594, kmaudit 302. The only other `helpers.py` is under `.okf/prototypes`, which pytest skips because `.*` is in its default norecursedirs, and the venv has no top-level `helpers` module.
- ADR edit against `.claude/rules/okf-bundle.md` (accepted-records-keep-their-text): ADR 0026 is `status: stable`. The diff only appends, adding a new last section `## Corrections` with one line in the form `- 2026-12-01: <fact>.`. That line names the stale fact (line 93's `tests/conftest.py`) and its new value (`packages/kmctl/tests/conftest.py`, where `_pinned` sets `KMCTL_PINNED=1`). No existing line changed.
- Consistency: `tests/conftest.py` gets a new docstring that is true. The pyproject comment about `-p pytester` still holds. `.claude/rules/python-testing.md` says to keep plain builders in a plain module and fixtures in conftest, and this change now follows that. A grep found no other doc that names the root conftest.
- Eval rows: r1's command checks every clause of its fails_when. r2 runs all five pytest invocations. r3 greps each folder's conftest for `_uv_cache` and runs `test_network_retry.py`, whose source check now reads `helpers.py`. None of the tests is skipped or mocked away.

## Findings

None.

## Notes

The copied conftest in `run_generated` now relies on the outer process having `helpers` importable. If someone switched that fixture to `runpytest_subprocess`, it would fail loudly with an ImportError, not silently. That is fine as it stands. A one-line comment in the fixture would explain it, but nothing requires one.
