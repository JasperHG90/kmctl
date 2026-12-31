---
type: plan
title: 'Plan: renumber-comment-minimize'
description: Once a decision number clash is fixed, suggest marks its renumber comment resolved and minimizes it instead of deleting it.
tags:
- plan
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T22:00:00+00:00'
slug: renumber-comment-minimize
epic: null
depends_on: [ci-renumber-comment]
priority: null
schema_version: '2.0'
---

# renumber-comment-minimize

<!-- This template was registered in planning. To capture an idea as a stub
instead (intent for later, promoted by the operator), write the plan with
`status: draft` in its front matter before running loopctl ticket register.
A hand-written plan's front matter needs type: plan, title, description and
slug; loopctl ticket register fills in generated. Optional: epic, depends_on,
priority, status, strictness and blocking. -->

Relayed from: none

## Intent

After ci-renumber-comment, the action's suggest mode (`action/agent.py`
`_flag_renumbers`) deletes a renumber comment once the record no longer
clashes, so the pull request loses the record of what happened. After this
ticket it keeps the comment: it edits the body to open with a line saying
the clash is resolved, changes the comment's marker from
`<!-- kmctl:renumber PATH -->` to `<!-- kmctl:renumber-resolved PATH -->`
so later runs leave it alone (GitHub's REST API does not say whether a
comment is minimized), and minimizes it as resolved with GitHub's GraphQL
`minimizeComment` mutation on the comment's `node_id`. When GitHub refuses
the minimize, it deletes the comment as before, so a resolved clash never
stays looking open. A later clash on the same record posts a new comment.
The outcome: on a pull request whose clash was fixed, the comment stays,
says it is resolved, and is minimized.

## Problems

- P1: When a decision number clash is fixed, suggest deletes the renumber comment, so the pull request no longer shows that a clash happened or how it was fixed.

## Goals

- G1: A fixed clash leaves its comment on the pull request, marked resolved and minimized.

## Outcomes

### O1: suggest marks a fixed clash's comment resolved and minimizes it
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `action/agent.py`, `tests/test_agent.py`, `action.yml`, `docs/how-to/install-the-plugin-and-the-ci-action.md`
- checked by: tests in `tests/test_agent.py` with a fake gh that serves the GraphQL mutation: a fixed clash edits the comment to the resolved marker and text and minimizes it with classifier RESOLVED; a later run leaves it alone; a refused minimize deletes it; a new clash posts a new comment
- seen by: operator

## Could invalidate this plan

- none
