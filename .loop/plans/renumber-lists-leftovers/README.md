---
type: plan
title: 'Plan: renumber-lists-leftovers'
description: kmctl check --fix --base lists the lines that still say a moved record's old ADR number, leaving out the other record that keeps that number.
tags:
- plan
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T21:13:56+00:00'
slug: renumber-lists-leftovers
epic: null
depends_on: [ci-renumber-comment]
priority: null
schema_version: '2.0'
---

# renumber-lists-leftovers

<!-- This template was registered in planning. To capture an idea as a stub
instead (intent for later, promoted by the operator), write the plan with
`status: draft` in its front matter before running loopctl ticket register.
A hand-written plan's front matter needs type: plan, title, description and
slug; loopctl ticket register fills in generated. Optional: epic, depends_on,
priority, status, strictness and blocking. -->

Relayed from: none

## Intent

`kmctl check --fix --base` moves a clashing decision record through `mv`,
which rewrites links but not plain text such as an "ADR 0081" in a code
comment. `mv` lists those lines in `Moved.mentions`, but
`fix_decision_numbers` (`packages/kmctl/src/kmctl/mv.py`) drops the list,
because after a merge it also holds the title, heading and index entry of
the other record that keeps the number. An agent then has to search for the
leftovers itself, as one did on a real repository. After this ticket the
renumber keeps the mentions of the old `ADR NNNN`, leaving out each line
whose exact text is also in the base's version of its file (`git show
BASE:FILE`). After a merge, those are the base's lines about the record that
keeps the number: its own file, its index entry, and every page, rule or
code comment on the base that cites it. The lines that cite the moved
record were written on the branch, so they are not on the base and stay. The CLI (`packages/kmctl/src/kmctl/__init__.py`) prints them
after the `fixed` lines as lines to check by hand, and the MCP `check` tool
(`packages/kmctl/src/kmctl/mcp_server.py`) returns them as `mentions`. The
outcome: after a renumber in a repository where a workflow comment says the
old ADR number, the output names that line and none of the other record's.

## Problems

- P1: After a renumber, the lines that still say the moved record's old ADR number, such as code comments, are not reported, so a person or agent has to search for them.

## Goals

- G1: A renumber says every line it could not rewrite, and no line the base holds about the record that keeps the number.

## Outcomes

### O1: check --fix --base lists the leftover old-number lines, without the other record's
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/mv.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/src/kmctl/mcp_server.py`, `packages/kmctl/tests/test_check.py`, `docs/reference/commands.md`, `docs/reference/mcp-tools.md`
- checked by: tests that renumber, before and after merging the base, a record whose old ADR number a branch workflow file mentions, where a base page outside the record and the index also cites the kept record's number, and assert the CLI output and the MCP tool's mentions name the workflow line and none of the base's lines (the kept record's file, its index entry, or the base page)
- seen by: operator

## Could invalidate this plan

- none
