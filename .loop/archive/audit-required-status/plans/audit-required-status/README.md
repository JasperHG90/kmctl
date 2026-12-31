---
type: plan
title: 'Plan: audit-required-status'
description: The pull request reread reports a commit status named audit on the pull request's head, pending until someone runs it, so main can require it.
slug: audit-required-status
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-28T09:36:04+00:00'
---

# audit-required-status

Relayed from: none

## Intent

The operator wants the reread a required check on every pull request, with a
"run this workflow" button. Making `audit` required in main's ruleset blocked
pull request #83 although its `audit` check had passed: GitHub counts only
check runs from runs tied to the pull request, and a `workflow_dispatch` run
is not, so its `audit` check run never showed in the pull request's checks.
The operator had `audit` taken out of the ruleset until this is fixed.

A commit status works where the check run did not. A status a dispatch run
posts with its own `GITHUB_TOKEN` shows in a pull request's checks, created
by the GitHub Actions app the ruleset names (spike:audit-required-status/1),
and a ruleset entry `{context, integration_id: 15368}` accepts it: a pull
request blocked on that context became mergeable once a dispatch run posted
it (spike:audit-required-status/2).

- **Pending on every push.** A new workflow,
  `.github/workflows/knowledge-audit-pending.yml`, runs on `pull_request`
  (opened, synchronize, reopened, ready_for_review) with `statuses: write`
  and nothing else: no checkout, no secret, no model. Its job is never
  named `audit`: a `pull_request` job's check run counts for the pull
  request, so a green job named `audit` would satisfy the required check
  with no reread. It runs only for a pull request from the same repository,
  since a fork's gets a read-only token. It posts the status `audit` as
  pending on the pull request's head commit (`pull_request.head.sha`, not
  the merge commit `github.sha` names), with the description
  "Run the knowledge audit on this branch" and a Details link to the
  knowledge-audit workflow's page, whose Run workflow button starts it. That
  link is the button. A fork's pull request gets no pending status, and a
  required `audit` blocks it, as before.
- **Settled by the run.** The audit workflow's publish job gets `statuses:
  write` and, after posting the comment, sets `audit` on the resolved head
  commit: success when the audit job succeeded (findings never fail it),
  failure when it failed. A refused dispatch leaves the pending status in
  place, so the pull request stays blocked. `agent.py status SHA STATE
  --url URL` posts it with gh.
- **The action.** A new `mode: pending` posts the pending status, and
  publish mode sets the final one when given `head` and `audit_result`
  inputs, so a repository using the action gets both. The starter template
  writes the pending workflow next to the audit workflow when `pr_audit` is
  yes. A composite action cannot set token permissions, so the starter's
  pending workflow and its publish job declare `statuses: write`
  themselves, and copier's `pr_audit` help names both files.
- **Required again.** Once this is on main and a pull request shows `audit`
  pending, then success after a run, `audit` goes back into main's ruleset.

It worked when a push leaves `audit` pending on the pull request with a link
to the workflow, a successful run turns it green, a failed audit turns it
red, and with `audit` required a pull request merges only after a run.

## Problems

- P1: A required `audit` blocks every pull request, because the dispatched run's check run is not one GitHub counts for a pull request, and the pull request shows no way to start the run.

## Goals

- G1: Main can require the reread on every pull request, and the pull request shows where to start it.

## Outcomes

### O1: agent.py posts the audit status
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `action/agent.py`, `tests/test_agent.py`
- checked by: a test with a fake gh that `agent.py status SHA STATE --url URL` posts `repos/{owner}/{repo}/statuses/SHA` with context `audit`, that state, a description per state and the target URL, and refuses a state other than pending, success or failure
- seen by: operator

### O2: The pending workflow and the publish job set the status
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O1
- touches: `new:.github/workflows/knowledge-audit-pending.yml`, `.github/workflows/knowledge-audit.yml`, `tests/scripts/test_workflows.py`
- checked by: tests that the pending workflow runs on pull_request with only `statuses: write`, no checkout and no secret, guards on a same-repository pull request, names no job `audit`, and posts `audit` pending on `pull_request.head.sha` with a link to the knowledge-audit workflow; that the audit workflow's publish job has `statuses: write`, runs after a resolved pull request, and posts success or failure on the resolved head from the audit job's result; and that every agent command parses with the real parser
- seen by: operator

### O3: The action and the starter carry it
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O1
- touches: `action.yml`, `packages/kmctl/tests/test_action.py`, `new:starter/.github/workflows/{% if pr_audit %}knowledge-audit-pending.yml{% endif %}.jinja`, `starter/.github/workflows/{% if pr_audit %}knowledge-audit.yml{% endif %}.jinja`, `copier.yml`, `packages/kmctl/tests/test_starter.py`
- checked by: tests that `mode: pending` posts the pending status and publish mode sets success or failure from `audit_result` on `head`; that the starter writes the pending workflow with pr_audit and not without, pinned to kmctl_ref with its anchor, with `statuses: write` declared, no job named `audit` and a same-repository guard; and that the starter's publish job declares `statuses: write` and passes the audit result and head
- seen by: operator

### O4: The docs and ADR 0061 follow
- kind: support
- goal: G1
- fixes: P1
- needs: O2, O3
- touches: `docs/how-to/install-the-plugin-and-the-ci-action.md`, `docs/how-to/start-a-repository-with-kmctl-starter.md`, `.okf/decisions/0061-the-reread-runs-on-demand-on-a-ready-pull-request.md`
- checked by: an eval row that the how-to names the pending workflow, the `audit` commit status and its Details link, and that ADR 0061's last Correction says a required check reads the `audit` status, not the dispatched check run
- seen by: operator

## Could invalidate this plan

- 1. Counting: a status posted by a dispatch run might not count for a pull request's required check. spike:audit-required-status/1 showed it in a pull request's rollup, created by github-actions[bot]; spike:audit-required-status/2 showed a ruleset requiring that context from integration 15368 unblock the pull request once the dispatch run posted it.
