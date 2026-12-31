---
type: verdict
title: 'Verdict: decision-bar-levels plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of decision-bar-levels: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-01T11:42:28+00:00'
slug: decision-bar-levels
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

Both round 1 findings are settled, and nothing else could break the plan. The touches now cover every live surface that states or paraphrases the old exemption. The new no_old_bar_exemption test joins lines and looks for both phrasings, so it catches the wrapped copies the old grep missed. No accepted decision record other than draft 0071 says "code or lint", so the test needs no exemption for one.

## Checked

- Joined the lines of every tracked .md and .py file under packages/, docs/, .claude/, .okf/decisions/ and tests/, then searched them, ignoring case, for "code or lint" and "code or a lint". The hits are the okf-bundle rule copies (three), scaffold.py, the decision-gaps SKILL.md and judging.md (both the bar and the "not a decision" bullet), decision-log-review SKILL.md, the how-to (the bar and step 3), commands.md, ADR 0071 (description and Decision), .okf/decisions/index.md, test_decision_gaps_skill.py's needle, and the frozen tests/test_decision_quality_prototype.py. Every one is in O1's touches or is the named exemption.
- In .okf/decisions/, only 0071 (status draft) and the generated index match. No accepted record trips the test, so no exemption or scoping is needed.
- The 2.0 facts match the prose: one behaviour outcome, fixes P1, needs none, and the touches list every file the prose names.
- Round 1 checks still hold: the decision-gaps graders agree with the new bar, editing draft 0071 in place is allowed, the frozen prototype BAR and score.py's warning are sound, the briefing does not carry the bar text, and no cap applies to the sentence.

## Findings

- p1: resolved. Both missing surfaces are in the touches.
- p2: resolved. Every restatement changes, and the r2 test catches both phrasings across line breaks.

## Notes

This is a build detail, not a finding. The new test lives in test_apm_package.py under packages/ and holds the strings it searches for, so it will match itself unless it skips its own file or builds the strings from parts. It will fail on its first run, which makes the problem plain.
