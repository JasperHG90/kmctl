---
type: eval
title: 'Eval: ci-renumber-comment'
description: 'Definition of done for ci-renumber-comment: 6 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T20:52:28+00:00'
slug: ci-renumber-comment
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 68acd09596b5e9ea60dd54f54fc5c14cd06515bef7b73dcdeac057a5d4fbf2c6
  at: '2026-12-02T20:52:28+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: suggest posts one marked file comment on each decision record the pull request adds whose number the base gave to another record, naming that record, the number to move to, the CLI fix (git fetch origin, then kmctl check --fix --base origin/BASE) and the agent fix (ask "Renumber this to NNNN").
  Fails when: no comment is posted, more than one is posted for the record, or the body leaves out the base's record, the new number, the kmctl check --fix --base origin/BASE command or the Renumber this to NNNN ask
- r2: A later suggest run posts nothing for a record whose renumber comment is current, edits it when the number to move to changed, and deletes it once the record no longer clashes.
  Fails when: a second run posts a duplicate, a changed target leaves the old number in the comment, or the comment stays after the clash is fixed
- r3: A pull request with no number clash gets no renumber comment, and suggest's draft suggestions are unchanged.
  Fails when: a renumber comment is posted without a clash, or an existing suggest test fails
- r4: kmctl's briefing and its MCP server instructions tell an agent that "Renumber this to NNNN" or the CI clash comment means: run check with fix and base, or mv to the number the person names when it differs.
  Fails when: the briefing or the MCP instructions do not name the Renumber this to ask, check with fix and base, and mv for a chosen number
- r5: When check --fix --base moves one record and mv refuses the next, the CLI prints the first move as fixed and exits 2, the MCP check tool's refusal names the first move, and fix_decision_numbers documents the ConceptError.
  Fails when: the CLI does not print the first move as fixed or does not exit 2, or the MCP tool's refusal leaves the first move out
- r6: action.yml's suggest description and the CI action how-to describe the renumber comment, and the gates pass.
  Fails when: action.yml or docs/how-to/install-the-plugin-and-the-ci-action.md does not mention the renumber comment, or just lint or just test fails
