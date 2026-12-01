---
type: verdict
title: 'Verdict: kmctl-decision-bar reviewer round 1'
description: 'reviewer verdict for round 1 of kmctl-decision-bar: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-30T19:07:19+00:00'
slug: kmctl-decision-bar
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks. The bar sentence is word for word in all
three okf-bundle copies, the init block, the how-to and judging.md. The
Correction rule and the no-rewrite rule agree across the rules, the audit
prompt, the three docs pages, the schema and decision-log-review.
`check_rewrites` warns once per stable record, never fails without `--strict`,
and stays silent for the four allowed cases. The relabelled prototype numbers
come from score.py and match the README. No accepted record was rewritten. The
three findings are all non-blocking: a paid rerun the plan asked for and the
builder disclosed, one stale fact left in ADR 0011, and a wrong word in the
new ADR.

## Checked

- Gates: `loopctl gate stamp` from the worktree ended
  `stamp green: 5e218562c96bc3854ee226b8ec9bf388751140a4664d21161f91cdf8f455ce40`;
  every gate and eval rows r1, r2, r3, r5 and r6 reported pass.
- I also ran each row's command by hand and all passed. r1 selects
  test_okf_bundle_rules_state_the_decision_bar, which checks DECISION_BAR in
  each copy and the OLD_RULES hash, and the sync check exits 0. r2 selects 16
  tests: the Correction rule in every copy, the drift fix in the prompt and the
  three docs pages (which also check the old wording is gone), the schema
  description and test_supersede. r3 selects the init block test (bar present,
  old duty, next step and first-decision wording gone), the briefing routing
  test, the token budget and rules-not-in-files tests. r5: the same-sentence
  test covers both rule copies, the repo rule, BLOCK and the how-to, and
  `kmctl check` reports nothing. r6: the warning at the changed line names the
  Correction form, one line per stale fact, a superseding record and the
  supersede verb, and the exit is 0. It is silent for an appended Correction,
  `kmctl mv`, supersede and a draft. The action script test passes with the
  warning shown.
- r4 (judgment): met. judging.md quotes the bar and lists product features and
  lint-enforced choices under not a decision. labels.json adds `under_bar`
  with the 15 SHAs (14 features and ADR 0033) and leaves the original labels
  alone. I ran `score.py results` myself: it gives bar recall 14/15 (Wilson
  70% to 99%), missed ADR 0031, 11 claims on relabelled positives, precision
  10/28 (36%) and do not build, matching the README table.
  test_readme_reports_the_numbers_under_the_decision_bar ties the README to
  that output. The judge was not rerun with the bar; the row does not ask for
  that (see f1).
- r7 (judgment): met. ADR 0071 is a draft. It states the bar, names the
  rejected alternative (recording each choice) and a second one (editing a
  record to fit a PR), and links ADR 0011. `kmctl check` and the strict OKF
  gate pass. Renumbering from 0070 to 0071 is fine: index.md and the
  references agree.
- check_rewrites code: it compares the working tree with `git merge-base HEAD
  BASE`, so a PR merge checkout in CI compares the PR's own changes. The
  front-matter offset gives the right line number (the test pins it). The
  clamp on a trailing delete is safe. A renamed or removed record is skipped.
  An invalid base is already rejected by base_records before this runs.
  Running `kmctl check --base main` on this repo reports nothing.
- Consistency: I searched the tree for the old phrasings ("record each
  choice", "one record per choice", "never edited in its body", "a correction
  is an appended"). Outside .loop and old ADRs, none is left except ADR 0011
  (f2). The commands reference, `--base` help, checks.py docstring,
  architecture overview, kmctl README and get-started tutorial all match the
  new behaviour.
- Builder's points: (1) agreed. (2) judged under r4 and f1. (3) the skill
  test now needs the bar quote and the new not-a-decision line, which is
  reasonable since judging.md dropped "promises to users about stability" on
  purpose. (4) confirmed in code and the mv test; `--strict` failing on it
  matches every other warning, and the docs say so. (5) confirmed.

## Findings

- f1: O4's plan check asked for a skill-creator rerun of the decision-gaps
  evals. The builder skipped it because each run costs money, and disclosed
  that in results.md and the prototype README. Row r4 holds without it. This
  is left open, non-blocking, so the operator can decide whether to pay for
  the rerun and for judge.py with the bar.
- f2: ADR 0011 lines 56 and 62 now describe a block duty and a next step that
  no longer exist. Per the new rule, append a one-line dated Correction
  naming ADR 0071. Non-blocking: a plain fix.
- f3: ADR 0071's last Consequence says the judge was "rerun on its old
  answers"; it was rescored, not rerun. Also state the 36% precision and the
  do-not-build result. Non-blocking.

## Notes

The sibling ticket kmctl-briefing-ci-explainer also edits briefing.py. The
two changes need merging, which this round does not judge.
