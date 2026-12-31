---
type: verdict
title: 'Verdict: decision-record-template plan-reviewer round 3'
description: 'plan-reviewer verdict for round 3 of decision-record-template: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-04T08:11:11+00:00'
slug: decision-record-template
pass: plan-reviewer
round: 3
body_schema: verdict/1
---

## Summary

The revised plan holds. Spike decision-record-template/3 settles the new risk: a `related` front matter list passes strict OKF validation, kmctl check, okf's MCP parser and kmaudit's tests. The plan names the one cost it shows, which is that okf's graph does not draw `related` as edges. The code O7 rests on exists and works as the plan assumes. Both round-1 findings stay resolved, and the Related work callout is gone from the Intent, the outcomes and r1/r3.

## Checked

- Spike 3: I read the README outcome, run.json (exit 0, head 8a1aa8ed, worktree, both scripts copied under files/), stdout and stderr. stdout shows ADR 0082 carrying a two-entry `related` list, "conformant — no issues", "all checks passed", okf_mcp returning the list, and kmaudit "302 passed". The evidence answers the risk as the plan states it. kmctl check passing before `related` is in ALLOWED_FIELDS fits the code: okf.field raises only when kmctl itself reads a key it does not allow, and ALLOWED_FIELDS does not reject keys in a record.
- I4: okf.py ALLOWED_FIELDS and okf.field's KeyError, plus test_okf_fields.py, which enforces the written keys. Adding `related` to ALLOWED_FIELDS with an ADR naming it is the route I4 prescribes, and r7 checks the ADR names it.
- mv.py: `_rewrite` rewrites body links only, on prose lines, so front matter needs its own pass. `_checked` already does that for the `checked` extension field, so O7's mv change follows an existing pattern rather than a new design. fix_decision_numbers renumbers through the same move path, so a renumbered decision's `related` entries come along once mv handles them.
- 2.0 facts: P6 is one cause and maps to O7. O7 can ship as a behaviour, needs O1 for the skeleton that writes `related: []`, and its touches cover okf.py, kinds.py, concepts.py, checks.py and mv.py as the Intent says. r10 checks it.

## Findings

- p1: resolved in round 2 and still resolved. O6, P5 and r9 cover init's FIRST_BODY and the duty text.
- p2: resolved in round 2 and still resolved. O5's touches and r6 name every surface that still states the old caps or shape.

## Notes

These do not break the plan, so they are not findings:

- `.okf/manifesto.md` I4 says the ADR-named extension fields are "one: `checked`". Once `related` lands, that sentence is wrong. The builder should update I4 in the same change as the superseding ADR. The manifesto is in no outcome's touches.
- r10 runs test_schema.py and O7's check names the new tool writing `related: []`, but O7's touches leave out test_schema.py and test_new_concept.py. The builder will touch both anyway.
- Spike 3 tested a filled list. The `related: []` the new tool writes is an empty YAML list of the same key, so it raises no new question.
