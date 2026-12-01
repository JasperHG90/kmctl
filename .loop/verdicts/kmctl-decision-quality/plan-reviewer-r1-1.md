---
type: verdict
title: 'Verdict: kmctl-decision-quality plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of kmctl-decision-quality: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-30T13:22:33+00:00'
slug: kmctl-decision-quality
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

Fail. The approach works: spike:kmctl-decision-quality/1 settles risk 1. Two things could still break the measurement. First, the arm runner has no way to build the template that holds up across refs, while kmctl-thin-cli removes `kmctl new` and the template carries a timestamp (p1). Second, the gold is labelled against a bar sentence that does not exist yet (p2). The no-tools writer also cannot see the epic's length check (p3), and the touches do not match what changes (p4). None of these needs a rethink.

## Checked

- Risk 1 evidence: the spike's README, run.json, stdout and writer_spike.py. All 7 calls parsed; records on 5 of 5 positives and 0 of 2 negatives; titles matched the hidden choices; median body 0.57x the real one. The README states the limits (7 units, file lists not diffs). Cost was $0.053 per call against the plan's $0.04 estimate, still under $10 an arm.
- Inputs exist: decision-gaps' units.jsonl, labels.json, judge.jsonl and hide.py; the 10 rewrites in spike:kmctl-short-decisions/1; the per-ADR build/product kind in spike:kmctl-decision-bar/1's stdout. That gives about 14 build units outside 0033 for the 10 slots and 14 product units for the 8, with 0023 and 0042 among the product ones.
- `new_concept` in concepts.py takes `now`. A fresh `kmctl new decision` writes `generated.at`. kmctl-thin-cli's plan removes the `new` and `schema` verbs.
- The sibling plans kmctl-decision-bar, kmctl-short-decisions and kmctl-decision-quality-after: depends_on order, the after-arm command and paths agree.

## Findings

- p1: run_arm cannot build the template the same way across refs (thin-cli removes `kmctl new`), and generated.at breaks byte-for-byte.
- p2: gold (1) is labelled against a bar sentence kmctl-decision-bar has not written.
- p3: the no-tools writer never meets `kmctl check`, so the epic's length check is left out of the after arm.
- p4: touches name files this ticket only reads, miss the test file, and O1's one draft per unit cannot hold for plain negatives.
