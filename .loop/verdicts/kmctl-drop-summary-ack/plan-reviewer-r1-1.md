---
type: verdict
title: 'Verdict: kmctl-drop-summary-ack plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of kmctl-drop-summary-ack: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-30T13:23:31+00:00'
slug: kmctl-drop-summary-ack
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

No open risk could break this plan. The cut is self-contained: the ack, the freshness rule and their callers sit in a small set of files the outcomes name. The dependency on kmctl-cut-ceremony is real, and the facts match the prose.

## Checked

- Freshness callers: `changed_concepts` is used by `checks.py` (`check_summary`, the `--summary-current` error), `briefing.py:206` (summary current/behind state), and `review_due.py:442` (the summary reason). The first two are in O1's touches. The third goes in kmctl-cut-ceremony O2, so depends_on on that ticket is a real code need: removing `changed_concepts` first would break review_due's import.
- `summary.py` uses `_block` and `outside_verify` only for the ack (`_without_checked`) and the freshness rule (`_no_change`), so once this ticket lands it needs neither.
- `action.yml` `summary:` input, `KMCTL_SUMMARY` and the ack message in `action/knowledge-ci.sh:41-63`; the `CLAUDE.md` block in `scaffold.py:73`; schema text in `kinds.py:230, 396-414`: all in O1 or O3 touches. A grep of docs/ finds only `commands.md` and the install how-to naming the ack, both in O5.
- No outcome is duplicated in briefing-ci-explainer (it removes the due count, this removes the summary state from the same line), drop-log-writes or cut-ceremony.

## Findings

None.

## Notes

Whether the `checked.against` warning in `check_summary` goes with the ack is not stated. It reads a field only the old ack wrote, so dropping it with O1 is the natural fit; that is a build detail.
