---
type: eval
title: 'Eval: audit-110-fixes'
description: 'Definition of done for audit-110-fixes: 3 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T22:32:17+00:00'
slug: audit-110-fixes
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: df4b1b34743281b2831974717619b2516d004c983378336ab7cb27ac6540a72e
  at: '2026-12-02T22:32:17+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r2: The audit's changed_pages and pages_touched take a page whose sources are plain paths when one of them changed.
  Fails when: either function leaves out the page with plain-path sources
- r3: ADR 0034, 0070 and 0072 each carry a dated Corrections line for the stale fact the audit found, the MCP reference's summary says check returns an object with fixed, mentions and findings, and kmctl check passes.
  Fails when: a Corrections line is missing, the summary keeps the stale text, or kmctl check fails
- r4 (judgment): The suggest bullet in .okf/architecture/overview.md names all three things suggest posts: the Commit suggestion or accept file comment, the unfilled comment, and the renumber comment.
  Fails when: the bullet still lists only the Commit suggestion and the accept file comment
