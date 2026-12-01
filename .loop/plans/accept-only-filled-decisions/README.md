---
type: plan
title: 'Plan: accept-only-filled-decisions'
description: No route accepts a decision record with an empty section or a TODO, the suggest job posts no Commit suggestion for one, and kmctl check fails on one.
slug: accept-only-filled-decisions
epic: kmctl-structure-only
depends_on: []
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T08:49:48+00:00'
---

# accept-only-filled-decisions

Relayed from: the operator, during the end-to-end checks on 2026-12-01: "a
CI check in GHA to ensure that when there's still a TODO in the decision
that it fails", then "kmctl should also not allow accepting decision records
that have TODOs in them."

## Intent

Measured before planning: no record has ever been unfilled. On main, 0 of
75 decision records has an empty section or a TODO; in the decision-quality
runs, 0 of 218 baseline and 0 of 82 after records. The operator asked for
the guard anyway, because accepting is now one click (a Commit suggestion)
or one dialog answer, so a record the person never read closely can be
accepted. This is a safety guard, not a fix for a seen failure.

A decision record is unfilled when a `## Context`, `## Decision` or
`## Consequences` section holds nothing but blank lines and HTML comments
(the `new` tool's template), or its body holds `TODO`, `TBD` or `FIXME` as
a word outside a code span or block.

1. `accepted_text` in `packages/kmctl/src/kmctl/accept.py`, which every
   accept route calls (the `kmctl accept` verb, the MCP `accept` tool, and
   the action's `suggest` job), raises `ConceptError` naming each empty
   section and each TODO line. So no route accepts an unfilled record, and
   the MCP tool refuses before it shows the dialog.
2. The action's `suggest` (`action/agent.py`) posts, for an unfilled
   draft, a comment that names what is missing and no suggestion block.
3. `kmctl check` reports a `decision-unfilled` error for an unfilled
   record, so CI fails on one, a draft included. The 75 records on main
   pass.

It worked when each of the three routes refuses an unfilled record with a
message naming the empty section or the TODO line and writes nothing, the
suggest job posts no suggestion block for one, `kmctl check` fails on one,
and a filled record behaves as today.

Not in scope: other kinds of concept.

## Problems

- P1: A decision record left with an empty section or a TODO can be accepted with one click and pass CI

## Goals

- G1: Only a filled decision record can be accepted or pass kmctl check

## Outcomes

### O1: Accept refuses an unfilled record on every route
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/accept.py`, `packages/kmctl/src/kmctl/mcp_server.py`, `packages/kmctl/tests/test_decision_accept.py`, `packages/kmctl/tests/test_mcp_server.py`
- checked by: tests that the verb and the MCP tool refuse a record with an empty section and one with a TODO, naming each, writing nothing and, for the tool, showing no dialog; a TODO inside backticks or a code block does not count
- seen by: operator

### O2: The suggest job posts no suggestion for an unfilled draft
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O1
- touches: `action/agent.py`, `tests/test_agent.py`
- checked by: a test that suggest posts a comment naming what is missing and no suggestion block for an unfilled draft, and a suggestion as today for a filled one
- seen by: operator

### O3: kmctl check fails on an unfilled decision record
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O1
- touches: `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/tests/test_check.py`, `docs/reference/decision-records.md`, `docs/reference/commands.md`
- checked by: a test that check reports decision-unfilled for each unfilled form and passes this repository's records
- seen by: operator

## Could invalidate this plan

- none
