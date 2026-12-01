---
type: decision
title: "ADR 0076: The knowledge audit runs when a pull request is marked ready, and /audit reruns it"
description: "The audit starts when a pull request is marked ready and again on a member's /audit comment; the Actions form stays as a fallback."
tags: [decision]
generated:
  by: process:kmctl/0.18.0
  at: 2026-12-01T14:42:47Z
status: stable
sources:
  - resource: ".github/workflows/knowledge-audit.yml"
  - resource: "action.yml"
  - resource: "action/agent.py"
---

# ADR 0076: The knowledge audit runs when a pull request is marked ready, and /audit reruns it

## Context

The audit ran only when someone opened the Actions tab and typed a pull
request number
([ADR 0061](0061-the-reread-runs-on-demand-on-a-ready-pull-request.md)).
Until then a required `audit` status sat pending.

## Decision

We chose to run the audit when a pull request is marked ready, and again on
a `/audit` comment from an owner, member or collaborator, over a dispatch
alone, because the people who need the audit are already on the pull
request.

Also rejected: a run on every push, because each one rereads the same pages
and costs a model call.

## Consequences

- A comment's run holds the default branch's secrets and OIDC claims, so it
  runs `agent.py` from the workflow's own commit and reads the pull
  request's head as data only; no code from the pull request runs.
- The previous job compares no head on a comment, since that run's commit is
  the default branch; the audit checks out the head it resolves.
- The Actions form stays as the fallback.

## Supersedes

- The on-demand trigger of the audit of [ADR 0061](0061-the-reread-runs-on-demand-on-a-ready-pull-request.md): marking a pull request ready starts the audit, and a /audit comment reruns it, so nobody has to open the Actions tab.
