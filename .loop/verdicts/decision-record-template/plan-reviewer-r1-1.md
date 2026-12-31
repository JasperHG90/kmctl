---
type: verdict
title: 'Verdict: decision-record-template plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of decision-record-template: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-04T07:24:39+00:00'
slug: decision-record-template
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach works. The spike settles the one listed risk: existing records do not fail check or strict OKF validation when the decision kind gains a section, because nothing holds a record to the list except accept.unfilled, and that only reads sections a record has. The scope is short, though. kmctl init's first decision and the agent-file duty text that init writes both describe a decision record, and no outcome covers either one (p1). Several docs, an installed rule copy and the length warning's fix message also keep the old shape and caps (p2). Both need a revision, not a rethink.

## Checked

- Spike decision-record-template/1: I read run.json (exit 0, head 8a1aa8ed), stdout (all checks passed, 103 concepts conformant) and the README outcome. The evidence answers the listed risk.
- kinds.py: BODY_CAPS, DECISION_GUIDE, the decision DocumentKind's sections and detail. concepts.py: the skeleton builder walks the sections and DECISION_GUIDE. The skeleton change and O2 sit where O1/O2 say.
- accept.py: unfilled splits only on `#`/`##` headings (`_HEADING = ^#{1,2} `), so `### What becomes easier` content counts as part of Consequences today. O3 needs a parser change for subsections, and O3 touches accept.py, so this is a building detail. The CI agent (action/agent.py) and check_unfilled_decisions both call unfilled, so they follow automatically.
- checks.py: _length_finding already takes a two-cap tuple and names the higher cap, so O4 can mostly be a constant change. The `_CUT` message is part of p2.
- I grepped for the old caps and shape. Hits are in scaffold.py (FIRST_BODY, duty text), test_init.py, test_apm_package.py, test_schema.py, test_check.py, docs/reference/commands.md, docs/how-to/decide-whether-a-choice-needs-a-decision-record.md, the tutorial, and the .claude/hooks/claude okf-bundle copy.
- 2.0 facts: the problems, goals and outcomes match the Intent. O1 and O4 can each ship alone. O2 and O3 lean on O1's template, and O5 waits on O1 and O4, as `needs` says. The only fact mismatch is that G2 claims every surface, while the outcomes' touches miss the ones in p1 and p2.

## Findings

- p1: kmctl init's first decision (FIRST_BODY) and the agent-file duty text in scaffold.py describe the old shape, and no outcome covers them. This contradicts G2 and the Intent's "a new record kmctl writes".
- p2: O5's touches and r6's scope miss docs/reference/commands.md, the how-to, the tutorial, the installed .claude/hooks okf-bundle copy, and the `_CUT` length message, all of which state the old caps or shape.

## Notes

The ticket does not need splitting. The risks are about scope, not approach. Reading the operator's decisions, the template, caps, description caps, untouched existing records and the ADR written after the code change all appear correctly in the Intent and the rows.
