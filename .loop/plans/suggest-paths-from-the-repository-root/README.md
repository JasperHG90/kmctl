---
type: plan
title: 'Plan: suggest-paths-from-the-repository-root'
description: Intent and risks for suggest-paths-from-the-repository-root.
tags:
- plan
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-04T16:18:24+00:00'
slug: suggest-paths-from-the-repository-root
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# suggest-paths-from-the-repository-root

<!-- This template was registered in planning. To capture an idea as a stub
instead (intent for later, promoted by the operator), write the plan with
`status: draft` in its front matter before running loopctl ticket register.
A hand-written plan's front matter needs type: plan, title, description and
slug; loopctl ticket register fills in generated. Optional: epic, depends_on,
priority, status, strictness and blocking. -->

Relayed from: none
<!-- When this ticket carries a finding raised while building another ticket,
replace "none" with that ticket's slug and the finding, in one line (ADR 0001). -->

## Intent

What this ticket changes and the one outcome that shows it worked.
<!-- Cite repo paths in backticks. For a file this ticket creates, write new:
before the path inside the backticks; a glob must match a file git tracks. -->

## Problems

<!-- One line per problem this ticket fixes: - P1: text. Every problem is
fixed by at least one outcome. -->

- P1: The problem this ticket fixes, in one line.

## Goals

<!-- One line per goal the fixes serve: - G1: text. Every goal is served by
at least one outcome. -->

- G1: What fixing it serves, in one line.

## Outcomes

<!-- One block per outcome: a heading ### O1: what changes, then exactly these
one-line bullets. kind: behaviour (stands alone), support (serves another
outcome) or follow-up. goal: a G id. fixes: a P id. needs: none, or the O ids
it needs first, comma-separated. touches: the paths, CLI verbs or keys it
changes, each in backticks, comma-separated (new: marks a file it creates).
checked by: the test or check that shows it. seen by: operator, calling code
or nobody. loopctl plan lint writes these to .loop/plans/SLUG/facts.json. -->

### O1: What changes, in one line
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `loopctl verb`
- checked by: the test that shows it works
- seen by: operator

## Could invalidate this plan

<!-- One bullet per risk that would break this plan if it went the wrong way.
Settle each before ready: cite spike:suggest-paths-from-the-repository-root/<n> from
`loopctl plan spike suggest-paths-from-the-repository-root --about TEXT -- <command>`, or have the operator run
`loopctl plan accept suggest-paths-from-the-repository-root --risk N --reason ...`. No grant lets an agent accept one.
Write a single bullet "- none" when nothing could. -->
