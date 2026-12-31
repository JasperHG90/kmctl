---
type: plan
title: 'Plan: decision-supersedes-front-matter'
description: Decide whether a decision's supersession moves from the body Supersedes section into front matter beside related.
slug: decision-supersedes-front-matter
status: draft
depends_on:
- decision-record-template
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-04T08:19:52+00:00'
---

# decision-supersedes-front-matter

Relayed from: decision-record-template, the operator asked whether superseded-by and other relations belong in front matter once `related` lands there.

## Intent

Once ADR 0083 adds a `related` front matter field, supersession is the one
relation a decision still states in its body: the supersede tool writes a
`## Supersedes` section into the new record, and a deprecated status or a
dated Corrections line into the old one, which `check_supersedes` checks.
Decide whether a decision should carry `supersedes` and `superseded_by` in
front matter, or one typed relation list that `related` joins, and if so
move the supersede tool, `check_supersedes`, the schema, `mv` and the docs to
it while older records keep their body sections. It worked when a record
superseded after this change names its relation only in front matter and
`kmctl check` resolves both directions.

## Problems

- P1: Supersession lives in the body while related concepts live in front matter, so a reader or tool looks in two places for a record's relations.

## Goals

- G1: A decision states all of its relations to other concepts in one checked place.

## Outcomes

### O1: The supersede tool writes supersedes and superseded_by in front matter, and kmctl check resolves both
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/supersede.py`, `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/src/kmctl/okf.py`
- checked by: tests that supersede writes both fields and check fails one that does not resolve
- seen by: operator

## Could invalidate this plan

- Writing superseded_by into an accepted record's front matter could trip the rewrite check or the rule that accepted records keep their text; to spike before ready.
