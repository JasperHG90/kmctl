---
type: decision
title: "ADR 0069: The summary is best-effort, with no ack and no freshness check"
description: "The agent updates .okf/summary.md when a change makes it wrong; kmctl summary ack, the .okf/.acks/ files, the freshness warning, --summary-current and the action's summary input go, and the 500-word warning stays."
tags: [decision]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-30T17:31:07Z
status: stable
sources:
  - resource: "packages/kmctl/src/kmctl/summary.py"
  - resource: "packages/kmctl/src/kmctl/checks.py"
  - resource: "action/knowledge-ci.sh"
---

# ADR 0069: The summary is best-effort, with no ack and no freshness check

## Context

Every concept change put `.okf/summary.md` behind, so a pull request failed
CI until someone edited the summary or ran `kmctl summary ack`: 16 of 194
non-loop commits here since 2026-10-01 wrote an ack, and every accept of a
draft decision needed an ack or a summary edit. An ack says the summary
still holds without showing that anyone read it, so the check mostly
measured whether the ack ran.

## Decision

We chose a best-effort summary, which the agent updates when a change makes
it wrong and nothing checks for being current, over a freshness check with
an ack, because the check cost a commit on most changes to the bundle and an
ack does not show that anyone read the summary.

Also rejected: keeping the check as a warning only, because a warning on
every concept change is noise people learn to skip; exempting accepts,
because any other concept change still needed an ack.

## Consequences

- **Nothing fails or warns because the summary is behind:** not
  `kmctl check`, the CI action or the briefing. The okf-bundle rule and the
  `CLAUDE.md` block tell the agent to update it when a change makes it wrong.
- **`kmctl summary ack`, `.okf/.acks/` and `--summary-current` are gone.** A
  workflow that still passes `summary:` to the action gets GitHub's warning
  about an unknown input, and nothing else changes for it.
- **The summary can drift.** A reader who doubts it follows its links to the
  concepts, which `kmctl review due` keeps listing as their sources change.

## Supersedes

- [ADR 0027](0027-the-bundle-opens-with-a-summary-that-kmctl-keeps-in-step.md): its freshness rule, `kmctl summary ack` and the briefing's summary state go, while its summary at `.okf/summary.md`, written by `kmctl init`, linked from `.okf/index.md` and read first, stays with its four sections and the `kmctl check` warning (failing with `--strict`) on a body over 500 words.
- [ADR 0048](0048-kmctl-summary-ack-writes-one-file-per-ack-so-branches-merge-without-a-conflict.md): there are no ack files.
- [ADR 0054](0054-a-verify-does-not-put-the-summary-behind.md): there is no freshness rule left to exempt a change from.
- [ADR 0056](0056-the-ci-action-fails-a-pull-request-whose-summary-is-behind.md): `--summary-current` and the action's `summary:` input go.
- [ADR 0058](0058-a-draft-decision-does-not-put-the-summary-behind.md): there is no freshness rule left to exempt a change from.

## Corrections

- 2026-12-07: review due is kmctl's `review_due` MCP tool, not a CLI verb ([ADR 0075](0075-kmctl-s-cli-keeps-the-verbs-people-and-scripts-run-and-agents-use-its-mcp-server.md)).
