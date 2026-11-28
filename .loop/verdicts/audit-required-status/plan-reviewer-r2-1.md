---
type: verdict
title: 'Verdict: audit-required-status plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of audit-required-status: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-28T09:44:10+00:00'
slug: audit-required-status
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

All three round 1 findings are resolved. Spike 2 tests the gate itself: a
ruleset entry bound to integration 15368 accepts a commit status that a
dispatch run posted. The plan forbids a pending job named `audit` and makes
the starter declare `statuses: write`. No open risk could break the plan.

## Checked

- Spike audit-required-status/2: the README outcome, stdout, run.json (exit 0)
  and the copied spike_gate.sh. The script creates a ruleset requiring
  `audit-spike` from 15368 on a throwaway base branch and reads the pull
  request's mergeStateStatus before and after the dispatch run. It exits 0
  only on BLOCKED, then not BLOCKED. The output shows BLOCKED, then UNSTABLE.
- The revised plan's prose against its facts. The same-repository guard,
  `pull_request.head.sha`, the job-name rule, the starter's permissions and
  copier.yml's help are each in the prose, the O2 and O3 checked-by lines and
  the touches.
- Rows r3, r6 and r7. r3 and r6 now name the job-name rule, the guard and the
  permissions. r7's awk exits 1 when ADR 0061 has no `## Correction,`
  heading.

## Findings

- p1: resolved by spike 2.
- p2: resolved; the job-name rule is in the plan and checked by r3 and r6.
- p3: resolved; the permissions and the copier help are in O3 and r6.

## Notes

- When building the name check, test both the job key and any `name:` it
  sets, since the check run takes the `name:` when there is one.
- ADR 0061 is still a draft on local main and accepted only on PR #83's
  branch. The Correction fits once that acceptance lands, so expect a small
  front-matter conflict when the two meet.
