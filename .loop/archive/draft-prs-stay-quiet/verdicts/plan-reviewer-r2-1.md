---
type: verdict
title: 'Verdict: draft-prs-stay-quiet plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of draft-prs-stay-quiet: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-01T08:52:57+00:00'
slug: draft-prs-stay-quiet
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

p1 is settled. The plan now covers every place that posts the pending
status or suggestion comments on a draft: the action's pending and suggest
modes (which reach ci.yml's suggest job and the starter's pending
workflow), and this repository's own gh-api pending workflow through its
job `if`. No open risk could break the plan.

## Checked

- .github/workflows/knowledge-audit-pending.yml: the mark job's `if` is a
  plain expression today; appending `&& !github.event.pull_request.draft`
  works, and `ready_for_review` is already in its types, so marking ready
  posts the pending status as before.
- tests/scripts/test_workflows.py `test_pending_workflow_posts_audit_pending`
  asserts the exact `if` string, so the builder must change that assertion;
  the plan names this file in touches. r3's `-k 'pending and draft'` needs a
  test name holding both words, which is a build detail.
- The moved R1 reasoning in the intent (a missing required status blocks
  merging only; a draft cannot merge; the job is not named audit) matches
  my round 1 check.
- 2.0 facts: one problem, one goal, one behaviour outcome that ships alone,
  needs none; touches cover action.yml, agent.py, both workflows' tests,
  the pending workflow and the how-to page the prose and r2 mention.

## Findings

- p1 (resolved): the repo's gh-api pending workflow now gets the draft guard in its job if, pinned by the workflow test and eval row r3.
