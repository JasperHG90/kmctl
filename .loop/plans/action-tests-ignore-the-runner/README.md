---
type: plan
title: 'Plan: action-tests-ignore-the-runner'
description: kmctl's action tests run each script with the GitHub variables the test sets and none of the runner's own, so they pass on a pull request run in CI as they do locally.
slug: action-tests-ignore-the-runner
epic: kmctl-structure-only
depends_on: []
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T09:37:48+00:00'
---

# action-tests-ignore-the-runner

Relayed from: end-to-end check 4 on 2026-12-01 (pull request #92), which
the operator saw fail: "CI faileed".

## Intent

Measured: on pull request #92's CI run 46616148225, 10 tests in
`packages/kmctl/tests/test_action.py` failed, among them
`test_script_passes_and_writes_the_check_report` and
`test_drafts_pass_on_a_draft_pull_request`. Each runs
`action/knowledge-ci.sh` in a scratch repository with `env=os.environ | {...}`,
so it inherits the runner's `GITHUB_EVENT_NAME=pull_request` and
`GITHUB_BASE_REF`. The script then runs `kmctl check --base
origin/<base>`, which the scratch repository lacks: "git finds no branch or
commit 'origin/e2e/structure-only'". Locally no `GITHUB_*` variable is set,
so the gates pass; every pull request run in this repository's CI fails.
Users are not affected: their checkout has the base branch.

Give `test_action.py` one helper that builds a subprocess environment from
`os.environ` with every `GITHUB_*` variable removed, then adds what the
test sets, and use it at each place the file builds one (lines 21, 77,
452, 558, 608, 747). `tests/test_agent.py` already clears these variables
with an autouse fixture; check the repository's other tests that run
action scripts for the same leak.

It worked when the tests pass with the runner's pull request variables set
(`GITHUB_EVENT_NAME=pull_request`, `GITHUB_BASE_REF=some-branch`,
`GITHUB_EVENT_PATH` to a payload) as they do without them.

## Problems

- P1: kmctl's action tests read the CI runner's own GitHub variables, so they fail on every pull request run in this repository

## Goals

- G1: The action tests give the same result in CI on a pull request as locally

## Outcomes

### O1: The action tests strip the runner's GitHub variables
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/tests/test_action.py`
- checked by: the whole file passes with GITHUB_EVENT_NAME=pull_request, GITHUB_BASE_REF and GITHUB_EVENT_PATH set in the outer environment
- seen by: operator

## Could invalidate this plan

- none
