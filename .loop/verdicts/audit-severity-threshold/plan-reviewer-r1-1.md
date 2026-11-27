---
type: verdict
title: 'Verdict: audit-severity-threshold plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of audit-severity-threshold: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-27T15:04:04+00:00'
slug: audit-severity-threshold
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach holds. The cause in the plan matches the code: `--min-severity`
defaults to high in agent.py, action.yml and this repository's workflow, and
the run's report has 1 medium and 2 low findings. Spike 1 settles the noise
risk. Two things must change before building: some docs still state the old
default and rubric but are not in scope, and r5 only passes if the work is
done on 2026-11-27.

## Checked

- Spike 1: stdout gives 6/3/1/3 findings at low against 1/0/0/0 at high over
  4 runs, exit 0, which answers risk 1. The counts use the old rubric, but
  raising severities does not change how many findings sit at or above low.
- Code: `action/agent.py:956-959` (default high, help says "Default: high"),
  the rubric at `action/agent.py:89-91`, `action.yml:83-89`, and
  `.github/workflows/knowledge-audit.yml:95` (`--min-severity high`).
  `packages/kmctl/tests/test_action.py:383` asserts the default is high.
  The r2 test is in touches, so that line changes with it. No test in
  `tests/test_agent.py` depends on the publish default.
- The report's three findings match O3's three pages.
- Eval rows: r1 and r4 name tests that do not exist yet, which is expected.
  r2 and r3 name existing tests that must change. I traced r5 and r6 against
  the current files.
- I grepped docs/ and .okf/ for the default and the rubric. ADR 0017:116
  is an old Correction about the issue-era publish, so it is history and
  not in scope.
- The starter template uses `JasperHG90/kmctl@{{ kmctl_ref }}` with no
  min_severity, so it gets the new default once a release ships and the ref
  is bumped.

## Findings

- p1: the how-to (lines 329-330 and 359), `.okf/architecture/overview.md:390`
  and the tutorial's severity paragraph (lines 203-205) will contradict the
  new default and rubric. Add them to O1's and O2's touches, and add an eval
  row that checks no page still says the default is high.
- p2: r5 depends on the date and checks only part of what it describes.
  Read the last Correction section instead of counting 2026-11-27 headings,
  and grep for AUDITS and action/prompts/ too.

## Notes

r6's `! grep -q 'Three pages$'` breaks if the paragraph is rewrapped, but the
positive 'folder source' check carries the row. The 4-run sample is small,
and the plan already keeps min_severity as an input a repository can raise.
