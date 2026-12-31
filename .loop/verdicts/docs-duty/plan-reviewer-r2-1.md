---
type: verdict
title: 'Verdict: docs-duty plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of docs-duty: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-06T16:13:52+00:00'
slug: docs-duty
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

The revision fixes both round 1 findings. O2 now owns the write-docs SKILL.md summary edit and needs nothing, and the summary sits under `metadata.summary`, which the Agent Skills format allows. Round 1's notes are answered too: the shared predicate, warning when there is no docs/ folder, refreshing CLAUDE.md and AGENTS.md (now in O5), and the --strict consequence. Two facts still say something other than the prose, and plan.split reads the facts. Nobody has said where the shared predicate lives, and O3's touches leave out a test that O3's own check names.

## Checked

- Read the revised plan and facts.json (the plan_hash matches the round's placeholder), and my round 1 verdict.
- `briefing.py`: `read_setup` and `setup_line` build the setup line, and `_skill_summary` clips the description to 12 words. briefing.py imports only `plugin` and `kinds` from kmctl. `checks.py` imports from `docs_index`, `okf` and others, but not from briefing. So the shared function has no natural home in either outcome's current touches.
- `check_docs` in `checks.py` returns a skipped finding when docs/ is missing. The plan now says the warning fires in that case, which is a change O4 owns.
- `mcp_server.py` instructions and the `new` tool's doc kind exist as the plan assumes.
- O2 and O3 both edit write-docs SKILL.md (metadata.summary and description), with no needs between them. They are separate keys, so building them in parallel risks only a small merge conflict. Not a finding.
- The 'Could invalidate this plan' section says none. Round 1's token estimate (about 475 of 500) still holds.

## Findings

- p1: resolved. O2 touches SKILL.md itself and needs none.
- p2: resolved. The plan uses `metadata.summary`.
- p3: The 'past what init writes' predicate is shared by O2 (briefing.py) and O4 (checks.py), but no outcome's touches holds it and both say needs: none. Pick a home, for example `docs_index.py` or `checks.py` under O4, add it to that outcome's touches, and make the other outcome need it (O2 needs O4, say). Otherwise a split builds two copies.
- p4: O3 is checked by test_mcp_server.py, but `packages/kmctl/tests/test_mcp_server.py` is missing from O3's touches. Add it.

## Notes

- The ticket is still one coherent change. No need to split it.
