---
type: verdict
title: 'Verdict: kmctl-drop-log-writes reviewer round 2'
description: 'reviewer verdict for round 2 of kmctl-drop-log-writes: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-30T15:03:49+00:00'
slug: kmctl-drop-log-writes
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

Both round 1 findings are fixed and the fix broke nothing. ADR 0066's
Consequences now say an accept stores the `--by` person nowhere until
`verified` lands, and list the older records that carry a Correction. ADRs
0011, 0023, 0027, 0031 and 0050 each end with a one-line Correction linking
ADR 0066. The explanation page no longer claims a log line or git names the
person who accepted. Gates are green on my own run.

## Checked

- `loopctl gate stamp` in the worktree: lint, format, tests, integration and
  eval rows r1 to r4 pass; "stamp green:
  fe12277f15c83f0baa72801da7c86963c07d3aec47a860df3846a5fa6c11275c".
- `uv run kmctl check`: "all checks passed".
- `git diff` of ADRs 0011, 0023, 0027, 0031, 0050: each adds only a
  `## Correction, 2026-11-30` section at the end, with a working relative
  link to `0066-kmctl-writes-nothing-to-the-log.md` (file exists).
- ADR 0066 read in full: the two new Consequences bullets match the code
  (accept prints `--by`, stores nothing) and name the ticket that will close
  the gap (`kmctl-cut-ceremony`, whose plan does write a `verified` entry on
  accept). The listed ADRs match those that got a Correction.
- `docs/explanation/who-decides-a-decision-record.md` diff: the bold lead
  drops "and the log says who"; the paragraph now says kmctl adds no log line
  (ADR 0066), the commit author may be the agent, and the `--by` name is
  printed but not kept. Consistent with ADR 0066.

## Findings

- f1: resolved. ADR 0066 Consequences carry both bullets; ADRs 0011, 0023,
  0027, 0031 and 0050 carry the Correction.
- f2: resolved. The explanation page's "A person says yes" paragraph no
  longer implies a stored record of who accepted.
