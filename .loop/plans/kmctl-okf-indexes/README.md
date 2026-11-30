---
type: plan
title: 'Plan: kmctl-okf-indexes'
description: kmctl check --fix writes each .okf/ section index from its files, and a decision-number clash names the exact kmctl mv that renumbers the branch's record, so two branches that add knowledge merge without hand work.
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T13:12:20+00:00'
slug: kmctl-okf-indexes
epic: kmctl-structure-only
depends_on: []
priority: null
schema_version: '2.0'
---

# kmctl-okf-indexes

Relayed from: none

## Intent

Two merge chores go, so two branches that both add knowledge merge without
hand work. First, `kmctl check --fix` writes each `.okf/` section `index.md`
(such as `.okf/decisions/index.md`) from the files in its folder, one entry
per concept in the form `kmctl new` writes (title and description from front
matter), as it already writes the `docs/` folder indexes (ADR 0022). An index
conflict, or the union merge's leftovers, is fixed by running it again.
A superseded decision's entry keeps " (superseded by ADR N)": the generator
reads N from the body line `kmctl decision supersede` writes ("Superseded by
[ADR N](...)"), on a record with `status: deprecated`. All 7 deprecated
records on main carry that line, so all 7 markers survive. The 7 hand-written
"(amended: ...)" notes in today's index are dropped; the facts they hold live
in the records themselves (the operator agreed to this). `kmctl decision
supersede` writes the index through the same generator, so its entry and the
one `check --fix` writes never differ.
Second, `kmctl check --base REF` reports a branch's new decision whose number
REF already gives to another file, and the same-number finding after a merge
names the exact `kmctl mv OLD NEW` that moves the branch's record to the next
number free on both sides (the `mv` verb exists until `kmctl-thin-cli` lands;
that ticket depends on this one and changes the message to name the `mv`
MCP tool); the CI action passes `--base origin/$GITHUB_BASE_REF`
on a pull request. The okf-bundle rule, the reference page, the manifesto and
the overview say so. No decision record: both are enforced by code, and
neither changes a recorded choice (ADR 0022 and ADR 0051 stay).

Split from `kmctl-cut-ceremony` on 2026-11-30. It needs no other ticket's
code. Shared files, with no dependency for that:
`packages/kmctl/src/kmctl/checks.py` and `action/knowledge-ci.sh` are also
edited by `kmctl-accept-by-suggestion`, whose O1 adds the same `--base`
option to `kmctl check` (for `--no-drafts`) and passes the same
`--base origin/$GITHUB_BASE_REF`; whichever lands second reuses the option
the first adds. The okf-bundle rule copies and `docs/reference/commands.md`
are edited by the other pieces of the epic, each for its own lines.

Measured on origin/main (2026-11-30): 9 of the 33 merges that touched
`.okf/` left `.okf/decisions/index.md` different from every parent (resolved
by hand or by the union merge), all of them merges of main into a branch.
24 commits mention renumber or conflict; 2 renumbered a decision because main
took its number (a8633937, 0052 to 0053; b4a96a73, to 0034), and 53f8052a
added today's same-number check, which says only "the next free number, with
kmctl mv" and says nothing before main is merged in.

Outcome that shows it worked: an `.okf/decisions/index.md` holding git
conflict markers is fixed by one `kmctl check --fix`, and a second run
changes nothing, and a superseded record's entry still ends in
"(superseded by ADR N)"; and on a branch whose new decision takes a number main
already used, `kmctl check --base origin/main` prints the exact
`kmctl mv OLD NEW` that fixes it.

## Problems

- P1: `kmctl check --fix` writes only the docs/ folder indexes, so a conflict in an `.okf/` section `index.md` is resolved by hand (9 merges on origin/main)
- P2: When a branch's new decision takes a number main already used, `kmctl check` names no exact command to renumber the branch's record, and before main is merged in it says nothing
- P4: A front-matter-only rebuild of `.okf/decisions/index.md` would erase the "(superseded by ADR N)" marker that `kmctl decision supersede` writes only into the index, and pre-commit runs `kmctl check --fix` on every commit
- P3: The okf-bundle rule, the reference page, the manifesto and the overview say `--fix` leaves `.okf/` alone and the clash fix is only "the next free number"

## Goals

- G1: Two branches that both add knowledge merge without hand work: indexes rebuild from the files, and a number clash names its fix
- G2: The rule and docs say what `--fix` and the clash check now do

## Outcomes

### O1: `kmctl check --fix` writes the `.okf/` section indexes from their files
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/src/kmctl/concepts.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/tests/test_check.py`, `kmctl check --fix`
- checked by: tests that `kmctl check --fix` rewrites a section `index.md` with one entry per concept in the form `kmctl new` writes (title and description from front matter), that an index with git conflict markers is fixed by one run, that a second run changes nothing, and that `kmctl check` without `--fix` still fails on an index that disagrees with its folder
- seen by: operator

### O4: A superseded decision's index entry keeps its "(superseded by ADR N)" marker through `check --fix`
- kind: support
- goal: G1
- fixes: P4
- needs: O1
- touches: `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/src/kmctl/supersede.py`, `packages/kmctl/tests/test_check.py`, `packages/kmctl/tests/test_supersede.py`, `kmctl decision supersede`
- checked by: tests that the generated entry for a record with `status: deprecated` and a "Superseded by [ADR N](...)" body line ends in " (superseded by ADR N)", that one without the line gets no marker, and that `kmctl decision supersede` then `kmctl check --fix` leaves the index unchanged with the marker in place
- seen by: operator

### O2: `kmctl check` names the `kmctl mv` that renumbers a branch's clashing decision
- kind: behaviour
- goal: G1
- fixes: P2
- needs: none
- touches: `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/src/kmctl/__init__.py`, `action/knowledge-ci.sh`, `packages/kmctl/tests/test_check.py`, `packages/kmctl/tests/test_action.py`, `kmctl check --base`
- checked by: tests that `kmctl check --base REF` reports a decision whose number REF gives to another file and prints the exact `kmctl mv OLD NEW` that moves the branch's record to the next number free on both sides; that the same-number finding after a merge names that command for the record the base lacks; and that the CI action passes `--base origin/$GITHUB_BASE_REF` on a pull request
- seen by: operator

### O3: The okf-bundle rule, reference page, manifesto and overview describe the index writes and the clash fix
- kind: support
- goal: G2
- fixes: P3
- needs: O1, O2
- touches: `.claude/rules/okf-bundle.md`, `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`, `docs/reference/commands.md`, `.okf/manifesto.md`, `.okf/architecture/overview.md`
- checked by: the constraint `okf-indexes-track-their-directory` in the Claude Code and Antigravity copies says `kmctl check --fix` writes the section indexes; the `kmctl check` reference documents `--base` and says `--fix` writes the `.okf/` section indexes; the manifesto's `kmctl check --fix` clause and the overview's `check --fix` edge name them, and every id in the overview's Depicts section resolves (checked by hand per `.claude/rules/diagrams-stay-current.md`); `tests/test_rules.py` and `packages/kmctl/tests/test_docs.py` pass; `kmctl check` passes
- seen by: operator

## Could invalidate this plan

- none
