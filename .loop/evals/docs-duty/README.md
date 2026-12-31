---
type: eval
title: 'Eval: docs-duty'
description: 'Definition of done for docs-duty: 10 row(s).'
tags:
- eval
generated:
  by: process:loopctl/3.1.0
  at: '2026-12-06T16:15:32+00:00'
slug: docs-duty
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 228b8f987c9ed44c959bdc85422972b5281b77308229778b4fb27bc04efba58a
  at: '2026-12-06T16:15:32+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: The agent-file block kmctl init writes makes docs a duty: duty 4 names the trigger (a change to something a user sees, such as a command, option, API, config key, action input or error message), the new tool with kind doc, and that internal changes need no page.
  Fails when: the rendered block lacks the trigger, kind doc, or the internal-changes exemption, or still says a docs page only 'may carry' front matter
- r2: kmctl init's docs/README.md names the trigger and the new tool, and init's Next line names writing a first docs page.
  Fails when: docs/README.md or the Next line does not mention them
- r3: The briefing's Verbs line names new kind doc, the four Diataxis types and the trigger; the write-docs line shows the skill's hand-written metadata.summary whole; the briefing stays within its 500-token budget in its worst case.
  Fails when: the Verbs line lacks kind doc, any of tutorial/how-to/reference/explanation, or the trigger; the write-docs line ends in '...'; or the worst-case briefing exceeds TOKEN_BUDGET
- r4: The briefing's setup line notes, in soft wording, that docs/ has no page once .okf/ holds concepts beyond what init writes, and says nothing about docs on a fresh init or once one Diataxis page exists.
  Fails when: the note is missing in the first case or present in the other two
- r5: The write-docs skill's description leads with the proactive trigger (a change to what someone using the project sees) before the request trigger, and its evals include a proactive case.
  Fails when: the description names the request condition first or lacks the proactive one, or no eval prompt is a code change without a docs request
- r6: The docs-layout rule's same-change constraint names both failures: a page for a feature that does not exist and a user-facing feature with no page; the Antigravity copy matches.
  Fails when: either failure is missing from the Claude or the Antigravity copy
- r7: kmctl's MCP server instructions name the trigger for new kind doc.
  Fails when: the instructions mention a docs page with no trigger
- r8: kmctl check warns and exits 0 when .okf/ holds concepts beyond what init writes and no Diataxis folder holds a page, with loose pages, without them, or with no docs/ folder; a fresh init and a repo with one Diataxis page get no such warning.
  Fails when: the warning is missing in any of those three cases, check exits nonzero for it without --strict, or it fires on a fresh init or once a Diataxis page exists
- r9 (judgment): The change carries its knowledge: two draft decision records (the docs duty and its carriers; check warns on a bundle with no user docs, and --strict fails on it), a dated Corrections line on ADR 0027, updated docs reference pages, and this repo's CLAUDE.md and AGENTS.md refreshed with the new block; kmctl check passes.
  Fails when: a record or the correction is missing, a reference page or this repo's agent files still carry the old wording, or kmctl check fails
- r10: All gates pass.
  Fails when: just lint or just test fails
