---
type: verdict
title: 'Verdict: draft-prs-stay-quiet plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of draft-prs-stay-quiet: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-01T08:51:37+00:00'
slug: draft-prs-stay-quiet
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach holds: a draft guard in the action's pending and suggest steps
does what the ticket asks for every caller that goes through the action, and
ready_for_review re-runs both. One scope gap: this repository's own pending
workflow posts the status with gh api instead of the action, so the fix
misses it. Revise the scope and touches; the plan does not need rethinking.

## Checked

- action.yml lines 299-336: pending (status via agent.py) and suggest steps
  read the pull_request event, take inputs pr/base/head otherwise; a guard on
  `github.event.pull_request.draft` or GITHUB_EVENT_PATH fits both, and a
  workflow_dispatch with explicit inputs has no draft field and keeps acting.
- action/agent.py `suggest` (line 1732) and `status` (line 1448): neither
  reads the event payload today; the guard can sit in either layer.
- .github/workflows/ci.yml: pull_request types include ready_for_review; the
  suggest job uses `./` with mode suggest, so it gets the guard.
- .github/workflows/knowledge-audit-pending.yml: types include
  ready_for_review, but the step is a raw `gh api` POST, not the action (p1).
  tests/scripts/test_workflows.py around line 1574 asserts that single-step,
  no-checkout shape.
- starter/.github/workflows: the pending template uses the action with mode
  pending and lists ready_for_review, so it gets the guard with no edit. The
  starter ci.yml has no suggest job, so nothing to cover there.
- R1: GitHub's required status checks gate merging only; marking a draft
  ready is not gated by them. On a draft with no `audit` status the rule
  shows it as expected/missing, which blocks merging (a missing required
  status never counts as passing), and the draft cannot merge anyway. On
  ready_for_review the pending run posts `pending` on the head SHA, so the
  state after ready matches today's. R1 is settled by this reasoning.
- Exit 0 no-op: the pending job is named "mark the knowledge audit pending",
  not audit, so its green check run never satisfies the required `audit`
  context; a skip leaves the context missing, not green. Nothing is stuck
  once ready, because ready_for_review posts it.

## Findings

- p1: this repository's knowledge-audit-pending.yml bypasses the action, so
  the in-action guard does not stop pending statuses on drafts here; the
  outcome's touches and the eval miss it.

## Notes

A pull request converted back to draft keeps its earlier pending status on
the old head; later pushes post none. That is acceptable and not a finding.
