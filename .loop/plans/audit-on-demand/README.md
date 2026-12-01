---
type: plan
title: 'Plan: audit-on-demand'
description: The pull request reread runs only when someone starts it on a ready pull request, with workflow_dispatch on the pull request's branch, so its check can be required.
slug: audit-on-demand
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T19:30:00+00:00'
tags:
- plan
epic: null
depends_on: [audit-keeps-state]
priority: null
schema_version: '2.0'
---

# audit-on-demand

Relayed from: none

## Intent

Operator's decision, 2026-11-27: the reread is mandatory but manually
triggered, so it runs once a pull request is ready rather than on every push.
Today `.github/workflows/knowledge-audit.yml` runs on every `pull_request`
push, drafts included; over the 6 runs on pull request #83 each push
rerolled the same pages (spike:audit-keeps-state/1).

- **Trigger.** The workflow runs on `workflow_dispatch` only, with a
  required `pr` input, started on the pull request's branch:
  `gh workflow run knowledge-audit.yml --ref BRANCH -f pr=N`, or the Actions
  tab with that branch picked. A dispatch started with `--ref` runs at the
  branch's head and leaves its check there, the commit a pull request's
  required check reads (spike:audit-keeps-state/3).
- **Resolve.** The `previous` job, which already holds a read token, looks
  the pull request up first (`agent.py previous` on a dispatch): it refuses a
  closed or draft pull request, one from a fork, and one whose head is not
  the run's commit (started on the wrong branch, or pushed to since), and
  outputs the pull request's number, base branch and head commit. Then it
  fetches the previous report as today.
- **The action.** It takes `pr`, `base` and `head` inputs, which a dispatch
  workflow passes from the previous job's outputs; on a `pull_request`
  event it keeps reading them from the event, so a repository that stays on
  that trigger is unaffected. Audit mode accepts `workflow_dispatch` when
  `base` is given; publish and previous modes take `pr` from the input.
- **A refusal turns the check red.** GitHub counts a skipped job as
  passing a required check, so the audit job must never skip: it runs on
  `!cancelled()`, and its first step fails unless `needs.previous.result` is
  `success`. A dispatch on a draft, closed, fork or stale pull request, or on
  another pull request's branch, therefore leaves a failed `audit` check on
  the commit it ran at, never a passing one. The jobs drop today's
  `head.repo.full_name == github.repository` condition, which is false on a
  dispatch and would skip every job. In the starter's workflow a missing
  `AUDIT_API_KEY` fails the audit step, rather than skipping it, for the same
  reason. Publish runs only when the previous job succeeded.
- **Mandatory.** The operator marks the `audit` check required in branch
  protection. A push after a run leaves the new commit without the check,
  so the pull request waits for another run. A fork's pull request cannot be
  dispatched, so a required check blocks it.

This repository's workflow, the starter's, the how-to, the starter how-to
and a draft ADR 0061 follow, with a Correction on ADR 0060.

It worked when a dispatch on a ready same-repository pull request's branch
audits its head commit and posts the comment, and a closed, draft, fork or
stale one is refused before the audit runs and leaves a failed `audit`
check, never a skipped one.

## Problems

- P1: The reread runs on every push, drafts included, so a pull request in progress rerolls the same pages on each push and its check cannot be required only once the pull request is ready.

## Goals

- G1: The reread runs once a pull request is ready, when someone starts it, and its check can gate the merge.

## Outcomes

### O1: The agent resolves a dispatched pull request and refuses one it must not audit
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `action/agent.py`, `tests/test_agent.py`
- checked by: tests with a fake gh that `agent.py previous --pr N --resolve SHA` writes the number, base branch and head to `$GITHUB_OUTPUT` for an open, ready, same-repository pull request whose head is SHA, and exits 2 naming the reason for a closed, draft, fork or stale one, before fetching anything
- seen by: operator

### O2: The action runs on a dispatch with the resolved inputs
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O1
- touches: `action.yml`, `packages/kmctl/tests/test_action.py`
- checked by: tests that audit mode runs on `workflow_dispatch` with a `base` input and refuses it without; that the agent step passes `--base origin/BASE` and `--head HEAD` from the inputs on a dispatch and from the event on a pull request; that publish and previous take `pr` from the input; that previous mode resolves on a dispatch and exposes `pr`, `base` and `head` as outputs; and that every command the action builds parses with the real parser
- seen by: operator

### O3: This repository's and the starter's workflows run on dispatch only
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O2
- touches: `.github/workflows/knowledge-audit.yml`, `tests/scripts/test_workflows.py`, `starter/.github/workflows/{% if pr_audit %}knowledge-audit.yml{% endif %}.jinja`, `packages/kmctl/tests/test_starter.py`
- checked by: tests that each triggers on `workflow_dispatch` only with a required `pr` input, that no job carries the `pull_request` same-repository condition, that the previous job resolves and exposes outputs the audit and publish jobs read, that the audit job runs on `!cancelled()` and its first step fails unless the previous job succeeded (run in bash for both results), that publish runs only after a successful previous job, that the starter's key check fails without the key, that only the previous and publish jobs hold a token, and that their agent commands parse with the real parser
- seen by: operator

### O4: The docs and records follow
- kind: support
- goal: G1
- fixes: P1
- needs: O3
- touches: `docs/how-to/install-the-plugin-and-the-ci-action.md`, `docs/how-to/start-a-repository-with-kmctl-starter.md`, `.okf/decisions/0060-the-ci-agent-only-rereads-the-pages-a-pull-request-changed.md`, `new:.okf/decisions/0061-the-reread-runs-on-demand-on-a-ready-pull-request.md`
- checked by: an eval row that the how-to names `workflow_dispatch`, `--ref`, `-f pr=` and the required check, the starter how-to names `workflow_dispatch`, ADR 0061 is a draft, and ADR 0060's last Correction links it
- seen by: operator

## Could invalidate this plan

- 1. Dispatch: a dispatched run's check might not land on the pull request's head. spike:audit-keeps-state/3 settled it: a dispatch started with `--ref` on a branch ran at the branch head and left its check on that commit.
