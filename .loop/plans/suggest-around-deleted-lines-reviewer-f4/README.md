---
type: plan
title: 'Plan: suggest-around-deleted-lines-reviewer-f4'
description: Deferred hardening from suggest-around-deleted-lines, reviewer finding f4 in review round 1.
tags:
- plan
- hardening
generated:
  by: process:loopctl/3.1.0
  at: '2026-12-06T16:39:53+00:00'
slug: suggest-around-deleted-lines-reviewer-f4
status: draft
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# suggest-around-deleted-lines-reviewer-f4

Relayed from: suggest-around-deleted-lines, reviewer finding f4 in review round 1

## Intent

When a run needs one post (a single suggestion or a file comment) but an earlier split pair is left half current, has_current(comments, mark) matches the current part by prefix, so nothing is posted and the half-stale pair stays. The delete of older comments only runs when len(posts) > 1. Rare (the diff has to stop deleting rows inside the range while the record stays a draft), but the cleanup should not depend on the new post count. at action/agent.py:2324.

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
changes, each in backticks, comma-separated (new: marks a file it creates,
private: a git-ignored file the operator supplies).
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
