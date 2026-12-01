---
type: plan
title: 'Plan: decision-quality-after2'
description: Rerun the decision-quality gold-set arm at a main that holds decision-recall-under-the-bar's wording, as arm after2, and report it beside the baseline and after arms.
slug: decision-quality-after2
epic: kmctl-structure-only
depends_on:
- decision-recall-under-the-bar
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T08:55:59+00:00'
---

# decision-quality-after2

Relayed from: the operator, on auto-capture during the end-to-end checks on
2026-12-01.

## Intent

`decision-recall-under-the-bar` makes the instructions lead with writing a
choice's draft record unasked, in the same change, before the unchanged bar
sentence, as duty 1 led with an instruction before the epic. This ticket measures whether that brings bar recall back. It runs
at main once that ticket has landed, because `run_arm.py` reads a committed
ref through a git worktree, never the working copy:

```
python3 .okf/prototypes/decision-quality/scripts/run_arm.py after2 HEAD && python3 .okf/prototypes/decision-quality/scripts/match.py after2 && python3 .okf/prototypes/decision-quality/scripts/score.py
```

Same writer, judge, gold and 3 samples per change as the other arms. Before
reporting, confirm the after2 context file holds the new lead
sentence ("without being asked") and differs from the after arm's; if not, the run
measured the old wording and is redone.

It worked when the prototype README has an `### After2 arm` section with
every number in after2's scores beside the baseline and after
columns, and reads the result honestly. The hope is bar recall at least 0.85
with precision at least 0.62 and no body over 400 words. If recall stays
near 0.53, leading with the instruction is not enough: the README says only
that, and lists what is left untested (the bar's own scope, ADR 0071, and how
the writer reads "already enforced") for the operator to choose from.

Not in scope: changing the rules, scripts or gold labels.

## Problems

- P1: Nobody knows yet whether leading with the instruction brings back the decisions agents stopped recording

## Goals

- G1: The lead sentence's effect on bar recall and precision is measured on the gold set

## Outcomes

### O1: Arm after2 runs on the new wording and the README reports it beside the other arms
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `new:.okf/prototypes/decision-quality/results/after2/arm.json`, `new:.okf/prototypes/decision-quality/results/after2/context.md.txt`, `new:.okf/prototypes/decision-quality/results/after2/records.jsonl`, `new:.okf/prototypes/decision-quality/results/after2/matches.jsonl`, `new:.okf/prototypes/decision-quality/results/after2/scores.json`, `.okf/prototypes/decision-quality/README.md`
- checked by: tests/test_decision_quality_prototype.py finds every after2 number in the README; after2's context holds the lead sentence and differs from after's; its cost is recorded
- seen by: operator

## Could invalidate this plan

- none
