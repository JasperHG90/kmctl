---
type: plan
title: 'Plan: audit-on-demand-reviewer-f3'
description: Deferred hardening from audit-on-demand, reviewer finding f3 in review round 1.
tags:
- plan
- hardening
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T19:47:46+00:00'
slug: audit-on-demand-reviewer-f3
status: draft
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# audit-on-demand-reviewer-f3

Relayed from: audit-on-demand, reviewer finding f3 in review round 1

## Intent

This repository's previous job interpolates the free-text pr input straight into a run script (--pr ${{ inputs.pr }}), the script-injection pattern GitHub warns against. It grants nothing a dispatcher lacks, since a dispatcher can already push the workflow file to the branch it runs from, but type number on the input or passing it through env closes it; the starter already passes it through with. at .github/workflows/knowledge-audit.yml:57.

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
