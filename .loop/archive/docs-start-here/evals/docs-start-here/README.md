---
type: eval
title: 'Eval: docs-start-here'
description: 'Definition of done for docs-start-here: 2 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T11:04:53+00:00'
slug: docs-start-here
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: fe6b17835736ac2d9ffe56679ee82ed502730d10de11fe50c33224cca1bb2571
  at: '2026-12-01T11:04:53+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: docs/start-here.md exists with description, stale_after and sources front matter, docs/README.md and packages/kmctl/README.md link it, the docs tests pass, every kmctl command it names is a kept CLI verb, and kmctl check passes.
  Fails when: the page or a link to it is missing, a docs test fails, its front matter lacks a field, it names a removed verb (kmctl new, mv, decision, review, schema, handoffs, summary, verify, plugin), or kmctl check fails
- r2 (judgment): Every claim on the page matches current behaviour: install steps, what the agent captures unasked, each step in the table (dialog, kmctl accept, draft PR quiet, ready PR suggestion and failing check, drafts on main ignored), and the two rules (only the person accepts; only a filled-in record can be accepted). Plain language, about one page.
  Fails when: a claim is false against the code or the other docs, a step the person takes is missing, or the page runs well past one page
