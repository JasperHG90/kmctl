---
type: eval
title: 'Eval: decision-bar-levels'
description: 'Definition of done for decision-bar-levels: 3 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T11:38:29+00:00'
slug: decision-bar-levels
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 4d90fb0df8e8c2250544a43c5d2ff537f2f37a6020eae3445c3b4f29b7896259
  at: '2026-12-01T11:38:29+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: Every pinned copy (both rule copies and .claude/rules/okf-bundle.md, the CLAUDE.md block, decision-gaps SKILL.md and judging.md, the how-to, DECISION_BAR) holds the new bar sentence, which names 'unless a check (a test or a lint that fails when someone breaks the choice)' and the prek example; the lead sentence still comes first; the Antigravity copies are in sync.
  Fails when: a surface lacks the new sentence, the lead sentence no longer opens duty 1 or the Decisions section, a test fails, or the sync check fails
- r2: No live surface still holds the old clause 'no code or lint already enforces it'; the frozen prototype copies and history (.loop/, .okf/prototypes/, .okf/proposals/) may.
  Fails when: a grep outside .loop/, .okf/prototypes/ and .okf/proposals/ finds the old clause
- r3 (judgment): ADR 0071 states the new bar (a check, not any file, is what exempts a choice; a detail inside an already recorded choice needs no record), stays a draft and in the short shape, and kmctl check passes.
  Fails when: ADR 0071 still states the old bar, is no longer a draft, breaks the shape or caps, or kmctl check fails
