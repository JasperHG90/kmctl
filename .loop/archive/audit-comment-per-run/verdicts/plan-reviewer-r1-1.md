---
type: verdict
title: 'Verdict: audit-comment-per-run plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of audit-comment-per-run: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-28T17:48:36+00:00'
slug: audit-comment-per-run
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach works. The spike shows the publish job's token can hide its own comment as outdated using the REST node_id, and the marker rule, the run link, the settle step and the ADR number all hold. Two things need fixing before building. The needs between O1 and O2 point the wrong way, which plan.split would act on (p1). And nobody has checked whether minimizeComment accepts a comment that is already hidden, which every run from the third on will send it (p2).

## Checked

- Spike audit-comment-per-run/1: the README, stdout, run.json and the script. A dispatch-only workflow with `pull-requests: write` posted an issue comment, took `node_id` from the REST response and minimized it as OUTDATED. The read-back shows `minimized=true reason=outdated`. This settles the plan's only listed risk. The spike did not cover hiding a comment that is already hidden (p2).
- action/agent.py (same on main and the pr-83 branch): find_comment returns the first comment whose body starts with `<!-- kmctl-audit: {title} -->`, in REST order (oldest first). Publish needs every match, previous needs the last match. REST comment objects include `node_id`, so no extra lookup is needed. The startswith rule already keeps out a quote, which starts with "> ".
- Threshold: publish_comment already posts nothing when nothing reaches the threshold and there is no earlier comment. For the empty follow-up, render() with no findings shown already gives the head, the "Since the last run" delta (when previous_commit is set) and the Trail line. So "the compact report" means calling render instead of the one-line text, which is no new rendering work.
- .github/workflows/knowledge-audit.yml on pr-83: the settle step is `if: always()` and reads `needs.audit.result`, not publish's exit code, so changing publish leaves it alone. The run link is still written last in the body, where previous reads `links[-1]`. The previous job's `pull-requests: read` is enough to list comments.
- ADR numbering: 0057 to 0061 exist on pr-83 and on local main. Nothing in .loop/plans or .okf uses 0062.
- Facts against prose: one problem, one goal. O3 touches action.yml and the how-to, which both still say the comment is "replaced", and the plan covers them. The O1/O2 needs mismatch is p1.
- Eval rows r1 to r6 match the checked-by lines. r5's awk reads the last `## Correction, ` section of ADR 0057, which matches the headings it uses today.

## Findings

- p1: O2's needs on O1 point the wrong way. O1 shipped without O2 makes previous follow the oldest comment.
- p2: no one has checked whether minimizing a comment that is already hidden is harmless, and the plan does not say whether a failed hide fails publish.

## Notes

The marker rule is enough for quotes. A person who pastes the raw HTML marker at the very start of their own comment would still match. Checking that the author is a bot (`user.type == "Bot"`) would close that, but it is not needed for the plan to work.
