---
type: verdict
title: 'Verdict: kmctl-decision-quality reviewer round 2'
description: 'reviewer verdict for round 2 of kmctl-decision-quality: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-30T17:50:51+00:00'
slug: kmctl-decision-quality
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

The five round 1 findings are fixed, and the re-signed eval's r6 now holds. What is left are two non-blocking README problems: some counts have no script behind them, and the README does not say why judge agreement is over 36 answers when there are 60 (4) labels. Verdict: fix.

Note: the round 1 verdict on file belongs to another ticket (a scratch-file collision). The dispositions below answer the real round 1 findings f1 to f5 that the briefing listed. The stored f1 and f2 share those ids but describe a different ticket.

## Checked

- Gates: ran `loopctl gate stamp` from the worktree myself: lint, format, tests, integration and eval rows r1 to r5 all pass; "stamp green: ec1ffa88c6c72f766f3f1c1e99c949c7ee749bf6a2795a909eb8292c83fbdb0d".
- Read the whole staged diff against HEAD 798deb38: all seven scripts, the test file, the fake-kmctl fixture, the README, the index entry, log.md, the ack swap and the test_repo_name.py exclusion of prototype `results/` (justified: the raw results quote old commits word for word).
- r1 to r4: read each test the row command selects. The sample tests assert counts, the four ADR units and a byte-for-byte rerun. The drafts tests assert the source and no plain draft. The label tests post every kind, check the `human:` mark, the stored bar and a restart. The run_arm tests assert two equal builds, no `kmctl new`, a revise call carrying the cap finding, and no revise call without findings. The score tests assert every key in stdout and scores.json, the unvalidated marks and the bar warning. Each would fail if its `fails_when` happened.
- r5: `_missing_numbers` now needs the whole number as its own token and reads only the arm's section. The tests cover 4 inside 41, 0.4, 1.4 and $14, and 0.0 inside 0.05. I checked all 29 numbers in baseline/scores.json against the Baseline arm section by hand. The after-arm command is in the README.
- r6 (judgment): gold.json holds 30 (1) answers, 15 (2) sentences (one for each of the 15 yes answers) and 20 (3) ratings, all `human:jasper`. All 60 (4) answers are `delegated:claude-opus/5.5 for human:jasper`. The README's "Who labelled what" and "What is validated" say who labelled (4) and that agreement measures Sonnet against Opus. The last (1) to (3) answer is at 14:21:51Z. baseline/arm.json was written at 15:22 CET (14:22Z) and records.jsonl at 15:40 CET, so the baseline ran after the operator's labels. Holds.
- Plan outcome "rebuilding on the baseline ref reproduces the frozen context byte for byte": I rebuilt it with `run_arm.build_context` at 798deb38 and compared it to results/baseline/context.md.txt. Equal, 10987 bytes.
- f4: `judge_agreement()` reads every arm's matches.jsonl through the key prefix. `test_score_judge_agreement_uses_every_arms_match_labels` would get 0 answers and fail under the old code.
- I checked the README's label-inconsistency list against gold.json and sample.json order. The five product-feature yes answers (11, 12, 14, 15, 16), 14 against 17, 24 against 23, and the four pairs are all correct.

## Findings

- f1 resolved: eval r6 was re-signed to accept a delegated (4). gold.json marks those answers `delegated:claude-opus/5.5 for human:jasper`, and the README (lines 199, 214-233) names the delegate and what agreement then measures.
- f2 resolved: the description and index entry now report the baseline. "Who labelled what" credits (4) to the delegate. Method step 3 says the subject is shown unstripped and why.
- f3 resolved: section-scoped, whole-token matching (test file lines 772-828), with tests for small numbers.
- f4 resolved: score.py `judge_agreement()` counts every arm's labels, and a test covers it.
- f5 resolved: the note under the table says the samples are correlated and the true intervals are wider.
- f6 open, non-blocking: the README's hand counts have no script in the folder. These are "6 of 30 changes (11, 12, 14, 15, 16 and 24)", "8 more changes", the 8 no-record and 12 gold-sentence (4) items, and "4 from the spike's rewrites, 14 from the hidden ADRs and 8 from judge claims". `.claude/rules/docs-layout.md` (prototypes-hold-their-scripts) says every count in a prototype README comes from a script in the folder. The numbers are correct today (I checked them), so the fix is to have score.py or a small script print them.
- f7 open, non-blocking: match.py sends field questions only when there is a gold sentence. So the 24 delegated "no" answers on the 8 no-record items are never compared, and agreement is over 36 answers, not the 60 the plan's 85% bar names. The README gives both numbers (36 at line 199, 60 at line 226) but never says why they differ. Add one sentence. Method step 4(4)'s "next to the operator's sentence" should also say that 8 of the 20 items had none.

## Notes

The judge-agreement result (0.72, unvalidated) is reported honestly, and the Decision match rate is correctly kept out of arm comparison.
