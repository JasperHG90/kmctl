---
type: verdict
title: 'Verdict: audit-on-demand plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of audit-on-demand: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-27T19:21:05+00:00'
slug: audit-on-demand
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach works: dispatching with --ref puts the check on the branch head
(spike:audit-keeps-state/3), gh pr view gives every field the resolve needs,
and a composite action can expose step outputs. One premise is wrong: a
refused run leaves the required `audit` check skipped, and skipped counts as
passing. That breaks the point of a mandatory check (p1). The fix is a
revision, not a rethink.

## Checked

- Spike audit-keeps-state/3: README, stdout and the script. A one-job
  dispatch-only workflow, started with --ref on a throwaway branch, ran at the
  branch head and its `audit` check run sat on that commit. origin/main's
  knowledge-audit.yml already has a workflow_dispatch trigger, so the workflow
  is registered and can be dispatched. That settles the listed risk.
- Base in the audit-keeps-state worktree: action.yml (`mode: previous`, the
  event check, HEAD_SHA, PR_NUMBER), action/agent.py `previous` and the
  three-dot `git diff BASE...HEAD`, .github/workflows/knowledge-audit.yml, and
  the starter's knowledge-audit template.
- Composite outputs: action.yml needs a top-level `outputs:` entry with
  `value: ${{ steps.<id>.outputs.x }}`. GITHUB_OUTPUT inside a composite step
  writes that step's outputs, so agent.py writing to it works. The caller job
  needs an `id` on the uses step and job-level `outputs:`. Publish must list
  previous in `needs` to read needs.previous.outputs. All of this is
  buildable, and O2/O3's tests cover it.
- gh pr view --json isDraft,state,headRefOid,isCrossRepository,baseRefName
  covers draft, closed, fork, stale and the base. pull-requests: read is
  enough.
- Dispatch-time steps: the event check, HEAD_SHA, GITHUB_BASE_REF and
  PR_NUMBER are all empty on a dispatch. The plan replaces each with the
  pr/base/head inputs. On a dispatch the checkout is github.sha, the branch
  head, and fetch-depth 0 brings origin/BASE, so the three-dot diff still
  compares against the merge base.
- Required check name: no other workflow has a job named `audit`. Requiring
  `audit` only works once p1 is fixed.
- Eval rows r1 to r9 test what they claim. None tests that a refusal leaves
  the required check red (p1).
- 2.0 facts: one problem, one goal, O1 to O3 behaviour and O4 support. The
  needs chain and touches match the prose.

## Findings

- p1: a refused dispatch leaves `audit` skipped, which a required check
  treats as passing. Draft pull requests, and a stale dispatch on another pull
  request's branch, can then merge with no audit. The dispatch-only workflow
  must also drop the pull_request-based job `if`s, or every job skips.

## Notes

- The spike shows the check run on the head commit. It did not show branch
  protection accepting it. GitHub matches required checks by name on the head
  SHA, so that should hold. The operator will see it the first time the check
  is required.
- After a refusal, publish (`!cancelled()`) still runs with an empty pr and
  fails. That is noisy but harmless.
