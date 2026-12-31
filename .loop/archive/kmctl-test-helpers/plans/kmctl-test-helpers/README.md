---
type: plan
title: 'Plan: kmctl-test-helpers'
description: kmctl's tests import their shared helpers from a helpers module, not from conftest, so the repository-wide conftest goes back to tests/ and pyproject drops its isort workaround.
slug: kmctl-test-helpers
epic: kmctl-structure-only
depends_on: []
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T02:03:39+00:00'
---

# kmctl-test-helpers

Relayed from: the operator asked why `conftest.py` sits at the repository root.

## Intent

kmctl's tests import helpers with `from conftest import ...` (17 test
files under `packages/kmctl/tests/`). With two files named `conftest.py`
(`tests/conftest.py` and `packages/kmctl/tests/conftest.py`), one pytest
call that collects both folders can bind the name `conftest` to the wrong
one, so `kmctl-drop-log-writes` moved `tests/conftest.py` to the root,
where pytest loads it first, and told ruff's isort that `conftest` is third
party. Both are workarounds.

Move the plain helpers (functions and constants, not fixtures) out of
`packages/kmctl/tests/conftest.py` into `new:packages/kmctl/tests/helpers.py`
and import them with `from helpers import ...`. Fixtures stay in
`packages/kmctl/tests/conftest.py`. Move the root `conftest.py` back to
`new:tests/conftest.py` and drop `known-third-party = ["conftest"]` from
`pyproject.toml`.

The root conftest's autouse session fixture `_uv_cache` also serves
kmaudit's tests (`packages/kmaudit/tests`, a package with no conftest of its
own, whose integration tests start uv and uvx). It gets a copy in
`new:packages/kmaudit/tests/conftest.py`; that folder is a package, so its
conftest has no name clash. kmctl's conftest already has its own.

kmctl's network-retry hook (`NETWORK_ERRORS`, `RUNS`,
`RETRY_DELAY_SECONDS`, `_network_failure` and the hook itself) stays in
`packages/kmctl/tests/conftest.py`, because `test_network_retry.py` copies
that file into a pytester folder to test it. `apm_install` moves to
`helpers.py`, so that test's source check (`CONFTEST`, which looks for a
function named `apm_install`) reads `helpers.py` instead.

It worked when no test imports from `conftest`, the root holds no
`conftest.py`, and `uv run pytest -q` (which collects both folders in one
call) and `uv run pytest -q -m integration` pass, as do the single-folder
runs `uv run pytest -q packages/kmctl/tests`, `uv run pytest -q tests` and
`uv run pytest -q packages/kmaudit/tests`, and each of the three test folders
sets its own uv cache.

Not in scope: renaming helpers or changing what any test asserts.

## Problems

- P1: kmctl's tests import helpers from a module named conftest, so a second conftest.py in the repository has to sit at the root and ruff needs an isort exception

## Goals

- G1: Test helpers live in an ordinary module, and each conftest.py sits beside the tests it serves

## Outcomes

### O1: kmctl's tests import their helpers from helpers.py, and the repository conftest is back in tests/
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/tests/conftest.py`, `new:packages/kmctl/tests/helpers.py`, `conftest.py`, `new:tests/conftest.py`, `new:packages/kmaudit/tests/conftest.py`, `packages/kmctl/tests/test_network_retry.py`, `pyproject.toml`, `packages/kmctl/tests/test_adr_audit_fixes.py`, `packages/kmctl/tests/test_antigravity.py`, `packages/kmctl/tests/test_apm_package.py`, `packages/kmctl/tests/test_cli.py`, `packages/kmctl/tests/test_decision_accept.py`, `packages/kmctl/tests/test_docs.py`, `packages/kmctl/tests/test_doctor.py`, `packages/kmctl/tests/test_handoff_key.py`, `packages/kmctl/tests/test_help.py`, `packages/kmctl/tests/test_init.py`, `packages/kmctl/tests/test_mv.py`, `packages/kmctl/tests/test_new_concept.py`, `packages/kmctl/tests/test_okf_fields.py`, `packages/kmctl/tests/test_pin.py`, `packages/kmctl/tests/test_starter.py`, `packages/kmctl/tests/test_summary.py`, `packages/kmctl/tests/test_supersede.py`
- checked by: a grep finds no `from conftest import` and no root `conftest.py`; the full, integration and single-folder pytest runs pass; ruff passes without the isort exception
- seen by: nobody

## Could invalidate this plan

- none
