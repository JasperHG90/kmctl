---
type: plan
title: 'Plan: decision-shape-compliance'
description: Find out why only 29% of the after arm's decision records follow the short shape, and make the writer or the check close the gap.
slug: decision-shape-compliance
status: draft
epic: kmctl-structure-only
depends_on:
- kmctl-decision-quality-after
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T01:08:27+00:00'
---

# decision-shape-compliance

## Intent

The decision-quality after arm (kmctl-decision-quality-after) found the
length caps work (no body over 200 words, median 156, down from 281), but
only 0.29 of records follow the short shape `score.py` checks (Context in
at most three sentences, a "We chose X over Y because Z" Decision, at most
three Consequences bullets), up from 0.0.

Measure first, with a script in `.okf/prototypes/decision-quality/`: which
part of the shape each failing record breaks. Then decide, per part,
whether `kmctl check` should enforce it on new records (code over prose,
`.claude/rules/prompts-may-code-must.md`) or whether the scorer is
stricter than the rule.

It worked when shape compliance in a rerun of the after arm is at least
0.8, with the length numbers no worse.
