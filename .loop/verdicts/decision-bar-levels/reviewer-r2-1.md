---
type: verdict
title: 'Verdict: decision-bar-levels reviewer round 2'
description: 'reviewer verdict for round 2 of decision-bar-levels: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-01T12:21:15+00:00'
slug: decision-bar-levels
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

Both findings sent back are fixed, and the note on `OLD_BAR_FROZEN` was acted on without loosening the test. Nothing else in the change moved: the same 14 staged files, and the prototypes, gold set and frozen prototype test are still untouched. Pass.

## Checked

- f1: ADR 0071's Context now reads "A first bar exempted any choice that code already enforced. After the epic's rules, that bar among them, bar recall ... fell from 0.96 to 0.64 for reasons not yet known; one untested reading is that a writer takes a file that only holds a choice for that code." That matches `.okf/prototypes/decision-quality/README.md`. The README says the baseline rule predates the bar (line 106), gives recall 0.96 for the baseline and 0.64 for after2 (line 341), and names how the writer reads "no code or lint already enforces it" only as an untested lever (lines 372-375, 397). The third Consequences bullet now says "rescored under the first bar (the judge was not rerun)". Its numbers, 14 of 15 and 10/28 (36%), match `.okf/prototypes/decision-gaps/README.md` lines 4 and 151.
- f2: the `helpers.py` comment now lists the decision-gaps judge among the surfaces that state the bar word for word. It also says the gold set was labelled against the first bar, which `common.py` keeps. `git diff --cached --stat -- .okf/prototypes tests` is empty, so `common.py` is unchanged.
- Note: `OLD_BAR_FROZEN` now holds only `tests/test_decision_quality_prototype.py`, so `test_apm_package.py` is scanned too. Its docstring spells `"code or (a) lint"`, and the regex `code\s+or\s+(a\s+)?lint` does not match the `(a)` form. The test passes, so the file is checked and clean.
- Scope: `git diff --cached --stat` against main lists the same 14 files as in round 1.
- `uv run pytest -q packages/kmctl/tests/test_apm_package.py -k 'bar'`: 3 passed, 125 deselected. `uv run kmctl check`: all checks passed.
- `loopctl gate stamp` from the worktree: lint, format, tests, integration, eval-row r1 and eval-row r2 all pass; "stamp green: 30a3614b3bf2b400ee50fd7db87575587a545a8a8379c29119834d9526d54da8".

## Findings

- f1: resolved. The ADR 0071 Context and Consequences now hedge the cause and label the rescoring as done under the first bar, in line with both prototype READMEs.
- f2: resolved. The `helpers.py` comment names the decision-gaps judge and says the gold was labelled against the first bar, kept in `common.py`.
