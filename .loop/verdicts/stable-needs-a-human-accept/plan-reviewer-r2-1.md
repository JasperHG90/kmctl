---
type: verdict
title: 'Verdict: stable-needs-a-human-accept plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of stable-needs-a-human-accept: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-04T14:53:51+00:00'
slug: stable-needs-a-human-accept
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

All three round 1 findings are resolved, and the revision adds no risk that could break the plan. P4 and O7 match the prose. O1 is now a behaviour. O8 covers the pages that were missing from the touches.

## Checked

- O7 against the code. `kmctl init` writes ADR 0001 through `new_concept` without a `draft` argument (`scaffold.py:498`). So a draft default in `new_concept` reaches init by itself, and a draft default only in the MCP tool needs init to pass `draft` too. O7 touches both concepts.py and scaffold.py, so either way works.
- `packages/kmctl/tests/test_new_concept.py` and `docs/tutorials/get-started-with-kmctl.md` exist.
- r6 now asks the new ADR to name the hand-written human entry under Risks we accept.
- The needs: O8 waits on O1 and O7, whose behaviour it describes.

## Findings

- p1: resolved by P4, O7 and eval row r8.
- p2: resolved, because O1 is now `kind: behaviour`, seen by the operator.
- p3: resolved by O8.

## Notes

These are build details, not findings. Flipping the default must not reach kinds other than decision. `new_concept` refuses `draft` for any other kind (concepts.py:317). The MCP `new` tool refuses `draft=true` for a doc (mcp_server.py:229-236). So a plain `draft=True` default would refuse every doc and non-decision concept. The default has to apply to decisions only, for example a None that means draft for a decision. r7's full test suite will catch it if not.

Repos that run `kmctl init` will now have their first pull request fail when it is ready for review, until the author accepts ADR 0001. That is the intended effect, and the suggest job posts the suggestion for it.
