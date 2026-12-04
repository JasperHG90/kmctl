---
type: decision
title: "ADR 0074: Agents drive kmctl through its MCP server and accept a decision only through a dialog"
description: "kmctl mcp serves kmctl's verbs as MCP tools at the package's release tag; its accept tool writes only when the person answers a dialog."
tags: [decision]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-30T21:55:20Z
status: stable
sources:
  - resource: "packages/kmctl/src/kmctl/mcp_server.py"
  - resource: "packages/kmctl/apm/apm.yml"
---

# ADR 0074: Agents drive kmctl through its MCP server and accept a decision only through a dialog

<!-- Write for a teammate who has 30 seconds. Use short words and the active voice. Use a plain word where one works, not jargon. Do not hedge. Put one idea in each sentence. The title is the decision as a sentence. Keep the body to 200 words and the description to 25: kmctl check warns past those and fails past 400 and 40. Put detail in a linked prototype or the pull request. -->

## Context

<!-- At most three sentences: the problem and what forced a choice. -->

`kmctl decision accept` ran for whoever typed it: all 12 accepts in this
repository's log came in commits Claude co-wrote. [The elicitation prototype](../prototypes/mcp-elicitation/README.md)
showed that an MCP tool can ask the person in a dialog the agent cannot
answer, in Claude Code but not in Antigravity.

## Decision

<!-- One sentence: "We chose X over Y because Z." If you rejected more options, add one line: "Also rejected: A, because ...; B, because ...", with a short reason for each. -->

We chose a stdio MCP server, `kmctl mcp`, whose `accept` tool writes only on
the person's Accept in a dialog, over agents running CLI verbs, because only
a dialog shows that the person, not the agent, said yes.

Also rejected: a boolean on the form, because Accept with the box unticked
contradicts it; a server installed on its own, because the package's
release tag keeps its tools in step with the skills.

## Consequences

<!-- At most three bullets: what changes for the team. -->

- kmctl's APM package declares the server, as kmaudit's does
  ([ADR 0043](0043-the-audit-is-its-own-library-kmaudit-served-over-mcp.md)), for Claude Code and
  Antigravity ([ADR 0020](0020-apm-installs-the-hooks-mcp-server-and-rules-kmctl-patches-the-rest.md));
  `uvx` runs the release the lock pins
  ([ADR 0026](0026-the-kmctl-on-path-runs-the-release-a-project-s-lock-pins.md)).
- Antigravity cancels the dialog at once, so people there accept with the
  CLI or Commit suggestion.
- Agents read with okf's MCP tools and write with kmctl's.

<!-- When this record replaces another, the supersede tool adds a last ## Supersedes section; do not write it by hand. Once the record is accepted, a stale fact gets a dated line under ## Corrections: - YYYY-MM-DD: <fact>. -->

## Corrections

- 2026-12-04: the accept a decision only through a dialog is superseded by [ADR 0084](0084-an-agent-runs-kmctl-accept-when-no-dialog-can-ask-and-ci-catches-a-record-nobody-accepted.md).
