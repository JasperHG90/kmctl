---
type: plan
title: 'Plan: ci-kmctl-paths-filter'
description: "CI runs kmctl's tests only when a change touches a file outside kmaudit's own package."
tags:
- plan
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-03T07:47:55+00:00'
slug: ci-kmctl-paths-filter
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# ci-kmctl-paths-filter

Relayed from: none

## Intent

After ci-kmaudit-paths-filter, `.github/workflows/ci.yml`'s `changes` job
gates the kmaudit test job, but the `kmctl` test job still runs on every
change. kmctl's tests read most of the repository (the action, `docs/`,
`.okf/`, `.claude/rules/`, the starter, scripts, workflows, the README, the
vendored okf validator, `packages/kmaudit/README.md` and kmaudit's
`packages/kmaudit/apm/apm.yml` files), so an allow-list
would miss files. Instead the `changes` job gets a second filter, with
`predicate-quantifier: every`, that says kmctl changed unless every changed
file is in kmaudit's own `src/`, `tests/` or `LICENSE` (its `pyproject.toml`
stays out, since kmctl's tests copy the tree, workspace members included,
into the builds they install);
a new path anywhere else runs kmctl's tests. Three kmctl tests scan kmaudit's
code with the rest of the tree (`test_no_file_mentions_kmctl_audit_outside_history`
in `test_no_audit.py`, `test_old_name_nowhere_outside_the_records` in
`test_repo_name.py`, `test_no_old_bar_exemption` in `test_apm_package.py`);
they move to `tests/test_repo_scans.py`, so the repo
test job, which stays ungated, runs them on every change. The `kmctl` job runs
only when that output is `true`, and the required `tests` check passes a
skipped `kmctl` only when the `changes` job succeeded and said `false`. The
outcome: a pull request that touches only kmaudit's code shows `kmctl`
skipped and `tests` green.

## Problems

- P1: The kmctl test job runs on every change, even one that touches only kmaudit's code.

## Goals

- G1: CI spends time on kmctl's tests only when a change can affect them.

## Outcomes

### O1: kmctl's tests skip on a kmaudit-only change, and tests still guards them
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `.github/workflows/ci.yml`, `tests/test_ci.py`, `tests/scripts/test_workflows.py`, `.okf/architecture/overview.md`, `packages/kmctl/tests/test_no_audit.py`, `packages/kmctl/tests/test_repo_name.py`, `packages/kmctl/tests/test_apm_package.py`, `new:tests/test_repo_scans.py`
- checked by: tests in tests/test_ci.py on the kmctl filter, the kmctl job's condition and the tests job's check, and a real kmaudit-only pull request that shows kmctl skipped
- seen by: operator

## Could invalidate this plan

- none
