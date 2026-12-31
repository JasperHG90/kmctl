---
type: verdict
title: 'Verdict: audit-on-demand plan-reviewer round 3'
description: 'plan-reviewer verdict for round 3 of audit-on-demand: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-27T19:28:18+00:00'
slug: audit-on-demand
pass: plan-reviewer
round: 3
body_schema: verdict/1
---

## Summary

p1 is resolved. A refused dispatch now leaves a failed `audit` check, never a
skipped one. The audit job cannot skip on a dispatch, and the starter's
missing key fails instead of skipping. No open risk could break the plan.

## Checked

- The revised Intent bullet "A refusal turns the check red", the "It worked
  when" line, and O3's checked-by line. They cover the gate step, `!cancelled()`,
  the dropped same-repository condition, publish gated on previous, and the
  starter's key check.
- Eval row r11 runs workflow tests for this repository and the starter,
  including the gate run in bash for both results. Rows r7 and r8 are
  unchanged and still match their claims.
- New risks from the change: a wrong-branch dispatch now leaves a failed
  check on the other pull request's head. That only forces a fresh run there,
  which is the intended direction. A failed audit with previous successful
  still reaches publish, as before.
- The 2.0 facts still match the prose. O3's touches already list both
  workflows and their tests.

## Findings

- p1: resolved by the gate step and its tests (r11).

## Notes

The composite-output wiring from round 1 (top-level outputs, step id, job
outputs, publish needing previous) is left to the build, as the coordinator
noted.
