---
type: verdict
title: 'Verdict: fix-renumbers-clash plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of fix-renumbers-clash: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-02T19:56:48+00:00'
slug: fix-renumbers-clash
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

p1 is resolved, and no open risk could break the plan. R1 is still settled by spike fix-renumbers-clash/1.

## Checked

- p1: the "changes no other file" line in docs/reference/commands.md (the `--fix` row), the `fix` line in docs/reference/mcp-tools.md, the `--fix` help in __init__.py `check`, and the "fix=true writes the indexes" server instructions and `fix` field description in mcp_server.py are all named in the Intent, and their files are in O1's touches. I grepped the repo for other wording that says `--fix` writes only indexes. Rules, skills, tutorials and the package README say `--fix` writes the indexes, but none says it writes nothing else, so they stay true.
- The pre-commit hook runs `kmctl check --fix` with no `--base`, and the CI action does not pass `--fix`. So the new behaviour only runs when someone asks for it, and the plan's rule (no `--base` means report only) keeps the hook from renaming files.
- R1: the spike's evidence has not changed (exit 0, both cases PASS, head 0c978c7e). It covers the move before and after merging main.
- The 2.0 facts match the prose. facts.json lists O1's new touches.

## Findings

- p1 (premise, resolved): the Intent and O1's touches now name every place that promises `--fix` writes only the indexes.

## Notes

For the builder (not findings):

- `moves` is a local inside `_check_decisions`. Getting it out to `check` is an implementation detail.
- Run the index fix again after the moves, or show that you do not need to. Do not print `Moved.mentions` as leftovers in case B.
