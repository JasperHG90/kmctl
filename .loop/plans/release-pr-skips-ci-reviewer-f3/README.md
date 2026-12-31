---
type: plan
title: 'Plan: release-pr-skips-ci-reviewer-f3'
description: Deferred hardening from release-pr-skips-ci, reviewer finding f3 in review round 1.
tags:
- plan
- hardening
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T20:50:58+00:00'
slug: release-pr-skips-ci-reviewer-f3
status: draft
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# release-pr-skips-ci-reviewer-f3

Relayed from: release-pr-skips-ci, reviewer finding f3 in review round 1

## Intent

ci.yml's decide job reads commit statuses with a token that has only contents read, while knowledge-audit-pending's has statuses write. It works today only because the repository is public. If that read ever fails, ci.yml runs full CI while the pending workflow skips, so the new head gets no audit status at all. Granting statuses read on decide makes the two deciders match. at .github/workflows/ci.yml:30.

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
