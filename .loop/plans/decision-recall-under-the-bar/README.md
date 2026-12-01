---
type: plan
title: 'Plan: decision-recall-under-the-bar'
description: Find out why the after arm's bar recall fell from 0.96 to 0.53 on the decision-quality gold set, starting with the changes the bar plainly covers.
slug: decision-recall-under-the-bar
status: draft
epic: kmctl-structure-only
depends_on:
- kmctl-decision-quality-after
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T01:08:25+00:00'
---

# decision-recall-under-the-bar

## Intent

The decision-quality after arm (kmctl-decision-quality-after) measured bar
recall 0.53 [0.39, 0.67], down from the baseline's 0.96 [0.85, 0.99], while
precision barely moved (0.58 to 0.62, intervals overlap). The writer now
skips about half the changes the operator labelled "needs a record".

The label conflict the prototype README flags (6 gold "yes" changes are
product features the bar excludes) does not explain it: a by-hand count in
the after arm's review found recall fell about as far on the 9 "yes"
changes the bar plainly covers (0.93 to 0.52) as on the 6 product-feature
ones (1.0 to 0.56).

First, add a script in `.okf/prototypes/decision-quality/` that reproduces
that split from `gold.json`, `sample.json` and both arms' `records.jsonl`.
Then read the after arm's skipped samples on the 9 covered changes and find
out why the writer skipped them: the bar's wording, the briefing, or the
writer's reading of "already enforced". Change the rules, not the gold
labels; relabelling is the operator's call and is not this ticket's lever.

It worked when bar recall on the 9 covered changes, in a rerun of the after
arm, is back within the baseline's interval, without precision dropping
below the after arm's 0.62.
