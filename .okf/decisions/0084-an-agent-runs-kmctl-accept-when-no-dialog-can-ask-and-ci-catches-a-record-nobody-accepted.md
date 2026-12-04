---
type: decision
title: "ADR 0084: An agent runs kmctl accept when no dialog can ask, and CI catches a record nobody accepted"
description: "With no accept dialog, an agent runs kmctl accept once the author says yes in chat; CI fails any added record no person accepted."
tags: [decision]
generated:
  by: process:kmctl/1.1.0
  at: 2026-12-04T15:15:17Z
status: stable
sources:
  - resource: "packages/kmctl/src/kmctl/mcp_server.py"
  - resource: "packages/kmctl/src/kmctl/checks.py"
  - resource: "packages/kmctl/src/kmctl/accept.py"
  - resource: "action/agent.py"
related:
  - /decisions/0074-agents-drive-kmctl-through-its-mcp-server-and-accept-a-decision-only-through-a-dialog.md
  - /decisions/0068-accepting-a-draft-decision-names-the-person.md
  - /decisions/0072-a-pull-request-fails-only-on-the-drafts-it-adds-and-its-author-accepts-them-by-commit-suggestion.md
verified:
  - by: human:JasperHG90
    at: 2026-12-04T16:46:33Z
---

# ADR 0084: An agent runs kmctl accept when no dialog can ask, and CI catches a record nobody accepted

## Context

ADR 0074 let an agent accept a decision only through the MCP dialog.
Claude Code in VS Code shows no dialog and Antigravity cancels it, so
there the agent had no accept path. On one pull request an agent told its
author that CI fails on any draft, then set three records to `stable` by
hand. CI passed: it looked only for drafts. kmctl did the same itself:
its `new` tool wrote decisions stable unless told otherwise, and 9 of the
17 records this repository added since ADR 0068 have no person named.

### Who this affects

Authors whose agent client has no dialog, the agents that draft and
accept records for them, and reviewers who trust that a merged record was
accepted.

## Decision

We decided that, where no dialog can ask, the agent runs `kmctl accept N`
once the author says accept in chat. A record a change adds counts as
accepted only when a `verified` entry names a person, whatever its status
says, and `new` writes decisions as drafts.

We made this choice because agents without a dialog hand-edited the status
instead, and CI could not tell.

We prefer it over refusing, as ADR 0074 did, because a refusal pushed
agents to the hand edit. We prefer it over a typed confirm argument on the
tool, because that adds a second accept path for the same weak proof.

- An agent **MUST NOT** run `kmctl accept` before the author says accept.
- An agent **MUST NOT** set `status` by hand; it **MAY** push a draft.
- `kmctl check --no-drafts` **MUST** fail an added record with no person
  in `verified`, and the CI action **MUST** suggest accepting it.

## Consequences

### What becomes easier

- An author in VS Code or Antigravity accepts in chat or on the pull
  request.
- A hand-set `stable` no longer passes review unaccepted.
- Agents push drafts and leave acceptance to the author.

### What becomes harder

- A new repository's first pull request waits on ADR 0001's acceptance.
- `new` needs `draft: false` to write an accepted record.

### Risks we accept

- A CLI accept proves less than a dialog that the person said yes; an
  agent could run it unasked.
- The check cannot tell a real accept from a `verified` entry an agent
  typed by hand.

## Revisit when

- VS Code's Claude Code or Antigravity shows MCP dialogs.
- A review finds an accept the author never gave.

## Supersedes

- The accept a decision only through a dialog of [ADR 0074](0074-agents-drive-kmctl-through-its-mcp-server-and-accept-a-decision-only-through-a-dialog.md): with no dialog, the agent runs kmctl accept once the author says accept in chat.

## Corrections

- 2026-12-04: `new` with `draft: false` writes status `stable` but no `verified` entry, so `kmctl check --no-drafts` still fails it as unaccepted; only `kmctl accept` or a Commit suggestion accepts a record.
