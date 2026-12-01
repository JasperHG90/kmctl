---
type: verdict
title: 'Verdict: kmctl-drop-summary-ack reviewer round 2'
description: 'reviewer verdict for round 2 of kmctl-drop-summary-ack: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-30T18:11:03+00:00'
slug: kmctl-drop-summary-ack
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

Narrow round. f1 is fixed: the `checked` schema text in `kinds.py` and
manifesto I4 now say nothing reads the field since ADR 0069 and that
`kmctl mv` still rewrites a renamed id in it. That matches `mv.py` and step 4
of `kmctl mv` in `docs/reference/commands.md`. Nothing around the fix broke.

## Checked

- `kinds.py` lines 409-414: "kmctl wrote before ADR 0048. Nothing reads it
  since ADR 0069; kmctl mv still rewrites a renamed id in it so it names no
  dead id." Agrees with `mv.py` line 390-391, which calls `_checked` only on
  `.okf/summary.md`, and with commands.md step 4 ("Writes the new id for the
  old one in a `checked.against` list ... which kmctl wrote before ADR 0048").
- Manifesto I4 (lines 151-158): `checked` "kmctl wrote before ADR 0048 and
  now reads nowhere (the ack went with ADR 0069), though `kmctl mv` still
  rewrites a renamed id in it". The round 1 misattribution ("still allows"
  cited to ADR 0069) is gone; ADR 0069 is now cited only for removing the ack.
- A grep for "neither writes nor reads" and "no longer writes or reads" in
  the worktree finds no leftover copy of the old claim.
- `uv run pytest -q packages/kmctl/tests/test_schema.py packages/kmctl/tests/test_mv.py`: 56 passed.
- `uv run kmctl check`: "all checks passed".
- `loopctl gate stamp`, re-run from the worktree: integration and eval rows
  r1 to r5 pass, "stamp green: 77791d1e1d4a9ca5a222114ff3cc65b267509f01d9c5fecbddb7399f6a7b1018",
  the tree the builder stamped.

## Findings

- f1: resolved in `packages/kmctl/src/kmctl/kinds.py` (the `checked`
  description) and `.okf/manifesto.md` I4, as described above.

## Notes

- The I4 paragraph wraps oddly after the edit ("a covers / field is out of
  scope" splits over short lines). It reads correctly; no fix asked.
