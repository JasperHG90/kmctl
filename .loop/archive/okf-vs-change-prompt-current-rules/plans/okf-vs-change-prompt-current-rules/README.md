---
type: plan
title: 'Plan: okf-vs-change-prompt-current-rules'
description: Teach the okf-vs-change audit prompt the draft, verify and summary rules that landed after it was written.
slug: okf-vs-change-prompt-current-rules
status: draft
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T10:08:47+00:00'
---

# okf-vs-change-prompt-current-rules

## Intent

The PR audit prompt, `action/prompts/okf-vs-change.md`, predates three rules,
and the audit agent never loads the Claude rules or the kmctl briefing that
carry them, so it only knows what its prompt says:

- ADR 0050: a new decision it proposes is a draft (`kmctl new decision
  --draft`) that the pull request's author accepts; the agent never accepts.
- ADR 0055: a decision that still holds is confirmed by a person with
  `kmctl verify ID ID ... --by human:<id>`, the same advice
  `action/knowledge-ci.sh` prints under the `review due --base` list.
- ADR 0056: a Correction puts `.okf/summary.md` behind, which fails CI, so the
  fix advice ends with `kmctl summary ack` when the summary still holds.

It worked when the prompt states all three and a test pins each phrase.
