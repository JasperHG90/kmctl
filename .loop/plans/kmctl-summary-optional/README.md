---
type: plan
title: 'Plan: kmctl-summary-optional'
description: A repository can turn the bundle summary off by not having .okf/summary.md; kmctl init --no-summary skips it, and nothing asks for it when it is absent.
tags:
- plan
slug: kmctl-summary-optional
epic: kmctl-structure-only
status: draft
depends_on:
- kmctl-drop-summary-ack
priority: null
schema_version: '2.0'
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T16:34:41+00:00'
---

# kmctl-summary-optional

Relayed from: none

## Intent

The operator asked (2026-11-30) whether the bundle summary can be turned off
or on. kmctl has no config file, and adding one for a single switch would
add a format to learn and keep in step. The file itself is the switch: when
`.okf/summary.md` exists, kmctl keeps treating it as the bundle's first page
(the briefing points at it, the rules say to update it when a change makes it
wrong); when it is absent, nothing asks for it. `kmctl init --no-summary`
skips writing it, and `kmctl update` never recreates one a repository
deleted. A stub: to be planned once `kmctl-drop-summary-ack` lands, which
already removes the ack and the freshness check.

## Problems

- P1: A repository cannot opt out of the bundle summary: `kmctl init` and `kmctl update` write `.okf/summary.md`, and the briefing and rules assume it exists

## Goals

- G1: A repository turns the summary on or off by having or not having `.okf/summary.md`

## Outcomes

### O1: Without .okf/summary.md, nothing in kmctl asks for one
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/scaffold.py`, `packages/kmctl/src/kmctl/briefing.py`, `packages/kmctl/src/kmctl/checks.py`
- checked by: tests that `kmctl init --no-summary` writes no summary and links none from `.okf/index.md`, that `kmctl update` does not recreate a deleted summary, and that `kmctl check` and the briefing pass and name no summary when it is absent
- seen by: operator

## Could invalidate this plan

- none
