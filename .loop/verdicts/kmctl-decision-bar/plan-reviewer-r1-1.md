---
type: verdict
title: 'Verdict: kmctl-decision-bar plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of kmctl-decision-bar: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-30T13:11:55+00:00'
slug: kmctl-decision-bar
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach holds. The one listed risk is settled by spike kmctl-decision-bar/1: the lint clause relabels 1 of 30 positives, and the 14 product features it flagged are now part of the bar and of O4. Three gaps need a revised plan. The Correction rule leaves no fix for detail drift, and the audit prompt and docs that keep prescribing Corrections are out of scope (p1). The CI note in O6 depends on a --base mechanism that two sibling tickets add, with no order or mechanism stated (p2). O7's touches miss the record it writes (p3). None of these calls for a rethink.

## Checked

- Spike kmctl-decision-bar/1: README outcome, stdout per-ADR labels, run.json (exit 0). The evidence answers the listed risk.
- `.okf/decisions/`: 58 records `status: stable` and 7 `deprecated`, so O6's "status: stable" test matches the repo.
- scaffold.py:69 holds "Record each choice as a decision"; briefing.py:48 holds the `decisions/ records each choice` line; test_apm_package.py has OLD_RULES body hashes. All the files the plan names exist.
- okf-bundle rule lines 100-110 (the current Correction wording), supersede.py (appends a dated Correction section), action/prompt.md, the docs pages that name Correction sections.
- action/knowledge-ci.sh: the base ref is resolved only for `review due`. `kmctl check` has no --base.
- Sibling plans kmctl-cut-ceremony, kmctl-accept-by-suggestion, kmctl-thin-cli, kmctl-short-decisions and kmctl-mcp-server: their touches overlap this one on the rule copies, scaffold.py, briefing.py, the decision skills, checks.py and knowledge-ci.sh.
- Problems, goals and outcomes against the prose. Every outcome maps to prose and every problem is fixed. O7 is correctly support. Needs are consistent. The exception is O7's touches (p3).

## Findings

- p1: the Correction limit has no answer for detail drift in a stable record. The audit prompt and docs that prescribe Corrections for any drift are not in scope.
- p2: O6 needs a base comparison that sibling tickets add. No mechanism and no order is stated, and cut-ceremony's "checks mode runs only kmctl check" test conflicts with a separate step.
- p3: O7's touches leave out the new decision record, and its number may collide with kmctl-mcp-server's 0064.

## Notes

kmctl-thin-cli removes the `kmctl new decision`, `kmctl mv` and `kmctl decision supersede` verbs in favour of MCP tools. If it lands first, the plan's references to those verbs, and O6's test cases named after them, mean the MCP tools that write the same lines. That is wording, not a risk. Many sibling tickets edit the same rule copies and scaffold.py. Expect merge work, not a broken plan.
