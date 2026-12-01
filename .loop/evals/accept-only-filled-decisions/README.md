---
type: eval
title: 'Eval: accept-only-filled-decisions'
description: 'Definition of done for accept-only-filled-decisions: 3 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T08:53:09+00:00'
slug: accept-only-filled-decisions
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 23f8bc1393d85129cd4f8a39a7ec1753ecd27048bc8e81f372f272d15a0696b7
  at: '2026-12-01T08:53:09+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: kmctl accept and the MCP accept tool refuse a decision with an empty Context, Decision or Consequences section, or an uppercase TODO, TBD or FIXME outside code, naming each; nothing is written and the MCP tool refuses in its dialog step before any dialog shows. A lowercase todo, a TODO in a code span (wrapped across lines too) or block, and a missing section do not count; a filled record is accepted as before.
  Fails when: an unfilled record is accepted on either route, the message omits a section or TODO line, a file changes, a dialog shows for an unfilled record, or a lowercase todo, code TODO or missing section is refused
- r2: For an unfilled draft, suggest posts one comment with its own unfilled mark naming what is missing and no suggestion block; a second run does not repost it, edits it when what is missing changes, and once the record is filled deletes it and posts the Commit suggestion.
  Fails when: an unfilled draft gets a suggestion block, the comment is reposted on an unchanged run, it is not edited when what is missing changes, or a filled record keeps the unfilled comment or gets no suggestion
- r3: kmctl check reports decision-unfilled on an unfilled draft and on an unfilled record a change adds, not on an accepted record the change does not add; this repository's records pass.
  Fails when: an unfilled draft or added record passes, an untouched accepted record fails, or a record on main fails
