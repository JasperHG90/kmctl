---
type: plan
title: 'Plan: ci-kmaudit-paths-filter'
description: "CI runs kmaudit's tests only when a change touches kmaudit or the files its tests depend on."
tags:
- plan
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-03T07:08:24+00:00'
slug: ci-kmaudit-paths-filter
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# ci-kmaudit-paths-filter

Relayed from: none

## Intent

`.github/workflows/ci.yml` runs the `kmaudit` test job on every pull request
and every push to main, even when the change touches nothing kmaudit's tests
read. kmaudit does not depend on kmctl, so its tests only need
`packages/kmaudit/**`, the workspace's `pyproject.toml` and `uv.lock`,
`ci.yml` itself, and two files outside the package they read:
`docs/reference/kmaudit-commands.md` (`test_mcp.py`) and ADR 0043
(`test_cli_slim.py`). After this ticket a new `changes` job runs
`dorny/paths-filter` (pinned by commit, as every action here is; on a push
to main it checks out the full history first, since the filter diffs with git
there) and the `kmaudit` job runs only when one of those paths changed. The
required `tests` check accepts a skipped `kmaudit` only when the `changes` job
succeeded and its output is `false`, so a `kmaudit` skipped because an
earlier job, or the filter itself, failed still fails `tests`. The
outcome: a pull request that touches only kmctl or docs shows `kmaudit`
skipped and `tests` green; one that touches `packages/kmaudit/` runs it.

## Problems

- P1: The kmaudit test job runs on every change, even one that touches nothing its tests read.

## Goals

- G1: CI spends time on kmaudit's tests only when a change can affect them.

## Outcomes

### O1: kmaudit's tests run only when its paths change, and tests still guards them
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `.github/workflows/ci.yml`, `tests/test_ci.py`, `.okf/architecture/overview.md`
- checked by: tests in tests/test_ci.py on ci.yml's changes job, the kmaudit job's condition and the tests job's check, and a real pull request that shows kmaudit skipped
- seen by: operator

## Could invalidate this plan

- none
