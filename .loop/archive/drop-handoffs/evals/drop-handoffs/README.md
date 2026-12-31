---
type: eval
title: 'Eval: drop-handoffs'
description: 'Definition of done for drop-handoffs: 7 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T16:07:18+00:00'
slug: drop-handoffs
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 0cfa996c6ccfe68cabf056b07a95851754016a5f5a44a3ae8b0b100edb8ca17a
  at: '2026-12-02T16:07:18+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: kmctl's MCP server lists no handoffs tool, and its new tool refuses kind handoff with an error naming the kinds it takes.
  Fails when: tools/list names a handoffs tool, the new tool's schema offers kind handoff or a key argument, or new with kind handoff writes a file
- r2: kmctl briefing never names handoffs, even in a repository whose .okf/handoffs/ holds a live handoff.
  Fails when: the briefing (text or antigravity JSON) contains the word handoff in either case
- r3: A repository upgraded with a leftover .okf/handoffs/ folder still passes kmctl check, and review_due lists an expired leftover page like any other page.
  Fails when: kmctl check exits nonzero on a bundle that passed before only because it holds .okf/handoffs/, or review_due skips the expired leftover page
- r4: What kmctl installs and writes names no handoffs: the shipped okf-bundle and docs-layout rules for both harnesses, the write-docs skill, and the block kmctl init writes into CLAUDE.md and AGENTS.md.
  Fails when: any of those files, or init's output in a scratch repository, contains the word handoff
- r5: docs/how-to/upgrade-from-v2-0-to-v2-1.md says the handoffs tool and the handoff kind are gone and tells a user to move what is worth keeping from .okf/handoffs/ into a practice or proposal, then delete the folder.
  Fails when: the guide is missing, or does not name the handoffs tool, .okf/handoffs/, and deleting the folder
- r6: Outside .loop/, .okf/log.md, .okf/prototypes/, .okf/decisions/ and .github/release-notes/, only an allow-listed set of tracked files names handoffs: the upgrade guides, tests that assert the removal, pin.py, okf's own files and the deployed APM copies.
  Fails when: git grep -il handoff over those paths lists a file not on the test's allow-list
- r7 (judgment): This repo's knowledge records the removal: a draft decision record supersedes ADR 0008 and ADR 0009, ADR 0060 has a dated Correction for the dropped CI-agent skip, and manifesto.md, summary.md and architecture/overview.md no longer describe handoffs as current.
  Fails when: no record supersedes 0008 and 0009, an accepted record's body is rewritten, or the manifesto, summary or overview still describes handoffs as a current feature
