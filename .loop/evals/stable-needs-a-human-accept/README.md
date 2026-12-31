---
type: eval
title: 'Eval: stable-needs-a-human-accept'
description: 'Definition of done for stable-needs-a-human-accept: 8 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-04T14:53:04+00:00'
slug: stable-needs-a-human-accept
signoff:
  signer: delegated:jasperginn@gmail.com/claude
  hash: 4e8e5c3afd5ff927b5b5c5f87b14bbbf1ee2cce9d65a72ebe81d2bec46ca271d
  at: '2026-12-04T14:53:04+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: kmctl accept, the MCP accept dialog and accepted_text accept a decision record whose status is not draft and that has no verified entry by human:; they add the human verified entry, a draft becomes stable as today, and any other status (stable, deprecated) stays as it is.
  Fails when: an unaccepted stable or deprecated record is refused, its status changes, no human verified entry is added, a record that already has a human verified entry is accepted again, or a draft's bytes differ from today's
- r2: kmctl check --no-drafts fails a decision record the change adds whose status is not draft and that has no human verified entry, with a message naming kmctl accept N and the CI suggestion; it passes such a record with a human entry, never judges one already on the base, and with no --base judges only added files.
  Fails when: an added unaccepted stable record passes, the message does not name kmctl accept N and the suggestion, a record with a human entry fails, or a record already on the base fails
- r3: The suggest job posts the accept Commit suggestion for a record a pull request adds whose status is not draft and that has no human verified entry; the suggestion's lines equal accepted_text and its body does not call the record a draft.
  Fails when: no suggestion is posted for such a record, its lines differ from accepted_text, or its body calls a stable record a draft
- r4: With no elicitation capability, and when the dialog is cancelled, the MCP accept tool's message tells the agent to run kmctl accept N only once the author has said accept in chat; the MCP instructions, the kmctl accept --help epilog and the four okf-bundle rule copies say the same and no longer say never run kmctl accept for them.
  Fails when: either message does not name kmctl accept N and the author's yes in chat, a rule copy or the instructions still forbid the agent from running kmctl accept, or the four copies differ
- r5: The okf-bundle rule copies, the SessionStart briefing (still under its token budget in the worst-case tests), the MCP instructions and the kmctl check --no-drafts help and failure message say a draft may be pushed and is accepted from the pull request, and none says the status may be set by hand.
  Fails when: any of these surfaces lacks the push-a-draft sentence, says or implies CI fails on a pushed draft, says the status may be set by hand, or the briefing goes over budget
- r6: A new draft decision record partly supersedes ADR 0074 for the no-dialog CLI fallback, following the template (Context with Who this affects, Decision with RFC 2119 key words, the three Consequences subsections naming under Risks we accept the weaker proof of a CLI accept and that a hand-written human verified entry passes the check, Revisit when), and ADR 0074 gets the dated correction line the supersede tool writes.
  Fails when: the record is missing, not a draft, misses a template section, does not name both risks under Risks we accept, or ADR 0074 is changed other than by the correction line
- r8: kmctl's new tool writes a decision with status draft when no draft argument is given and stable when draft is false; kmctl init writes ADR 0001 with status draft, and it passes kmctl check without --no-drafts.
  Fails when: a decision written without draft is stable, draft false does not write stable, or init's ADR 0001 is not a draft or fails kmctl check
- r7: Every gate passes on the change: lint, format, the full test suite and kmctl check.
  Fails when: any gate fails
