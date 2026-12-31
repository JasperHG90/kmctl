---
type: plan
title: 'Plan: ci-renumber-comment'
description: The action's suggest mode comments on each decision record whose number the base took, saying how to renumber it with the CLI or an agent, and agents know what "Renumber this to N" asks.
tags:
- plan
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T20:47:36+00:00'
slug: ci-renumber-comment
epic: null
depends_on: [fix-renumbers-clash]
priority: null
schema_version: '2.0'
---

# ci-renumber-comment

<!-- This template was registered in planning. To capture an idea as a stub
instead (intent for later, promoted by the operator), write the plan with
`status: draft` in its front matter before running loopctl ticket register.
A hand-written plan's front matter needs type: plan, title, description and
slug; loopctl ticket register fills in generated. Optional: epic, depends_on,
priority, status, strictness and blocking. -->

Relayed from: fix-renumbers-clash, review round 2 notes: fix_decision_numbers' docstring leaves out mv's ConceptError, and when a later move is refused the earlier moves are made but not printed.

## Intent

After fix-renumbers-clash, `kmctl check --fix --base` renumbers a clashing
decision record, but on a pull request the only sign of a clash is the
failed knowledge check. This ticket makes the action's suggest mode
(`action/agent.py` `suggest`, `action.yml`) also post one file comment on
each decision record the pull request adds whose number the base gave to
another record. The comment names the record holding the number on the base
and the number to move to, and says how to fix it both ways: with the CLI
(`git fetch origin`, then `kmctl check --fix --base origin/BASE`, then
commit what it prints) and with your own coding agent in a checkout of the
branch (ask it "Renumber this to NNNN"). No agent acts on a reply to the
comment: Hermes, this repo's pull request agent, cannot change code, and a
repository using the published action may have none; an agent that pushes
in answer to a reply is a separate ticket. A later run leaves a current comment alone, edits it when the
number to move to changed, and deletes it once the clash is gone. A GitHub
Commit suggestion cannot rename a file, so the comment carries no
suggestion. Agents learn what that ask means from kmctl's briefing
(`packages/kmctl/src/kmctl/briefing.py`) and the MCP server's instructions
(`packages/kmctl/src/kmctl/mcp_server.py`): run `check` with fix and base,
or `mv` to the number the person names when it differs. The outcome: on a
pull request whose added record's number main took, suggest posts one
comment with both fixes, and the briefing names the ask.

## Problems

- P1: On a pull request, a decision number clash shows only as a failed check, with no comment saying how to fix it with the CLI or an agent.
- P2: An agent told "Renumber this to NNNN", or shown the CI comment, has nothing in its briefing or kmctl's MCP instructions that maps the ask to check with fix and base, or to mv for a number the person chose.
- P3: fix_decision_numbers does not document the ConceptError mv raises, and when a later move is refused the earlier moves are made but not reported.

## Goals

- G1: A person or agent sees on the pull request itself how to fix a clash, and can fix it in one step.
- G2: kmctl's renumber reports every file it changed, even when it stops part way.

## Outcomes

### O1: suggest comments on each clashing decision record with the CLI and the agent fix
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `action/agent.py`, `action.yml`, `tests/test_agent.py`, `docs/how-to/install-the-plugin-and-the-ci-action.md`
- checked by: tests in `tests/test_agent.py` that run suggest on a pull request whose added record's number the base took and assert one marked file comment naming the base record, the new number, the kmctl check --fix --base command and the "Renumber this to NNNN" ask; that a second run posts nothing, a changed target edits it, and a fixed clash deletes it
- seen by: operator

### O2: The briefing and the MCP instructions say what "Renumber this to NNNN" asks
- kind: behaviour
- goal: G1
- fixes: P2
- needs: none
- touches: `packages/kmctl/src/kmctl/briefing.py`, `packages/kmctl/src/kmctl/mcp_server.py`, `packages/kmctl/tests/test_briefing.py`, `docs/reference/mcp-tools.md`
- checked by: a briefing test that the routing text names a decision number clash, "Renumber this to", check with fix and base, and mv for a number the person chose; a test that the MCP instructions say the same
- seen by: calling code

### O3: The renumber reports what it moved when a later move is refused
- kind: behaviour
- goal: G2
- fixes: P3
- needs: none
- touches: `packages/kmctl/src/kmctl/mv.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/src/kmctl/mcp_server.py`, `packages/kmctl/tests/test_check.py`
- checked by: tests with two clashing records where mv refuses the second, asserting the CLI prints the first move as fixed and exits 2, and the MCP check tool's refusal names the first move
- seen by: operator

## Could invalidate this plan

- R1: GitHub may refuse a file-level review comment on a record the pull request adds when suggest runs on the pull request merge checkout, or the record's path in the diff may not be the one decision_renumbers names, so the comment cannot be placed where the clash is. Settled by spike:ci-renumber-comment/1: on a merge checkout built as GitHub builds it, decision_renumbers named decisions/0002-pr and diff_ranges keyed exactly .okf/decisions/0002-pr.md; suggest already posts file comments on added records (file_comment_body, and its tests in tests/test_agent.py).
