---
type: eval
title: 'Eval: strip-adr-template-comments'
description: 'Definition of done for strip-adr-template-comments: 6 row(s).'
tags:
- eval
generated:
  by: process:loopctl/3.1.0
  at: '2026-12-07T11:06:06+00:00'
slug: strip-adr-template-comments
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 8dacdecc04627090614e78d433fd9b0d4a9fc2dd017e9a3ed8faceb479e8e85e
  at: '2026-12-07T11:06:06+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: A decision record written by kmctl new, filled in and accepted with kmctl accept holds no HTML comment outside code: every comment the template wrote is gone, a comment inside a code span or fenced block stays, and the rest of the body and the accept front matter (verified entry, stable status) are as before.
  Fails when: any <!-- --> outside code is left, a comment inside code is removed, or any other body line changes
- r2: The MCP accept tool writes the same bytes as accepted_text, so it removes the comments too, and every existing accept and MCP test passes.
  Fails when: the tool's output differs from accepted_text, keeps a comment, or an existing accept or MCP test fails
- r3: The CI action's Commit suggestion for an added draft made by kmctl new, once applied, gives exactly accepted_text's bytes, with no HTML comment left, and every existing suggest test passes.
  Fails when: the applied suggestion differs from accepted_text, keeps a comment, or an existing suggest test fails
- r4: kmctl check fails on an accepted decision record the change adds that holds an HTML comment outside code, naming the record and the comment's line.
  Fails when: check passes, or its finding names no file or line
- r5: kmctl check passes an added draft that still holds the template comments, an accepted record already on the base that holds them (0074 here), and an added record whose only comment sits in a code span.
  Fails when: check reports a comment finding on any of the three
- r6 (judgment): docs/reference/decision-records.md and docs/reference/commands.md say that kmctl accept removes a record's HTML comments and that kmctl check fails on an accepted record a change adds that still holds one.
  Fails when: either page leaves out what accept removes or what check fails on, or describes it wrongly
