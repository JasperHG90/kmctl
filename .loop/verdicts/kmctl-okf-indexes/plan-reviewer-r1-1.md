---
type: verdict
title: 'Verdict: kmctl-okf-indexes plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of kmctl-okf-indexes: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-30T13:22:48+00:00'
slug: kmctl-okf-indexes
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach works for conflict markers and number clashes, but O1 as written fights `kmctl decision supersede`: the superseded marker it writes into the decisions index is not in any front matter, so a front-matter-only rebuild (run on every commit by pre-commit) erases it. That has to be settled before building. A second, smaller gap: the new clash message names `kmctl mv`, which a sibling ticket removes from the CLI with no ordering between them.

## Checked

- `checks.py`: `check --fix` calls only `fix_folder_indexes` (docs/); `_check_decisions` prints "give one of them the next free number, NNNN, with kmctl mv" (line 504) with no base. P1 and P2 hold.
- `.okf/decisions/index.md`: wrapped multi-line entries, 'ADR NNNN' link text on old records, and 14 '(superseded by ...)' / '(amended: ...)' annotations; the other section indexes are plain title: description lines.
- `supersede.py`: writes the annotation to the index entry and puts 'Superseded by' only in the old record's body; no front matter field holds it.
- `.pre-commit-config.yaml`: the `kmctl check --fix` hook runs on every commit; `.gitattributes` has union merge on `.okf/*/index.md`.
- Overlap: accept-by-suggestion O1 adds the same `--base` (plan says the second to land reuses it); thin-cli plan for `mv` and the check message.
- No `Could invalidate` risks were listed; eval has no rows yet.

## Findings

- p1: a front-matter-only rebuild erases the '(superseded by ADR N)' marker `kmctl decision supersede` writes, and pre-commit runs that rebuild on every commit.
- p2: the new `kmctl mv OLD NEW` message conflicts with kmctl-thin-cli, which removes `mv` from the CLI, and the two tickets have no order between them.

## Notes

The root `.okf/index.md` is left out of O1; that is fine, since sections rarely change. The 'next number free on both sides' after a merge without `--base` has to guess which side is the branch's; that is a detail for building.
