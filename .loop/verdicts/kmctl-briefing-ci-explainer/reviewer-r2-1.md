---
type: verdict
title: 'Verdict: kmctl-briefing-ci-explainer reviewer round 2'
description: 'reviewer verdict for round 2 of kmctl-briefing-ci-explainer: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-30T19:19:57+00:00'
slug: kmctl-briefing-ci-explainer
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

f1 is fixed: the rule now cites ADR 0070 for the one hook that never blocks. Gates are green and `kmctl check` passes. Checking for other live citations as asked, I found one more spot like f1. The docs page on why there is one hook still cites ADR 0029 for the rejected hooks, but the manifesto's matching list was moved to ADR 0070 in this change. It is a one-line docs fix, so the verdict is fix.

## Checked

- f1: `git diff --cached main -- .claude/rules/cli-version-floor.md` changes only line 11, from ADR 0029 to ADR 0070. ADR 0070 says "its rule stays: the SessionStart briefing is kmctl's only hook and never blocks (I1)", so the new citation is correct. The file's `paths` front matter and the rest of the text are unchanged.
- Remaining 0029 citations: grepped the worktree, skipping `.loop/` and `.git`. Hits in `.okf/log.md`, ADR 0028, ADR 0029 itself, the decisions index (now "superseded by ADR 0070"), ADR 0070, `.okf/proposals/`, prototypes and an audit eval fixture are history or test data. The manifesto, overview, summary, README, `packages/kmctl/src`, `packages/kmctl/apm` and the rules no longer cite 0029. Two citations remain on a live page, `docs/explanation/why-one-hook-and-report-only-audits.md`: line 80 (f2) and line 99. Line 99 is right: it tells how the PostToolUse nudge was dropped, and ADR 0029 made that choice.
- Consistency of f2: this change edited manifesto line 185 ("a nudge after code edits, a reminder at Stop, a commit gate (ADR 0004, ADR 0070)") from 0029 to 0070. The docs page lists the same three rejected hooks at lines 78 to 85 and still cites 0004 and 0029.
- `uv run kmctl check` in the worktree: "all checks passed".
- `loopctl gate stamp` from the worktree: lint, format, tests, integration and eval rows r1 to r4 pass; "stamp green: 29112fbbc4f33fbaa95c6565e18feba051b7641659e241717a395b42127da252".
- No checklist lines were printed for this round.

## Findings

- f1 (resolved): `.claude/rules/cli-version-floor.md:11` now cites ADR 0070, which keeps I1.
- f2 (docs, non-blocking): `docs/explanation/why-one-hook-and-report-only-audits.md:80` cites ADR 0029 for "Why there is only one hook". ADR 0029 is deprecated, and ADR 0070 now holds the one-hook rule, which is why the manifesto's matching list moved to 0070. Fix: change the line 80 link to ADR 0070 (`0070-review-due-runs-on-demand-not-in-the-briefing-or-ci.md`). Leave line 99, which correctly credits ADR 0029 with dropping the nudge. Round 1 missed this; it is the same kind of miss as f1.

## Notes

This is a narrow round. f2 is not a break caused by the f1 fix. I raise it because the brief asked me to confirm that no live surface still cites 0029 for I1, and this one does.
