---
type: eval
title: 'Eval: kmctl-briefing-ci-explainer'
description: 'Definition of done for kmctl-briefing-ci-explainer: 6 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T13:42:08+00:00'
slug: kmctl-briefing-ci-explainer
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 5243bfdc66b98f8e525dcb066a92f74a71b2375eb7ae6e398267feb7ac2a07c1
  at: '2026-11-30T13:42:08+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: The session briefing shows no due count, in text or --json, and briefing.py no longer calls review_due; the briefing stays under its 500-token budget, and its help, HOOK_DESCRIPTION and the Claude Code hooks.json description say nothing about what is due, with HOOK_DESCRIPTION still equal to the hooks.json description.
  Fails when: the briefing's state line or --json carries a due count, briefing.py imports or calls review_due, the token budget test fails, or the help, HOOK_DESCRIPTION or hooks.json mention what is due or disagree
- r2: The CI action's checks mode runs kmctl check alone: on a repository with a due concept it passes and writes no review due section, on a pull request and on a push; it keeps the full-history and base-branch fetch that later --base checks need.
  Fails when: knowledge-ci.sh runs kmctl review due, writes a review due section, fails on a due concept, or drops the history or base fetch
- r3: action.yml's description, the starter's workflow comment, the manifesto, the overview diagram, the docs and the package README no longer say the briefing or the CI action shows what is due.
  Fails when: a grep over action.yml, starter/, .okf/manifesto.md, .okf/architecture/overview.md, docs/ and packages/kmctl/README.md finds a sentence saying the briefing or CI shows what is due, or test_docs fails
- r4: An explainer page, docs/explanation/what-you-do-and-when.md, walks what a user does and when: nothing at session start; the agent writes pages and draft decisions; the person accepts each draft once; CI checks structure and drafts left on a ready pull request; merge; any time later, ask the agent what is due for review, with no CLI verb named for that step. Every kmctl verb it names exists in kmctl --help, and the folder index lists it.
  Fails when: the page is missing, skips a step, names a CLI verb for the review-due step, names a kmctl verb missing from kmctl --help, or kmctl check reports the index stale
- r5 (judgment): A new decision record supersedes ADR 0029, keeps its one-hook rule (I1), and says CI runs kmctl check alone while audits stay report-only; every id in the overview diagram's Depicts section resolves.
  Fails when: the record is missing, ADR 0029 is not superseded, I1 is dropped, or a Depicts id does not resolve
- r6 (judgment): The explainer reads as plain language for a person who has never used kmctl: short, in the order things happen, with no jargon.
  Fails when: the reviewer finds a step a new user could not act on, or jargon a plain word would replace
