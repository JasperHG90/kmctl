---
type: verdict
title: 'Verdict: decision-bar-levels plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of decision-bar-levels: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-01T11:40:28+00:00'
slug: decision-bar-levels
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach is sound: replace one pinned sentence, keep the frozen prototype bar, edit draft ADR 0071 in place. But the plan's map of where the old bar lives is incomplete. Two live surfaces that state it are missing from the touches (p1). Three touched files restate the old "code or lint" exemption outside the pinned sentence (p2). The plan's own checks would pass with all of these still in place, and the judge's "not a decision" answer would keep the reading that P1 sets out to remove. Revise the touches and the outcome, then review again.

## Checked

- Ran `grep -rn 'no code or lint already enforces it'`, then flattened every tracked file outside .loop/ and searched it for the clause and for "code or (a) lint", which catches the wrapped copies a line grep misses. The hits outside the plan's touches: decision-log-review/SKILL.md, docs/reference/commands.md, the ADR 0071 description and the generated decisions index. Prototypes and proposals are exempt by r2.
- DECISION_BAR users: test_apm_package.py (three tests plus the OLD_RULES okf-bundle body hash, which must be re-pinned; that file is touched) and test_init.py, both touched. test_decision_gaps_skill.py pins the judging.md clause as a needle and is touched.
- decision-gaps eval graders: none contradicts the new bar. Grader 02 (SHA pins) is exempt because a test enforces them, which is still a check. Grader 01 (MIT licence, which a LICENSE file holds) wants it listed as missing, which the new bar now says outright. Grader 08 (product features) agrees with "a product feature is not a decision".
- ADR 0071 is `status: draft`. The okf-bundle rule protects only accepted records from rewriting, so editing it in place is allowed.
- Frozen prototype BAR: common.py, gold.json and tests/test_decision_quality_prototype.py:284 pin the old sentence, and r2 excludes them. score.py:297-299 warns on stderr when an arm's rule lacks the labelled bar sentence, as the plan says. Keeping them is sound.
- Briefing: briefing.py says only "a draft decision unasked when a choice meets the bar". It does not carry the bar text, so the 500-token budget is not touched.
- Sentence length: the CLAUDE.md block and the rules have no word or length cap that applies to it. The cap in test_briefing.py applies to the briefing line, not to the bar.

## Findings

- p1: decision-log-review SKILL.md step 6 and commands.md:69 state the old bar, are not in the touches, and r2's grep misses both.
- p2: judging.md's "not a decision" bullet, how-to step 3 and ADR 0071's description keep the "code or lint" exemption outside the pinned sentence. The plan's checks cannot see them, and the judging.md bullet keeps P1 alive in the judge.

## Notes

The new sentence drops "only" ("is written when") and "or a detail of one" after "product feature". judging.md's "not a decision" bullet still lists feature details, which fits. Both changes come from the operator's wording and are not findings.
