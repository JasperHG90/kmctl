---
type: plan
title: 'Plan: okf-vs-change-drafts-in-scope'
description: The okf-vs-change audit also checks the draft decisions a pull request adds against the stable decisions they touch.
slug: okf-vs-change-drafts-in-scope
status: draft
depends_on: [okf-vs-change-prompt-current-rules]
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T10:08:50+00:00'
---

# okf-vs-change-drafts-in-scope

## Intent

`changed_decisions` in `action/agent.py` lists stable decisions only, so a
draft decision a pull request adds is never compared with the stable decisions
it contradicts or should supersede. Under ADR 0050 the author accepts each
draft before review, so that is when they most need to hear it.

Add the drafts the pull request adds to "Decisions in scope", marked as
drafts, with tests; tell the prompt what to do with them; and append a dated
Correction to ADR 0057, whose scope rule says stable decisions only.

It worked when a pull request that adds a draft contradicting a stable
decision gets both in scope, shown by a test on a fixture repository.
