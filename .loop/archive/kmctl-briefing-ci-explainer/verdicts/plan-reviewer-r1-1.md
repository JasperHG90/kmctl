---
type: verdict
title: 'Verdict: kmctl-briefing-ci-explainer plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of kmctl-briefing-ci-explainer: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-30T13:23:24+00:00'
slug: kmctl-briefing-ci-explainer
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach works and the scope is right. `briefing.py` computes the due count in one place (`State.due` from `review_due`, line 208, printed at line 259), and `action/knowledge-ci.sh` holds the two review due sections as separate blocks after `kmctl check`, so both cuts are local. The dependencies on `kmctl-cut-ceremony` and `kmctl-drop-summary-ack` are real: the explainer describes the flow they leave, and both edit the same lines of `knowledge-ci.sh` and `briefing.py`. One premise finding: help and hook text that describe the briefing's due count are outside the touches.

## Checked

Read the plan, the empty eval, proposal item 3, `briefing.py`, `knowledge-ci.sh`, `action.yml` (description and `mode` input text both name review due), the starter workflow comment, and ran `kmctl briefing` here (state line `12 concepts due for review (kmctl review due); 0 live handoffs; summary behind ...`). Grepped `what is due`, `due for review` and `review due` across docs, rules, skills, hooks and source. Checked the siblings' plans for the shared files: `kmctl-thin-cli` defers its CI change to this ticket and depends on it; `kmctl-okf-indexes` and `kmctl-accept-by-suggestion` add `--base` to the same `kmctl check` line; `kmctl-drop-summary-ack` removes the summary's "the briefing and kmctl review due say so" sentence.

## Findings

- p1: `kmctl briefing`'s help (`__init__.py:809`), the hook description in `plugin.py:126` and `hooks.json:9`, and `briefing.py`'s module docstring all say the briefing shows "what is due". `briefing.py` is in O1, but the help, the hook text and the hook file are in no outcome. Add them to O1 or O4 (`plugin.py` and `hooks.json` must agree, since `plugin patch` writes the one into the other's place).

## Notes

`kmctl-thin-cli` makes `review due` MCP-only, against proposal item 3 ("stays in the CLI"). After it lands, this explainer's "kmctl review due on demand" step and its test that every verb named appears in `kmctl --help` would fail, and `kmctl-thin-cli` does not list the explainer in its touches. That is the sibling's to fix, not this plan's. `action.yml`'s `mode` input text (line 34) also names review due; it is in O2's touched file, so building will find it.
