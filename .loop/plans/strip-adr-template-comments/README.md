---
type: plan
title: 'Plan: strip-adr-template-comments'
description: kmctl accept removes the writing tips kmctl new puts in a decision record, and kmctl check fails on a new record that still holds an HTML comment.
tags:
- plan
generated:
  by: process:loopctl/3.1.0
  at: '2026-12-07T11:01:17+00:00'
slug: strip-adr-template-comments
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# strip-adr-template-comments

Relayed from: none

## Intent

`kmctl new` writes the template's writing tips into every new decision record
as HTML comments: one above the sections, one under each section and
subsection, and the closing Supersedes note, built from `DECISION_GUIDE` in
`packages/kmctl/src/kmctl/kinds.py` by `packages/kmctl/src/kmctl/concepts.py`.
Nothing removes them. `accepted_text` in `packages/kmctl/src/kmctl/accept.py`
keeps every body byte, and `kmctl check` lets them through, so they land in
accepted records.

After this ticket, accepting a record removes those comments, and `kmctl check`
fails on a record a change adds that still holds one. The outcome that shows it
worked: a record made with `kmctl new`, filled in and accepted holds none of the
template's comments, and `kmctl check` names any left in a new record.

Scope, as the operator settled it: once a decision is written it holds no
HTML comments, so accept removes, and check flags, every HTML comment in the
record's body outside code spans and fenced code (record 0011 quotes
`<!-- kmctl:start -->` in a code span, which stays). Accepted records already
on main (0074, 0075, 0077 to 0081) keep their old comments; the check covers
records a change adds, as `decision-length` and `decision-unfilled` count
them, so those never fail.

Measured effect: of the 18 records 0070 to 0087 in this repo's
`.okf/decisions/`, 7 were committed with the template's comments (0074 with
5, 0075, 0077 and 0078 with 2, 0079 to 0081 with 1), counted with
`grep -c '^<!--'` per record. Each of the 7 would have lost them on accept or
failed check.

Every way to accept builds its bytes with `accepted_text`: the CLI, the MCP
`accept` tool, and the CI action's Commit suggestion in `action/agent.py`. So
the stripping goes in `accepted_text`, and the action's suggestion carries the
removals too. The user-facing pages, `docs/reference/decision-records.md` and
`docs/reference/commands.md`, say what accept writes and what check fails on.

## Problems

- P1: `kmctl accept` keeps the HTML comments, such as the template writing tips, in the record it accepts, so they are committed with it.
- P2: `kmctl check` passes a new decision record that still holds HTML comments.

## Goals

- G1: An accepted decision record holds no HTML comments outside code.
- G2: An HTML comment left in a record a change adds is caught before merge.

## Outcomes

### O1: Accepting a record removes its HTML comments
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/accept.py`, `kmctl accept`
- checked by: a test that runs `kmctl new` for a decision, fills its sections, accepts it, and finds no HTML comment left outside code, while a comment inside a code span stays
- seen by: operator

### O2: The CI action's accept suggestion removes them too
- kind: support
- goal: G1
- fixes: P1
- needs: O1
- touches: `action/agent.py`
- checked by: a test that the suggestion built for a filled `kmctl new` record, once applied, equals `accepted_text` and holds no HTML comment
- seen by: operator

### O3: kmctl check fails on a new record that still holds an HTML comment
- kind: behaviour
- goal: G2
- fixes: P2
- needs: none
- touches: `packages/kmctl/src/kmctl/checks.py`, `kmctl check`
- checked by: tests that check fails on an added, accepted record holding an HTML comment, naming the line, and passes on an added draft (a draft already fails under `--no-drafts` once its pull request is ready), passes on an old accepted record holding one and on an added record whose only comment sits in a code span
- seen by: operator

### O4: The reference pages say what accept removes and what check fails on
- kind: support
- goal: G2
- fixes: P2
- needs: O1, O3
- touches: `docs/reference/decision-records.md`, `docs/reference/commands.md`
- checked by: `kmctl check` passing and the doc reviewer's pass
- seen by: operator

## Could invalidate this plan

- R1: The CI action's Commit suggestion may not be able to carry line removals spread through the body (GitHub applies a suggestion to one line range, and the action splits an accept into parts only in some cases), which would leave the suggestion path writing different bytes from `kmctl accept`. Settled by spike:strip-adr-template-comments/1: for a record the pull request adds whole, the action posts one suggestion that, applied, equals the stripped `accepted_text` byte for byte. For a draft already on the base, the removals send it to the existing `split_fallback_body` file comment naming `kmctl accept`, and no path posts a suggestion with different bytes; O2's test covers that fallback too.
