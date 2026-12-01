---
type: plan
title: 'Plan: decision-recall-under-the-bar'
description: Agents record each team-level choice as a draft again when they make it, so bar recall on the decision-quality gold set returns from 0.53 toward the baseline's 0.96 without losing precision.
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
schema_version: '2.0'
---

# decision-recall-under-the-bar

Relayed from: the operator, running end-to-end check 1 on 2026-12-01: "I also
need it to do this automatically as in the previous versions of kmctl,
where decisions were also auto-captured."

## Intent

The decision-quality after arm measured bar recall 0.53 [0.39, 0.67], down
from the baseline's 0.96 [0.85, 0.99]; precision barely moved (0.58 to
0.62). A by-hand count in that ticket's review found recall fell as far on
the 9 gold "yes" changes the bar plainly covers (0.93 to 0.52) as on the 6
product-feature ones, so the gold labels do not explain it.

The likely cause is wording. Before the epic, duty 1 of the CLAUDE.md block
`kmctl init` writes (`packages/kmctl/src/kmctl/scaffold.py`) was an order:
"Record each choice as a decision when you make it". kmctl-decision-bar
turned it into a limit: "A decision record is written only when a choice
changes how the team builds software ...". The briefing
(`packages/kmctl/src/kmctl/briefing.py`) never says to record at all, and
the rule (`okf-bundle` in both package copies) leads its Decisions section
with the same limit.

Change the wording, not the bar: lead duty 1, the rule's Decisions section
and one briefing line with the order (record each choice that changes how
the team builds, as a draft, when you make it, in the same change), then
give the bar as what to skip (a product feature by itself, a choice code or
a lint already enforces). Keep the briefing under its 500-token budget.

First, add `new:.okf/prototypes/decision-quality/scripts/recall_split.py`,
which prints bar recall and precision per arm on the 9 covered changes and
the 6 product-feature ones from `gold.json`, `sample.json` and each arm's
`records.jsonl`, so the review count is reproducible. Then rerun the after
arm on the new wording as a third arm, `after2`, with the same command,
writer, judge and samples, and report it beside the other two.

It worked when `after2`'s bar recall is back within the baseline's interval
(at least 0.85) and its bar precision is at least the after arm's 0.62,
with no record body over 400 words.

If after2's recall stays near 0.53, the wording is not the cause: this ticket reports that in the README and leaves the next lever, the bar's own scope, to the operator.

Not in scope: changing the gold labels, the scorer, or the bar's meaning.

## Problems

- P1: Since the decision bar, agents record only about half the team-level choices they make, because the instruction leads with when not to record and the briefing never says to record

## Goals

- G1: Agents record each team-level choice as a draft when they make it, and still skip what the bar excludes

## Outcomes

### O1: The recall split is a committed script
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `new:.okf/prototypes/decision-quality/scripts/recall_split.py`, `.okf/prototypes/decision-quality/README.md`
- checked by: the script reproduces the review's split (covered 0.93 to 0.52, product features 1.0 to 0.56) from the committed results
- seen by: operator

### O2: The record-decisions duty leads with the order, in the CLAUDE.md block, the rule and the briefing
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/scaffold.py`, `packages/kmctl/src/kmctl/briefing.py`, `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`, `.claude/rules/okf-bundle.md`, `packages/kmctl/tests/test_apm_package.py`, `packages/kmctl/tests/test_briefing.py`
- checked by: tests that the block's duty 1, the rule's Decisions section and the briefing each say to record each team-level choice as a draft when it is made, the briefing stays under 500 tokens, and the Antigravity copies are in sync
- seen by: operator

### O3: A third arm on the new wording recovers recall
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O2
- touches: `new:.okf/prototypes/decision-quality/results/after2/records.jsonl`, `new:.okf/prototypes/decision-quality/results/after2/matches.jsonl`, `new:.okf/prototypes/decision-quality/results/after2/scores.json`, `.okf/prototypes/decision-quality/README.md`
- checked by: after2's bar recall at least 0.85 and precision at least 0.62, reported beside the baseline and after arms
- seen by: operator

## Could invalidate this plan

- none
