---
type: verdict
title: 'Verdict: decision-recall-under-the-bar plan-reviewer round 3'
description: 'plan-reviewer verdict for round 3 of decision-recall-under-the-bar: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-01T09:00:17+00:00'
slug: decision-recall-under-the-bar
pass: plan-reviewer
round: 3
body_schema: verdict/1
---

## Summary

p4 is settled. The plan's cause now fits the evidence: the after arm already
had the timing text, and what changed from the baseline is that duty 1 led
with a limit instead of an instruction. The fix puts an instruction first
and keeps the bar sentence word for word after it. No new risk could break
the plan, and it does not need splitting.

## Checked

- Ban lists against the new lead and the briefing entry:
  test_apm_package.py:352 bans "record each choice" (lowercased) in every
  okf-bundle copy, the how-to and the block. test_init.py:349-351 bans "Record
  each choice as a decision" and "one record per choice" in the block and
  "record each choice" in init's output. test_briefing.py:74 bans "records
  each choice" and pins the decisions/ line. "When a choice meets this bar,
  write its draft record in the same change, without being asked:" matches
  none of them, and neither does "write a draft decision unasked".
- The bar sentence: DECISION_BAR (helpers.py:26) and the prototype's BAR
  (common.py:31) are unchanged. The lead comes before the bar rather than
  inside it, so `DECISION_BAR in flat` still holds in every copy and score.py
  will not warn that the bar is missing from the context.
- The block (scaffold.py:69): duty 1 opens with the bar and then has "Write one
  when you make such a choice with the `new` tool ...". Rewording that to
  "Write it with the `new` tool ..." after the new lead reads correctly.
- The rule copies (okf-bundle.md:103-110 and both package copies): the
  Decisions section opens with the bar paragraph, so a first line before it
  fits. The later "at the moment it is made, in the same change" sentence
  stays. That overlaps with the lead, but it does not conflict with it.
- "without being asked" does not appear in results/baseline or results/after
  context.md.txt, so after2's r1 grep tells the new context apart.
- Outcomes: O1 (script, P2/G2) and O2 (wording, P1/G1) each ship alone with
  `needs: none`. The touches cover the block, the briefing, the three rule
  copies and the three test files the prose names. r2's `-k draft_unasked`
  names the tests that will be added.

## Findings

- p1 resolved: the bar stays, ADR 0071 stays, and no ban is tripped.
- p2 resolved: the measurement lives in decision-quality-after2.
- p3 resolved: fixes and touches match.
- p4 resolved: the plan names the lead as the cause and changes it. An instruction now comes before the unchanged bar sentence, and the old clause is reworded so the block does not repeat itself.

## Notes

The briefing is at 486/500 tokens. Building will show whether swapping words
in the `new` entry fits. If it does not, test_briefing_token_budget fails
right away, so this needs no spike.
