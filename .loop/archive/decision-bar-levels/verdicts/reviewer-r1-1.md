---
type: verdict
title: 'Verdict: decision-bar-levels reviewer round 1'
description: 'reviewer verdict for round 1 of decision-bar-levels: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-01T12:08:18+00:00'
slug: decision-bar-levels
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The new bar sentence replaces the old one, word for word, on every live surface the plan names. The lead sentence still opens duty 1 and the Decisions section. No tracked file outside `.loop/`, the prototypes, the proposal and the frozen prototype test still holds "code or (a) lint". Tests got stronger, not weaker. The `OLD_RULES` repin covers only the changed Decisions paragraph. Two docs fixes remain, neither blocking: ADR 0071's new Context sentence says more about cause than the measurement supports (f1), and a test-helper comment now says something false about the gold set (f2).

## Checked

- Read the full staged diff (14 files) against main, plus ADR 0071 in full, the judging reference around the change, the decision-gaps grader 03, and `.okf/prototypes/decision-quality/README.md`.
- r1: ran the row command from the worktree. It gave 37 passed, the Antigravity sync check passed, and the `we use prek` grep matched (exit 0). `test_same_bar_sentence...` now also reads the decision-gaps SKILL.md and judging.md and asserts `DECISION_BAR` in each flattened text. `test_init.py:361` asserts `1. {DECISION_LEAD} {DECISION_BAR} Write it with` in the block. `test_okf_bundle_decisions_section_writes_the_draft_unasked` asserts the lead comes first, then the bar, in every rule copy. So the row's fails_when is asserted.
- r2: ran the row command; 1 passed. The test joins whitespace and then searches `code\s+or\s+(a\s+)?lint`, so the old wrapped copies on main would match it. I ran the same regex on every tracked file. The only hits outside `.loop/` are the prototypes, `.okf/proposals/kmctl-structure-only.md` and `tests/test_decision_quality_prototype.py`, all out of scope by the row.
- r3 (judgment): ADR 0071 states the new bar. Its Decision says a check (a test or a lint that fails when someone breaks it) exempts a choice, a file that holds it does not, and it records the level of a choice ("we use prek", not "we add a pytest hook to prek"). The record is still `status: draft`, with the Context, Decision and Consequences shape. Its description is 23 words by my count (cap 25) and the index line matches it. Its Context sentence gives the numbers correctly (0.96 baseline, 0.64 after2), but see f1.
- Untouched: `git diff main --stat` over `.okf/prototypes`, `tests/` and the decision-gaps evals is empty, so `BAR` in common.py, gold.json and `tests/test_decision_quality_prototype.py` are unchanged.
- Hash repin: in the rule body diff, only the bar paragraph changed. `test_okf_bundle...` recomputes sha256 of the shipped body and checks it against the pin, and it passes.
- No test weakened. The decision-gaps test traded a fragment of the old bar for the whole `DECISION_BAR` plus the new not-a-decision clause. The same-bar test gained two files. Nothing was removed.
- Builder's risk note on grader 03 (CI collector job): the new "a detail inside a choice already recorded" clause only fires when a record exists. No ADR records the per-package CI split (I grepped `.okf/decisions` for per-package, collector and required checks; ADR 0045 is about APM packages and versions, not CI jobs). The decision-gaps sample also labels `c92c6e0d` ci-per-package as a gap. The "missing" list still names "which checks are required and how CI jobs are split", and the existing line "A change that extends a practice is still missing when no record covers the practice itself" points the judge the right way. The wording is sound, and neither the grader nor the clause needs to change. I did not rerun the LLM eval.
- Gates: reran `loopctl gate stamp` from the worktree: lint, format, tests, integration, eval-row r1 and eval-row r2 all pass; "stamp green: 52c301ba5f89a4b74ade1cbf6e747197a3c371256131c97254b8250ecff2b498". `uv run kmctl check` in the worktree: "all checks passed" (r3's check part).

## Findings

- f1 (docs, not blocking): ADR 0071 Context line 26 on. "A first bar exempted any choice that code already enforced; under it, bar recall ... fell from 0.96 to 0.64" reads as the bar causing the fall. The README says the baseline rules predate the bar, the after arm "measures the epic's whole writing context at that ref, not the bar and the shape alone", and "The cause is not known". It lists the reading of "no code or lint" only as an untested lever. Suggested fix: "After the epic's rules, the first bar among them, bar recall ... fell from 0.96 to 0.64, for reasons not yet known, and a writer can read a config or workflow file that only holds a choice as code that enforces it." Also mark the third Consequences bullet as scored under the first bar.
- f2 (docs, not blocking): the comment on `DECISION_BAR` in `packages/kmctl/tests/helpers.py` says the gold set was labelled against this sentence. It was labelled against the old one, which the prototype's `common.py` keeps. Say so, and add the decision-gaps judge to the list of surfaces that state it.

## Notes

- `OLD_BAR_FROZEN` excludes `test_apm_package.py` itself "because it spells the pattern". The regex source and the docstring's "code or (a) lint" don't match the regex, so the exclusion isn't needed, and it leaves that one file unchecked. This is harmless today.
