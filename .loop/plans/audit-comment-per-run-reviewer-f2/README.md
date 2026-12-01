---
type: plan
title: 'Plan: audit-comment-per-run-reviewer-f2'
description: Deferred hardening from audit-comment-per-run, reviewer finding f2 in review round 1.
tags:
- plan
- hardening
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-29T07:58:15+00:00'
slug: audit-comment-per-run-reviewer-f2
status: draft
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# audit-comment-per-run-reviewer-f2

Relayed from: audit-comment-per-run, reviewer finding f2 in review round 1

## Intent

find_comment treats any comment whose body starts with the marker as ours and now takes the newest one, so anyone who can comment can post a raw-marker comment with a run link: the next previous job downloads that run's artifact as the previous report, the next publish hides that comment and leaves the real audit comment visible. Before, only a forged comment posted ahead of the first audit comment won. Filtering on the comment's author (for example user.type == Bot) would close it; ADR 0062 and the plan accept the start-of-body test, so this is hardening, not a defect. at action/agent.py:1204.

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
