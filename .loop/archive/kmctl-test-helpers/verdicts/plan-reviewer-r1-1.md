---
type: verdict
title: 'Verdict: kmctl-test-helpers plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of kmctl-test-helpers: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-01T02:05:41+00:00'
slug: kmctl-test-helpers
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach works: pytest uses the default prepend import mode, packages/kmctl/tests and tests/ have no `__init__.py`, no module named `helpers` is importable from the environment, and pytest does not collect `.okf/prototypes/audit-cli/tests/helpers.py` because it skips dot folders. Every name the 17 files import from conftest is a plain function or constant, not a fixture. The plan fails on two scope gaps in its touches. Moving the root conftest drops the uv-cache fixture for kmaudit's tests (p1). test_network_retry.py reads conftest.py's source, and moving apm_install breaks it (p2).

## Checked

- Read the plan, the signed eval rows, conftest.py, packages/kmctl/tests/conftest.py, pyproject.toml's ruff isort and pytest config, and `git log -p --follow conftest.py` (fb1795bd moved it from tests/ to the root; 1ebaa917 added the uv cache).
- packages/kmctl/tests/conftest.py defines its own autouse session `_uv_cache`, so kmctl runs keep the cache after the move. That settles the dispatcher's third question for kmctl.
- packages/kmaudit/tests has `__init__.py`, no conftest, and integration tests that start uv/uvx (test_independent.py:46, test_apm_package.py:150). Today only the root conftest covers them.
- Grepped every `from conftest import` and `conftest` reference under packages/ and tests/. The imported names are HAND_LOG, DECISION_BAR, CORRECTION_FIX, okf_validate, plain, tree_repo, bumped_version and apm_install: all plain, none fixtures. The one other reference is test_network_retry.py's CONFTEST path.
- `uv run python -c "import helpers"` gives ModuleNotFoundError, so nothing shadows the new module.

## Findings

- p1: moving the root conftest to tests/ drops the per-run uv cache for packages/kmaudit/tests. The plan must say where kmaudit's fixture goes.
- p2: test_network_retry.py reads conftest.py's source with an AST lookup of apm_install and a pytester copy of the retry hook. It is missing from touches, and the plan does not say how it follows the split.

## Notes

The `Could invalidate this plan` section says none. Neither finding needs a spike: both are about what the plan names, not whether the approach runs. One ticket is still the right size.
