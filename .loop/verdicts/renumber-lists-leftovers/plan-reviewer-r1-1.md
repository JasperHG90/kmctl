---
type: verdict
title: 'Verdict: renumber-lists-leftovers plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of renumber-lists-leftovers: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-02T21:15:37+00:00'
slug: renumber-lists-leftovers
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach works for the unmerged case, where every "ADR NNNN" line left in the tree is the
moved record's. It does not hold after a merge, which is the default in CI. There, base's
citations of the kept record outside its own file and index entry would show up as leftovers.
The plan needs a better exclusion rule and a test that covers it, so this is a revision and
not a rethink.

## Checked

- Plan, facts.json (one behaviour outcome, O1, fixes P1, needs none). The facts match the prose.
- ci-renumber-comment worktree: mv.py (`mv`, `_mentions`, `Mention`, `Moved`, `PartialRenumber`,
  `fix_decision_numbers`), and the check command in `__init__.py` and in `mcp_server.py`. `mv`
  already returns `mentions`, built from the old id, the old file name and `\bADR OLD\b` across
  every file git tracks except .okf/log.md and .loop/. `fix_decision_numbers` returns only the
  changed files to its two callers, the CLI and MCP check (plus tests/test_agent.py, which only
  checks it is truthy). Changing what it returns is local.
- Decision titles and index entries carry "ADR NNNN: ...", so the plan's two exclusions are needed.
  A grep for "ADR 0046" shows how widely numbers are cited outside those two places.
- action.yml:248 confirms a pull_request run works on a merge commit, so base content is in the tree.

## Findings

- p1: after a merge, base's own citations of the kept number, outside the kept record's file and
  index entry, would be reported as leftovers. The planned exclusion and tests miss this.

## Notes

The old id and old file name terms cannot match the kept record, because its slug differs, so
only the ADR-number term needs the new rule. Mentions from earlier moves are lost when a later
move raises PartialRenumber. That is a build detail, not a plan risk.
