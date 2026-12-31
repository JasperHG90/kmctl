---
type: eval
title: 'Eval: renumber-lists-leftovers'
description: 'Definition of done for renumber-lists-leftovers: 4 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T21:48:30+00:00'
slug: renumber-lists-leftovers
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 75d7390ed49279b5201f2f1e30f1eb09aa126891a87bde774f5107ff554c2594
  at: '2026-12-02T21:48:30+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: Before the base is merged in, kmctl check --fix --base prints each line that still says the moved record's old ADR number (such as a workflow comment) after the fixed lines.
  Fails when: the workflow comment's file and line are not printed
- r2: After the base is merged in, the leftover lines leave out every line the base holds about the record that keeps the old number: its own file, its decisions index entry, and a base page that cites it.
  Fails when: the branch's workflow comment is missing, or a line of the kept record's file, its index entry or the base page is listed
- r3: The MCP check tool with fix and base returns the same leftover lines as mentions (file, line, text).
  Fails when: the tool's result has no mentions, or they differ from the CLI's
- r4: docs/reference/commands.md and docs/reference/mcp-tools.md describe the leftover lines.
  Fails when: either page does not mention them
