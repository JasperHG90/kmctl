---
type: eval
title: 'Eval: decision-bar-levels'
description: 'Definition of done for decision-bar-levels: 3 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T11:41:51+00:00'
slug: decision-bar-levels
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 90d3f5b1ea65cf2230536310417d12bd5240b21e8ec532fab7c1266578f2e053
  at: '2026-12-01T11:41:51+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: Every pinned copy (both rule copies and .claude/rules/okf-bundle.md, the CLAUDE.md block, decision-gaps SKILL.md and judging.md, the how-to, DECISION_BAR) holds the new bar sentence, which names 'unless a check (a test or a lint that fails when someone breaks the choice)' and the prek example; the lead sentence still comes first; the Antigravity copies are in sync.
  Fails when: a surface lacks the new sentence, the lead sentence no longer opens duty 1 or the Decisions section, a test fails, or the sync check fails
- r2: No live surface still states or paraphrases the old exemption: a search that joins lines finds 'code or lint' or 'code or a lint' in no .md or .py file under packages/, docs/, .claude/, .okf/decisions/ or tests/ other than the frozen prototype test.
  Fails when: the search finds the old exemption on a live surface, split across lines or not
- r3 (judgment): ADR 0071 states the new bar (a check, not any file, is what exempts a choice; a detail inside an already recorded choice needs no record), stays a draft and in the short shape, and kmctl check passes.
  Fails when: ADR 0071 still states the old bar, is no longer a draft, breaks the shape or caps, or kmctl check fails
