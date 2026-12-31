---
type: verdict
title: 'Verdict: renumber-comment-minimize plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of renumber-comment-minimize: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-02T22:01:32+00:00'
slug: renumber-comment-minimize
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

No open risk could break this plan. Falling back to delete when GitHub refuses the minimize is sound, because the worst case is today's behaviour.

## Checked

- The workflow token has minimized comments before. On origin/land/ci-renumber-comment, `hide_outdated` (called from `publish_comment`) runs GraphQL `minimizeComment` on a REST `node_id`. So the call shape and the permission have been used before.
- Review comments from `pulls/{pr}/comments` carry `node_id`, and GitHub lets a `PullRequestReviewComment` be minimized.
- `gh api graphql` exits nonzero on a GraphQL error, so `gh()` raises `GhFailed` and the fallback can catch it.
- The marker works. `_flag_renumbers` finds old comments by the prefix `RENUMBER_MARK.split("{", 1)[0]`, which is `<!-- kmctl:renumber ` with a trailing space. `<!-- kmctl:renumber-resolved PATH -->` does not start with that prefix, so later runs skip resolved comments, and a new clash on the same path finds no open comment and posts a new one. The change goes in the existing stale-comment branch, which deletes today.
- The facts match the prose: one behaviour outcome, its touches, P1 and G1. That includes action.yml and the how-to for r4.

## Findings

None.

## Notes

For the build, not blocking: the plan edits the body before it minimizes. If the minimize fails and the fallback delete then also fails (a transient error), the comment keeps the resolved marker without being minimized, and later runs never come back to it. Whether to minimize first or accept that case is an implementation choice.
