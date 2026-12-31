---
type: plan
title: 'Plan: ci-skip-accept-only'
description: A pull request push that only accepts decisions skips CI's four test jobs, and the required tests check still passes.
tags:
- plan
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T11:45:48+00:00'
slug: ci-skip-accept-only
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# ci-skip-accept-only

Relayed from: none

## Intent

Accepting a draft decision on a pull request (kmctl accept, or the Commit
suggestion the CI action posts) pushes a commit that changes only the record's
front matter, and CI reruns every job: about 6 of its 6.5 job-minutes are the
four test jobs (`kmctl` 164s, `repo` 91s, `kmaudit` 53s, `starter` 41s on run
46872373886). The operator wants an accept not to rerun the pipeline.

Today the test jobs `need: knowledge`, and on a ready pull request knowledge
fails on the draft it adds (ADR 0072), so the push before an accept never ran
the tests (run 46754807925: knowledge failed, all four test jobs skipped).
This ticket makes the four test jobs need `prek` instead, so the push that
adds a draft runs the tests, and then lets an accept-only push reuse that
result. After it, a pull request push whose commits since the newest commit
with green kmctl, kmaudit, repo and starter jobs are all accept-only, where
that green run tested against the same base commit as this push, runs
`prek`, `knowledge` and `suggest` and skips the four test jobs, and the
required `tests` check passes. A commit is accept-only when every file it
changes is a `.okf/decisions/` record and its new text equals what
`kmctl.accept.accepted_text` writes from the old text, for the `verified`
entry the commit added. Pushes to main and every other push run the full CI.

## Problems

- P1: A pull request push that only accepts decisions reruns all four test jobs although no code, test or doc a test reads changed.
- P2: The test jobs need knowledge, so on a ready pull request the push that adds a draft skips them, and no green test run exists for an accept to reuse.
- P3: The required `tests` check fails unless all three of its test jobs succeeded, so a skipped test job would turn it red.

## Goals

- G1: Accepting a decision on a pull request costs only the jobs that can change their answer: prek, knowledge and suggest, without merging code whose tests did not pass against the current base.

## Outcomes

### O1: A script says whether a pull request push needs the test jobs
- kind: support
- goal: G1
- fixes: P1
- needs: none
- touches: `new:scripts/accept_only.py`, `new:tests/scripts/test_accept_only.py`
- checked by: tests that it answers skip for an accept-only commit (one record, several records, CRLF) whose newest ancestor with green test jobs, tested against the same base commit, is its parent or is reached only through accept-only commits, and run for any other change to a record (body, a second field, status other than draft to stable, a non-human verified entry), any file outside `.okf/decisions/`, an ancestor whose test jobs failed, were skipped or never ran, a green run against a different base commit, or a walk longer than its cap
- seen by: calling code

### O2: The test jobs run when knowledge fails
- kind: support
- goal: G1
- fixes: P2
- needs: none
- touches: `.github/workflows/ci.yml`, `tests/test_ci.py`
- checked by: a test in `tests/test_ci.py` that `kmctl`, `kmaudit`, `repo` and `starter` need `prek` and not `knowledge`
- seen by: operator

### O3: CI skips the four test jobs on an accept-only push, and the tests check passes
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O1, O2
- touches: `.github/workflows/ci.yml`, `tests/test_ci.py`
- checked by: tests in `tests/test_ci.py` that a `changes` job runs `scripts/accept_only.py` on pull requests only with `actions: read`, that the four test jobs run unless it says skip, that `prek`, `knowledge` and `suggest` do not depend on it
- seen by: operator

### O5: The required tests check passes on an accept-only skip and on nothing else
- kind: support
- goal: G1
- fixes: P3
- needs: O3
- touches: `.github/workflows/ci.yml`, `tests/test_ci.py`
- checked by: a test in `tests/test_ci.py` that the `tests` job passes when kmctl, kmaudit and repo succeeded, or were skipped when `changes` said skip, and fails otherwise
- seen by: operator

### O4: The choice is recorded and the CI explainer says when tests run and are skipped
- kind: support
- goal: G1
- fixes: P2
- needs: O3
- touches: `new:.okf/decisions/0080-a-pull-request-push-that-only-accepts-decisions-skips-the-test-jobs.md`, `.okf/decisions/index.md`, `.okf/architecture/overview.md`
- checked by: kmctl check passes with the draft record, which says why the test jobs need prek rather than knowledge and why accept-only pushes skip them rather than using paths-ignore or skipping knowledge
- seen by: operator

## Could invalidate this plan

- R1: `accepted_text` may not reproduce a real accept commit byte for byte, so the script would never say skip. Settled: spike:ci-skip-accept-only/1 rebuilt commit 49d58bbb's record from its parent with `accepted_text`, byte for byte.
