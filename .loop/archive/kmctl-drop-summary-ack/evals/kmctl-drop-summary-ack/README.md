---
type: eval
title: 'Eval: kmctl-drop-summary-ack'
description: 'Definition of done for kmctl-drop-summary-ack: 6 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T13:29:49+00:00'
slug: kmctl-drop-summary-ack
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: de3b626ad5219a14c66e76ffac7f4b21b4981467b7a7c8e3569086b630984b01
  at: '2026-11-30T13:29:49+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: After a concept changes, kmctl check reports no summary-behind finding (warning or error), and still warns when .okf/summary.md is over 500 words.
  Fails when: a concept change makes kmctl check report the summary as behind, or a 501-word summary gives no warning
- r2: kmctl summary ack and kmctl check --summary-current no longer exist, and the briefing (text and --json) carries no summary state.
  Fails when: kmctl --help or kmctl check --help names summary ack or --summary-current, or the briefing's state line or --json output mentions the summary's freshness
- r3: The CI action has no summary: input and its job summary prints no ack message; a pull request that changes a concept without touching the summary passes.
  Fails when: action.yml declares a summary input, knowledge-ci.sh reads one, or a concept-only change fails or prints an ack hint
- r4: This repository's .okf/.acks/ folder is gone, and no shipped rule (Claude Code and Antigravity copies), skill, CLAUDE.md block, briefing text or CI prompt names summary ack or .okf/.acks; the rules say the agent updates the summary when a change makes it wrong.
  Fails when: .okf/.acks exists, or the grep test finds summary ack or .okf/.acks in any shipped surface, or tests/test_rules.py or test_apm_package.py fails
- r5: No docs page or the package README describes the ack, --summary-current, .okf/.acks or the summary: input, and the docs indexes stay current.
  Fails when: a grep over docs/ and packages/kmctl/README.md finds any of those names, or test_docs fails, or kmctl check reports a stale index
- r6 (judgment): A new decision record says the summary is best-effort with no ack and no freshness check, supersedes ADRs 0027, 0048, 0054, 0056 and 0058 through kmctl decision supersede, and restates what of 0027 stays (the summary and its 500-word limit); the manifesto, overview diagram and summary drop the ack, and every id in the diagram's Depicts section resolves.
  Fails when: the record is missing, any of the five ADRs is not superseded, the manifesto, diagram or summary still describes the ack, or a Depicts id does not resolve
