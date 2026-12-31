---
type: plan
title: 'Plan: decision-recall-under-the-bar'
description: The instructions tell an agent to write a choice's draft record in the same change, unasked, ahead of the unchanged bar sentence, and a script reproduces the recall split; decision-quality-after2 measures the effect.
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
0.62). Counted as `score.py` counts, recall fell as far on the 9 gold "yes"
changes the bar plainly covers (25/27 = 0.93 to 14/27 = 0.52) as on the 6
product-feature ones (18/18 = 1.0 to 10/18 = 0.56), so the gold labels do
not explain it.

The likely cause is the lead. Before the epic, duty 1 of the CLAUDE.md
block (`packages/kmctl/src/kmctl/scaffold.py`) opened with an instruction:
"Record each choice as a decision when you make it". kmctl-decision-bar
made it open with a limit: "A decision record is written only when a
choice changes how the team builds software ...", and the Decisions section
of the okf-bundle rule opens with the same limit. Timing is not what is
missing: the after arm's context already said "A decision gets its record
at the moment it is made, in the same change that acts on it" (rule) and
"Write one when you make such a choice" (block). What changed between the
baseline and after arms is that the first thing an agent reads about
decisions now tells it when not to write one.

Lead with the instruction again, without reopening which choices count:
ADR 0071 (the decision bar, a draft) rejected recording each choice, and
the tests that pin the bar sentence (`test_apm_package.py`'s
same-bar-sentence test, which also bans "record each choice";
`test_init.py`'s block test; `judging.md`; the how-to; the prototype's
`BAR`) stay as they are. The new lead sentence, in the CLAUDE.md block's
duty 1 and as the first line of the rule's Decisions section (both package
copies and this repository's `.claude/rules/okf-bundle.md`, Antigravity
regenerated), is: "When a choice meets this bar, write its draft record in
the same change, without being asked:", followed by the bar sentence word
for word. In the block it replaces the existing "Write one when you make
such a choice" clause (which becomes "Write it with the `new` tool ..."),
so nothing says the same thing twice. In the briefing, which is at 486 of
its 500 estimated tokens, replace words rather than add a line: the `new`
entry of its Verbs line says to write a draft decision unasked when a
choice meets the bar. ADR 0071 needs no change: this changes the order of
the instruction, not which choices count.

Also add `new:.okf/prototypes/decision-quality/scripts/recall_split.py`, which prints bar recall per arm on the
covered and the product-feature "yes" changes, taking the product-feature
set the way `label_stats.py` does (from the decision-gaps labels, so 6 and
9, not 5 and 10), so the split above is reproducible. It prints recall
only: precision on a set of "yes" changes alone is always 1.0. Its test
checks the baseline and after lines by arm name, so a later arm does not
break it.

The effect is measured by `decision-quality-after2`, which reruns the arm at
a main that holds this change: `run_arm.py` reads a committed ref, never the
working copy, so it cannot run inside this ticket.

Not in scope: the bar's scope, ADR 0071, the gold labels or the scorer.

## Problems

- P1: Since the bar, the first thing an agent reads about decisions is when not to write one, and agents record about half the team-level choices they make
- P2: The recall split by kind of change exists only as a by-hand count

## Goals

- G1: Agents write a draft record unasked when a choice meets the bar
- G2: The recall split is reproducible

## Outcomes

### O1: The recall split is a committed script
- kind: behaviour
- goal: G2
- fixes: P2
- needs: none
- touches: `new:.okf/prototypes/decision-quality/scripts/recall_split.py`, `.okf/prototypes/decision-quality/README.md`, `tests/test_decision_quality_prototype.py`
- checked by: the script reproduces covered 0.93 to 0.52 and product features 1.0 to 0.56 from the committed results
- seen by: operator

### O2: The block and the rule lead with writing the draft unasked, then the unchanged bar sentence; the briefing says the same
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/scaffold.py`, `packages/kmctl/src/kmctl/briefing.py`, `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`, `.claude/rules/okf-bundle.md`, `packages/kmctl/tests/test_apm_package.py`, `packages/kmctl/tests/test_init.py`, `packages/kmctl/tests/test_briefing.py`
- checked by: tests that the block's duty 1 and the first line of each rule copy's Decisions section open with the lead sentence followed by the bar sentence word for word, the block no longer holds "Write one when you make such a choice", the briefing's new entry says to write a draft when a choice meets the bar, the briefing stays under 500 tokens, the same-bar-sentence test still passes, and the Antigravity copies are in sync
- seen by: operator

## Could invalidate this plan

- none
