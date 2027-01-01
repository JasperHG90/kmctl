---
type: decision
title: "ADR 0075: kmctl's CLI keeps the verbs people and scripts run, and agents use its MCP server"
description: "The CLI keeps init, update, check, briefing, accept, doctor and mcp; plugin patch and OpenCode go, and update tidies the APM install."
tags: [decision]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-30T23:14:19Z
status: stable
---

# ADR 0075: kmctl's CLI keeps the verbs people and scripts run, and agents use its MCP server

<!-- Write for a teammate who has 30 seconds. Use short words and the active voice. Use a plain word where one works, not jargon. Do not hedge. Put one idea in each sentence. The title is the decision as a sentence. Keep the body to 200 words and the description to 25: kmctl check warns past those and fails past 400 and 40. Put detail in a linked prototype or the pull request. -->

## Context

`kmctl --help` listed 14 entries that mixed agent bookkeeping with what people and scripts run. Since [ADR 0074](0074-agents-drive-kmctl-through-its-mcp-server-and-accept-a-decision-only-through-a-dialog.md), agents drive kmctl through `kmctl mcp`. `plugin patch` still carried old migrations, Antigravity agents and an OpenCode target nobody uses.

## Decision

We chose a CLI of `init`, `update`, `check`, `briefing`, `accept`, `doctor` and `mcp`, with every other verb only an MCP tool, over keeping both surfaces, because agents now use the tools and two surfaces drift apart.

Also rejected: keeping `plugin patch`, because its stopgaps serve no current install; keeping OpenCode, because nobody runs it.

## Consequences

- `kmctl accept N` replaces `decision accept`; a `candidates` tool joins the server.
- `kmctl update` follows `apm install`: it takes out APM's broken okf Stop handler for Antigravity and what `plugin patch` left.
- kmctl supports Claude Code and Antigravity only.

<!-- When this record replaces another, the supersede tool adds a last ## Supersedes section; do not write it by hand. Once the record is accepted, a stale fact gets a dated line under ## Corrections: - YYYY-MM-DD: <fact>. -->

## Supersedes

- The handoffs CLI verb of [ADR 0008](0008-handoffs-are-okf-concepts.md): the live handoffs are listed by the handoffs MCP tool, not a CLI verb.
- The verbs the CLAUDE.md block names of [ADR 0011](0011-kmctl-init-writes-knowledge-rules-and-a-claude-md-block-for-claude-code.md): the block names MCP tools for the bookkeeping verbs that left the CLI.
- The plugin patch install step of [ADR 0014](0014-apm-is-the-only-install-route.md): kmctl update follows apm install instead.
- [ADR 0018](0018-kmctl-runs-okf-s-stop-check-for-antigravity.md): kmctl ships no Antigravity Stop wrapper; kmctl update takes APM's broken okf Stop handler out.
- The Antigravity agents and Stop wrapper kmctl writes of [ADR 0020](0020-apm-installs-the-hooks-mcp-server-and-rules-kmctl-patches-the-rest.md): kmctl writes no Antigravity agents or Stop hook, and kmctl update takes out APM's broken okf Stop handler.
- [ADR 0021](0021-apm-installs-kmctl-s-package-kmctl-plugin-patch-adds-the-rest.md): plugin patch is removed and kmctl update follows apm install.
- [ADR 0024](0024-opencode-gets-the-package-from-apm-and-its-agents-rules-and-briefing-from-kmctl-plugin-patch.md): OpenCode is no longer a kmctl target.
- The kmctl review due mention of [ADR 0029](0029-the-session-briefing-is-kmctl-s-only-hook-again.md): review due is the review_due MCP tool, not a CLI verb.
- The CLI verb of [ADR 0032](0032-kmctl-review-due-decides-by-commit-order.md): review due is the review_due MCP tool, not a CLI verb.
- The CLI verb of [ADR 0034](0034-kmctl-mv-renames-a-concept-and-rewrites-the-links-to-it.md): mv is the mv MCP tool, not a CLI verb.
- The CLI verb of [ADR 0047](0047-unrecorded-decisions-are-listed-by-kmctl-and-judged-by-a-skill-that-only-reports.md): candidates is the candidates MCP tool, not a CLI verb.
- The kmctl decision accept verb of [ADR 0050](0050-drafts-are-settled-before-review-and-only-a-person-accepts-one.md): a person accepts with kmctl accept N.

## Corrections

- 2026-12-02: `kmctl update` is gone: there is nothing left for it to take out, so the install is `apm install` then `kmctl init`, and the CLI keeps init, check, briefing, accept, doctor and mcp ([ADR 0079](0079-kmctl-installs-with-apm-install-then-kmctl-init.md)).
- 2027-01-01: opencode is supported again, through `scripts/install_opencode.py` run from a kmctl checkout, not as an APM target ([ADR 0090](0090-opencode-gets-an-installer-route-beside-the-removed-apm-target.md)).
