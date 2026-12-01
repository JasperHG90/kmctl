---
type: decision
title: "ADR 0076: Pull requests wait one working day before a forced merge"
description: "A blocked pull request waits one working day before anyone forces a merge."
tags: [decision]
generated:
  by: process:kmctl/0.18.0
  at: 2026-12-01T09:23:49Z
status: stable
verified:
  - by: human:JasperHG90
    at: 2026-12-01T09:30:03Z
---

# ADR 0076: Pull requests wait one working day before a forced merge

## Context

Some pull requests sit blocked on review. People have forced merges after an hour, and broke main twice.

## Decision

We chose a one-working-day wait before a forced merge over no rule because a day gives the reviewer time to answer.

## Consequences

- A blocked pull request waits one working day.
- After that, the author may merge and says so in the pull request.

