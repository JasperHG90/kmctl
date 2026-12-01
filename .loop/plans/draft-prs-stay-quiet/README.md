---
type: plan
title: 'Plan: draft-prs-stay-quiet'
description: The kmctl action's pending and suggest modes do nothing on a draft pull request and run when it is marked ready for review, so a draft gets no pending audit status and no Commit suggestion comments.
slug: draft-prs-stay-quiet
epic: kmctl-structure-only
depends_on: []
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T08:49:11+00:00'
---

# draft-prs-stay-quiet

Relayed from: the operator, during the end-to-end checks on 2026-12-01:
"Knowledge audit etc. should also not run in CI for draft PRs."

## Intent

The knowledge audit itself already refuses a draft pull request (mode
`previous` in `action.yml` turns one away). Two other modes still act on
every push to a draft: `pending` (`action.yml` line 303) posts the required
`audit` commit status as pending, and `suggest` (line 321,
`action/agent.py` `suggest`) posts a Commit suggestion comment on each
draft decision the pull request adds. Both fire on every `opened`,
`synchronize` and `reopened` event of a draft, so the effect is certain:
each push to a draft pull request posts a status and may post comments the
author does not want yet.

Make both modes a no-op that says why when the event is a pull request whose
`draft` is true, reading the event payload as `action/knowledge-ci.sh`
already does. Both workflows that call them (this repository's `ci.yml`
and the starter's `knowledge-audit-pending.yml`) already list
`ready_for_review`, so marking the pull request ready runs both. The check
lives in the action, so every repository on the action gets it without a
workflow edit. `kmctl check` (mode `checks`) keeps running on drafts: it is
fast and never fails a draft pull request on its draft decisions.

This repository's own `.github/workflows/knowledge-audit-pending.yml`
does not call the action: its one step posts the status with `gh api`, a
shape `tests/scripts/test_workflows.py` pins. It gets the same skip in its
job's `if` (`!github.event.pull_request.draft`), and the test pins that.

A skipped pending run leaves the required `audit` status missing, not
passed: the job is not named `audit`. Required checks only block merging,
never marking a draft ready, and a draft cannot merge; `ready_for_review`
then posts the pending status as today.

It worked when, on a draft pull request's event payload, `pending` posts no
status and `suggest` posts no comment and both exit 0 with a line saying
the pull request is a draft; on a ready one both act as today.

## Problems

- P1: On a draft pull request, the action posts a pending audit status and Commit suggestion comments on every push, before the author asked for review

## Goals

- G1: A draft pull request gets no audit status and no suggestion comments until it is marked ready for review

## Outcomes

### O1: The pending and suggest modes skip a draft pull request and act once it is ready
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `action.yml`, `action/agent.py`, `.github/workflows/knowledge-audit-pending.yml`, `tests/scripts/test_workflows.py`, `tests/test_agent.py`, `packages/kmctl/tests/test_action.py`, `docs/how-to/install-the-plugin-and-the-ci-action.md`
- checked by: tests that feed each mode a draft and a ready pull_request payload and assert no status or comment call on the draft, the usual call on the ready one, and exit 0 with the skip line
- seen by: operator

## Could invalidate this plan

- none
