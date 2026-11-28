---
type: verdict
title: 'Verdict: audit-required-status plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of audit-required-status: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-28T09:40:46+00:00'
slug: audit-required-status
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach works if a commit status counts for main's ruleset. The spike
showed that the status reaches the pull request's rollup, but not that the
integration-bound rule accepts it, and that is the exact gap that blocked
PR #83 (p1). Two holes would also leave the gate open or shut for good: a
pending job named `audit` would satisfy the rule on its own (p2), and the
starter's templates are not checked for `statuses: write` (p3). The scope is
one ticket and does not need a split.

## Checked

- Spike audit-required-status/1: README outcome, stdout, run.json and the
  copied script. It posts `audit-spike` from a dispatch run, opens a draft
  pull request, and reads the StatusContext rollup and the status creator.
  No ruleset requires `audit-spike`, so the gate itself was never exercised.
- Ruleset 25313903 through gh: the required checks are `knowledge`, `prek` and
  `tests`, all integration 15368. Each is a job name in ci.yml, which runs on
  pull_request.
- `.github/workflows/knowledge-audit.yml` (PR #83 branch and local main): the
  publish job is skipped when previous fails, and `!cancelled()` skips it on
  cancel, so a refused or cancelled run leaves pending in place. After a
  resolved pull request the audit job always runs, so `needs.audit.result`
  is success or failure. Publish posts on `needs.previous.outputs.head`, which
  previous checks equals `github.sha`. Posting the status after the comment
  means a failed comment leaves pending, which blocks the merge. That is
  safe, but it can hide a failed run.
- `action.yml`: the mode case statement, setup-uv runs in every mode, the
  kmctl install runs only in checks mode, publish reads `inputs.pr`. A pending
  mode with no checkout works, because the steps run from `github.action_path`.
- The starter's knowledge-audit template, copier.yml and test_starter's anchor
  and upgrade tests. A second conditional file is a normal copier pattern. It
  needs its own anchor and must join the upgrade test's list of anchored files.
- The local main vs PR #83 diff on the touched files: only front matter
  differs (ADR 0061 status draft to stable plus a `verified` block, and
  `verified` blocks on the two how-tos), so any cherry-pick conflict is
  small.
- The 2.0 facts: O1 to O3 each ship a behaviour, O4 is support and waits on
  O2 and O3, and the touches match the prose.

## Findings

- p1: the spike answers whether the status shows up, not whether the rule
  counts it. This needs a spike against a real ruleset entry.
- p2: a pending job named `audit` passes the rule without a reread.
- p3: the starter templates are not checked for `statuses: write`, and
  without it every pull request in a starter repository stays blocked.

## Notes

- Ordering: `reopened` and `ready_for_review` re-post pending on a commit a
  dispatch already marked success. That forces a rerun, and it is fail-closed,
  not a hole. Drop those two events if a rerun's model cost matters. On
  `synchronize`, the pending run takes seconds and the audit takes minutes, and
  a late success lands on the old commit, which is no longer the head. No race
  opens the gate.
- Fork and Dependabot pull requests get a read-only token. The pending job's
  status call fails with a red job, nothing is posted, and a required `audit`
  blocks them. The plan accepts that ("as before"). An
  `if: github.event.pull_request.head.repo.full_name == github.repository`
  guard would save the red job. Watch Dependabot PRs: they are same-repo, so
  dispatch can settle them, but no pending status or Details link appears.
- On pull_request, `github.sha` is the merge commit. Pending must go on
  `github.event.pull_request.head.sha`, as the plan says.
- ADR 0061 has no Correction section on either branch, and on local main it
  is still a draft. On main the change edits a draft, and it becomes a
  Correction once PR #83's acceptance lands. With no `## Correction,`
  heading, r7's awk falls back to the whole file, so it passes on any
  mention of "commit status". It does not prove the text sits in a
  Correction.
- copier.yml's `pr_audit` help is already stale ("on each pull request", "It
  never fails a check", "skips with a notice"). It should name both files
  when the second one is added.
