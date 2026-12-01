---
type: eval
title: 'Eval: accept-only-filled-decisions'
description: 'Definition of done for accept-only-filled-decisions: 3 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T08:50:33+00:00'
slug: accept-only-filled-decisions
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 14967e78672885ba0386564e20c3d8347bad9abc015695453dafded21e940f2a
  at: '2026-12-01T08:50:33+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: kmctl accept and the MCP accept tool refuse a decision with an empty Context, Decision or Consequences section, or a TODO, TBD or FIXME outside code, naming each; nothing is written and the tool shows no dialog. A TODO in backticks or a code block does not count; a filled record is accepted as before.
  Fails when: an unfilled record is accepted on either route, the message omits a section or TODO line, a file changes, the dialog shows, or a TODO in code is refused
- r2: For an unfilled draft, the action's suggest posts a comment naming what is missing and no suggestion block; a filled draft gets its suggestion as before.
  Fails when: an unfilled draft gets a suggestion block, or its comment does not name what is missing
- r3: kmctl check reports decision-unfilled for each unfilled form and fails; this repository's records pass.
  Fails when: an unfilled record passes check, or a record on main fails it
