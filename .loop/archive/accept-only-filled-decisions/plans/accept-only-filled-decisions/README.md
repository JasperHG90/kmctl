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
`## Consequences` section it has holds nothing but blank lines and HTML
comments (the `new` tool's template), or its body holds `TODO`, `TBD` or
`FIXME` as an uppercase word outside a code span or code block. The match
is case-sensitive, because six records on main (0036 to 0043) use the
lowercase `todo` verb of `kmctl audit`, some in code spans that wrap across
lines, so code spans are found over the whole body, not line by line. A
missing section is not an empty one: seven records on main have no
Consequences and stay filled.

1. A new function, `unfilled(text) -> list[str]`, in
   `packages/kmctl/src/kmctl/accept.py`, names each empty section and each
   TODO line, or returns nothing. `accepted_text`, which every accept route
   calls (the `kmctl accept` verb, the MCP `accept` tool and the action's
   `suggest`), raises `ConceptError` when it is not empty, so no route
   writes an unfilled record.
2. The MCP `accept` tool's dialog step (`_ask`, the `Resolve` in
   `packages/kmctl/src/kmctl/mcp_server.py`) calls `unfilled` first and
   refuses with a `ToolError` that names what is missing, so no dialog shows
   for an unfilled record.
3. The action's `suggest` (`action/agent.py`) posts, for an unfilled draft,
   one comment that names what is missing and holds no suggestion block. It
   carries its own mark, `<!-- kmctl:unfilled <path> -->`, distinct from
   the accept mark that `has_current` (`action/agent.py`) reads. On a later
   run, a record still unfilled keeps its comment, edited in place when
   what is missing changed; a record now filled has its unfilled comment
   deleted and gets the Commit suggestion as usual.
4. `kmctl check` reports a `decision-unfilled` error only for a decision
   that is a draft, or that a change adds (with `--base`), the same scope
   `decision-length` uses (`packages/kmctl/src/kmctl/checks.py`). An
   accepted record that a change does not add is never checked, so an
   upgrade never fails CI on old accepted text, which `check_rewrites`
   says not to edit.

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
- checked by: tests that the verb and the MCP tool refuse a record with an empty section and one with a TODO, naming each, writing nothing and, for the tool, refusing in the dialog step before any dialog shows; a lowercase todo, a TODO in a code span (one wrapped across lines too) or a code block, and a missing section do not count
- seen by: operator

### O2: The suggest job posts no suggestion for an unfilled draft
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O1
- touches: `action/agent.py`, `tests/test_agent.py`
- checked by: tests that suggest posts one unfilled-marked comment and no suggestion block for an unfilled draft, does not repost it on a second run, edits it when what is missing changes, and deletes it and posts the suggestion once the record is filled
- seen by: operator

### O3: kmctl check fails on an unfilled decision record
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O1
- touches: `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/tests/test_check.py`, `docs/reference/decision-records.md`, `docs/reference/commands.md`
- checked by: tests that check reports decision-unfilled on an unfilled draft and on an unfilled record a change adds, not on an unfilled accepted record the change does not add, and passes this repository's records
- seen by: operator

## Could invalidate this plan

- none
