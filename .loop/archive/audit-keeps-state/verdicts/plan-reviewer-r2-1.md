---
type: verdict
title: 'Verdict: audit-keeps-state plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of audit-keeps-state: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-27T19:02:45+00:00'
slug: audit-keeps-state
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

fail: p1-p3 are resolved by the split and the revised O1/O2. One new blocking risk (p4): on the pull_request trigger, HEAD is a synthetic merge commit, so a report that records HEAD finds its commit missing on every later run.

## Checked

- Spike 3: a --ref dispatch ran at the branch head (ef25e77e) and its "audit" check is on that commit. That settles p1 for audit-on-demand. Spike 2 is superseded.
- The audit-on-demand stub holds the --ref, head-sha and fork rules.
- action.yml (audit uses GITHUB_BASE_REF, publish uses the pull_request number; both fine on the current trigger), the workflow's checkout (no ref, so the merge commit), and agent.py's changed_pages (diff BASE...HEAD), Finding (`path` field) and the single output validator with OUTPUT_RETRIES.
- Rows r1-r13 against O1-O3: each check in checked-by has a row. 2.0 facts match the prose: O1 and O2 fix P1, O3 is support and needs O1 and O2, touches cover the action, both workflows and the starter.
- Risk 1 (retries): plausible. Each sent-back finding can be dropped or tied to an id without new reading. Building will show it.

## Findings

- p1: resolved (moved to audit-on-demand, spike 3).
- p2: resolved (previous mode, permissions named).
- p3: resolved (ids and code-enforced rule).
- p4: the recorded commit must be the PR head, not the merge-commit HEAD, or state never carries over.

## Notes

Not blocking, for building: Finding.path is 'the file the finding is about' and may be a source file rather than a page. The unchanged-page rule needs to say how such a finding maps to a page (for example by the page in `checked` that cites it, or treat a changed path as changed). Reports made before this change have no commit and should count as no previous report.
