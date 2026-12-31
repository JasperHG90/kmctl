---
type: verdict
title: 'Verdict: audit-history plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of audit-history: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-28T09:40:55+00:00'
slug: audit-history
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach works: upload-artifact uploads the agent-report folder with its subfolders, the previous job downloads the whole artifact and uploads it again, and spike audit-history/1 settles the size risk. The plan fails on three facts that do not match the code. Which run paths carry the history, and where it is read from, are not stated, and the no-page and ignored-previous paths would reset the trail (p1). The chain that follows the comment's link skips runs that left no comment, so "every report" is too strong (p2). Title-match detection of returning findings has no outcome, no check and no stated mechanism (p3). Each needs a revision, not a rethink.

## Checked

- The spike's README, stdout and run.json: 9 reports of 7 to 17 KB, a 41-line digest, 1.7 MB at 100 runs. That answers the size risk.
- The PR #83 worktree, action/agent.py: run (the early return when no page is in scope), load_previous (three ways to ignore a report), earlier_text, render, the previous command (it follows the last run link in the comment) and publish_comment (no comment while nothing reaches the threshold and none exists yet).
- action.yml and .github/workflows/knowledge-audit.yml: --previous is always runner.temp/previous-report/report.json, and the upload and download steps take whole folders, so history/ travels in both and in the starter, which uses the action.
- Eval rows: r7's greps do not match today's docs, so the row can tell before from after. r4 and r5 check the no-leak claim and the cap in tests. r1 to r6 name tests that do not exist yet, as a draft should.
- audit-required-status: it changes publish to set a status, not how the run link is chosen, so it does not touch the chain.

## Findings

- p1: the history location and the run paths that carry it are not stated. The no-page and ignored-previous paths would reset the trail.
- p2: following the comment's link skips runs that left no comment, so "every report the pull request has had" is false.
- p3: detecting a returning finding by title match has no outcome, no check and no stated mechanism. Drop it or specify it.

## Notes

These are for building, not for findings. Number new files from the highest existing index plus one, not from the file count, so a gap or a file that does not parse cannot cause an overwrite. Say how a report with no commit is named. render() takes only the Report, so the earlier-run count for the comment needs a field that run sets. If the newest run alone has more than 60 digest lines, cut inside that run, so the cap stays a hard limit.
