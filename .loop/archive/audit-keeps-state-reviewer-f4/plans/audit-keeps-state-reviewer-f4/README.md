---
type: plan
title: 'Plan: audit-keeps-state-reviewer-f4'
description: Deferred hardening from audit-keeps-state, reviewer finding f4 in review round 1.
tags:
- plan
- hardening
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T19:22:15+00:00'
slug: audit-keeps-state-reviewer-f4
status: draft
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# audit-keeps-state-reviewer-f4

Relayed from: audit-keeps-state, reviewer finding f4 in review round 1

## Intent

previous() takes the first /actions/runs/N match anywhere in the comment body, but publish writes the run link last, after model-written summaries, fixes and evidence. A body that quotes any run URL makes it download another run's report. It should match the "Run and its report artifact:" line, or take the last match. at action/agent.py:1092.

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

- none
