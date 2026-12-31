---
type: plan
title: 'Plan: kmctl-decision-quality-after'
description: Re-run the decision-quality gold-set measurement on the new rules once kmctl-decision-bar and kmctl-short-decisions land, and report it beside the baseline.
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T13:16:25+00:00'
slug: kmctl-decision-quality-after
epic: kmctl-structure-only
depends_on:
- kmctl-decision-quality
- kmctl-decision-bar
- kmctl-short-decisions
priority: null
schema_version: '2.0'
---

# kmctl-decision-quality-after

Relayed from: none

## Intent

The operator asked that the quality of decision records be measured, not
guessed. `kmctl-decision-quality` builds a gold set of 30 real changes
labelled by the operator, and runs the baseline arm on today's rules. This
ticket runs the after arm, once `kmctl-decision-bar` (when to write a
record) and `kmctl-short-decisions` (how a record reads) have both landed.
It reports the two arms side by side. It is its own ticket so that neither
sibling's plan review reopens, and because an outcome in
`kmctl-decision-quality` cannot wait on tickets that depend on it.

The after arm runs the command `kmctl-decision-quality` writes into its
prototype's README (`run_arm.py after HEAD`, then `match.py after`, then
`score.py`), with the same model, samples, judge and one revise turn against the ref's
`kmctl check` as the baseline, so the caps `kmctl-short-decisions` enforces
through the check reach the after arm's records as they would in a session
(review finding a3, plan round 1). The runner reads the rule file and calls
only `kmctl init`, `kmctl briefing`, `kmctl check` and the library function
`new_concept`, which `kmctl-thin-cli` keeps, so it runs on HEAD whether or
not thin-cli has landed (finding a1). The after arm measures the whole epic's
writing context at that ref, not the bar and the shape alone; the README says
so.

It worked when the prototype README holds a table with one row per metric
(bar precision and recall against gold, judge match on choice, rejected
option and reason, body and description words against the caps, shape
compliance, the readability metric if it passed its bar, records per
change, cost), with a baseline column and an after column, both produced by
`score.py`.

Not in scope: changing the rules, the gold labels or the scripts. If the
after numbers are worse than the baseline on a metric, this ticket reports
it and opens a follow-up; it does not tune the rules to the gold set.

## Problems

- P1: Nothing measures whether the new decision bar and the short shape produce better decision records than today's rules on the same changes

## Goals

- G1: The epic's effect on decision records is a measured before and after on the operator's gold set

## Outcomes

### O1: The after arm runs on the new rules and the prototype README reports both arms side by side
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `new:.okf/prototypes/decision-quality/results/after/context.md.txt`, `new:.okf/prototypes/decision-quality/results/after/records.jsonl`, `new:.okf/prototypes/decision-quality/results/after/matches.jsonl`, `new:.okf/prototypes/decision-quality/results/after/scores.json`, `new:.okf/prototypes/decision-quality/README.md`
- checked by: tests/test_decision_quality_prototype.py, which `kmctl-decision-quality` writes to check every results/ARM/scores.json that exists against the README, now finds the after arm's numbers there (review finding a4, plan round 2); the run's cost recorded beside the baseline's
- seen by: operator

## Could invalidate this plan

- none
