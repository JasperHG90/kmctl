---
type: verdict
title: 'Verdict: superseded-records-stand-out plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of superseded-records-stand-out: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-07T11:22:25+00:00'
slug: superseded-records-stand-out
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach holds. Spike 1 shows that adding a top line and a description prefix to accepted or deprecated records trips no rewrite, length or validation check. Spike 2 shows that a `## Superseded` section breaks no reader of the index and can be written the same way on every run. Three things need fixing before building. The briefing rule has almost no token budget left (p1). The signed eval asks for an index-order check that the plan never describes, and that check would fail users' CI on upgrade (p2). The touches lists leave out the 25 records that check --fix rewrites (p3).

## Checked

- R1 against spike 1: I read the README, stdout and run.json. The 0001 control was `status: stable` at the fork, so the test also covers what supersede writes. `check --base`, `check` and strict validation added no new output, and no CI skip exists that could misjudge the change. I read check_rewrites (checks.py:964): only lines changed or removed in records that were stable at the fork are reported, and inserted lines and front matter are left out, as the plan says.
- R2 against spike 2: I read its outcome and stdout. The prototype section_index gives the same bytes on a second run, okf_mcp skips index.md, and the validator accepts the sectioned index. It settles the risk.
- _SUPERSEDED (checks.py:143) and _concept_entry: the index marker uses the last match, so a top line does not change which ADR it names, provided the top line's format matches or is added to the regex. O1's check covers this.
- All 25 deprecated records use a one-line quoted `description:`, so r6's grep works on them.
- Briefing budget: I ran the worst-case briefing from test_briefing's helpers. It measures 476 estimated tokens against a limit of under 500 (p1).
- _check_index (checks.py:272) does not check order, which r4 assumes it will (p2).
- The 2.0 facts. Problems, goals and needs mostly match the prose. O3 needing O2 is justified because they share the check --fix pass. The touches lists do not match the prose (p3).

## Findings

- p1: O7 has about 23 tokens of headroom in the worst-case briefing. The plan does not say how the rule fits, and raising the budget would touch invariant I3.
- p2: Eval row r4 requires `kmctl check` to fail on a misplaced index entry. The plan never describes that check, and it would break users' CI after they upgrade until they run --fix. Either plan it, including what users see, or drop it from the eval.
- p3: O2's and O3's touches leave out the 24 or 25 deprecated records that check --fix rewrites in this repository.

## Notes

- Row r6's command checks the description prefix but not the top line, even though its behaviour text names both. This weakens the eval but does not break the plan.
- With O3 in place, each index entry under `## Superseded` reads "Superseded by ADR N. ... (superseded by ADR N)", which says it twice. This is cosmetic and can be settled while building.
- O7 says it fixes P2. The rule acts on the status field rather than the card text, which is a fair reading, so I did not raise it.
