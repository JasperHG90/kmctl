---
type: decision
title: "ADR 0070: Review due runs on demand, not in the briefing or CI"
description: "The session briefing shows no due count and the CI action runs kmctl check alone; review due runs when someone asks."
tags: [decision]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-30T18:34:03Z
status: stable
sources:
  - resource: "packages/kmctl/src/kmctl/briefing.py"
  - resource: "action/knowledge-ci.sh"
---

# ADR 0070: Review due runs on demand, not in the briefing or CI

## Context

The session briefing showed how many concepts were due for review, and the
CI action wrote `kmctl review due` to the job summary of every pull request:
all 42 merged into main since 2026-10-01. By design (ADR 0005) neither ever
failed anything for a due page, so no one was asked to act on either.

## Decision

We chose to run review due only when someone asks for it over showing it in
every briefing and every CI run, because a count nobody is asked to act on
costs briefing tokens and job-summary space and gets skipped.

Also rejected: failing CI on a due page, because a source change does not
make a page wrong, so audits stay report-only (ADR 0005).

## Consequences

- The briefing's state line lists live handoffs only, and its JSON has no
  `due` key.
- The CI action's checks mode runs `kmctl check` alone. It still fetches the
  full history and the base branch, which `kmctl check --base` reads.
- A person finds due pages by asking their agent, which runs
  `kmctl review due`.

## Supersedes

- [ADR 0029](0029-the-session-briefing-is-kmctl-s-only-hook-again.md): it relied on the briefing and the CI report to show what is behind, while its rule stays that the SessionStart briefing is kmctl's only hook and never blocks (I1).

## Corrections

- 2026-12-02: the briefing's state line names no handoffs and only says whether the setup is done (ADR 0080).
- 2026-12-07: the agent calls kmctl's `review_due` MCP tool; there is no `kmctl review due` verb ([ADR 0075](0075-kmctl-s-cli-keeps-the-verbs-people-and-scripts-run-and-agents-use-its-mcp-server.md)).
- 2026-12-07: the setup line also carries a docs note while the bundle has grown past what init writes and `docs/` has no Diataxis page ([ADR 0087](0087-check-warns-never-fails-on-a-grown-bundle-with-no-user-docs.md)).
