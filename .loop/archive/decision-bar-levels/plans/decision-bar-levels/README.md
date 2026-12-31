---
type: plan
title: 'Plan: decision-bar-levels'
description: The decision bar records every team-level choice, even one a file in the change reflects, unless a test or lint enforces it, and names the level that counts (a tool, not a detail inside an already recorded choice).
slug: decision-bar-levels
epic: kmctl-structure-only
depends_on: []
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T11:38:24+00:00'
---

# decision-bar-levels

Relayed from: the operator, on 2026-12-01: "Do (a) for now. Also broaden it
to say that if a decision is made, a short decision record is still
required. It's about levels ('we decided to use prek' is more consequential
than 'we added a pytest hook to prek')."

## Intent

Measured: with the instructions leading with writing the draft unasked
(arm after2), bar recall on the gold set is 0.64 against the baseline's
0.96; on the 9 "yes" changes the bar plainly covers, the writer still skips
10 of 27 samples. The current bar ends "and no code or lint already
enforces it", and the writer can read a config or workflow file that merely
holds the choice as code that enforces it.

New bar sentence, replacing the old one word for word everywhere it is
pinned: "A decision record is written when a choice changes how the team
builds software (process, architecture, conventions, the toolchain), even
when a file in the change holds it, unless a check (a test or a lint that
fails when someone breaks the choice) already enforces it. A product
feature is not a decision by itself, and neither is a detail inside a
choice already recorded: \"we use prek\" needs a record; \"we add a pytest
hook to prek\" does not."

Every live surface that states or paraphrases the old exemption changes
with it, not only the pinned sentence: the decision-gaps judging
reference's "not a decision" answer (which exempts "a choice that code or a
lint the change adds already enforces"), step 3 of the how-to ("Ask whether
code or a lint already enforces it", plus a step on the level of a choice),
step 6 of the decision-log-review skill (which checks records against the
old bar), the init-block line in `docs/reference/commands.md`, and ADR
0071's `description` (which `kmctl check --fix` copies into the index).

It goes in the okf-bundle rule (both package copies and
`.claude/rules/okf-bundle.md`, Antigravity regenerated), the CLAUDE.md
block (`packages/kmctl/src/kmctl/scaffold.py`), the decision-gaps skill
(its SKILL.md and judging reference), the how-to
`docs/how-to/decide-whether-a-choice-needs-a-decision-record.md`, and the
test pin `DECISION_BAR` in `packages/kmctl/tests/helpers.py`, with the
tests that compare against it. The lead sentence from
decision-recall-under-the-bar ("When a choice meets this bar, write its
draft record in the same change, without being asked:") stays in front of
it. ADR 0071 is still a draft, so its Decision and Context change to the
new bar in place, and its title if it no longer fits; the operator accepts
it later.

Not changed: the decision-quality prototype's `BAR` in
`.okf/prototypes/decision-quality/scripts/common.py` and its gold labels,
because the gold set was labelled against the old sentence. A later arm on
the new bar is scored against the same gold, and `score.py` warns that the
rule lacks the labelled bar sentence; the measurement ticket that follows
says so. The decision-gaps eval grader 02 (SHA pinning, which its change
enforces with a test) still holds: a test is a check.

It worked when every pinned copy holds the new sentence, no live surface
holds "no code or lint already enforces it", the lead sentence still comes
first, ADR 0071 states the new bar, and the gates pass.

## Problems

- P1: The bar's "no code or lint already enforces it" lets an agent skip a team-level choice that a file merely holds, and it says nothing about which level of choice counts

## Goals

- G1: Agents record every team-level choice no check enforces, at the level of the choice, not its details

## Outcomes

### O1: The new bar sentence replaces the old one on every live surface and in ADR 0071
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/scaffold.py`, `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`, `.claude/rules/okf-bundle.md`, `packages/kmctl/apm/.apm/skills/decision-gaps/SKILL.md`, `packages/kmctl/apm/.apm/skills/decision-gaps/references/judging.md`, `docs/how-to/decide-whether-a-choice-needs-a-decision-record.md`, `packages/kmctl/tests/helpers.py`, `packages/kmctl/tests/test_apm_package.py`, `packages/kmctl/tests/test_init.py`, `packages/kmctl/tests/test_decision_gaps_skill.py`, `.okf/decisions/0071-a-decision-record-is-for-a-choice-that-changes-how-the-team-builds.md`, `.okf/decisions/index.md`, `packages/kmctl/apm/.apm/skills/decision-log-review/SKILL.md`, `docs/reference/commands.md`
- checked by: the same-bar-sentence test finds the new sentence in the rule copies, the block, the judge and the how-to; a test (named no_old_bar_exemption) that joins lines finds 'code or lint' and 'code or a lint' on no live surface; the lead sentence still opens duty 1 and the Decisions section; ADR 0071 states the new bar
- seen by: operator

## Could invalidate this plan

- none
