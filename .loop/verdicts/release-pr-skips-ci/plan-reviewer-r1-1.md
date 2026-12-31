---
type: verdict
title: 'Verdict: release-pr-skips-ci plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of release-pr-skips-ci: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-02T20:06:54+00:00'
slug: release-pr-skips-ci
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

Pass. Live spikes settle both listed risks, and nothing I checked in the repo breaks the plan.

## Checked

Both listed risks are settled by live evidence. spike:audit-required-status/2 shows a ruleset entry with integration 15368 goes from BLOCKED to mergeable once a workflow_dispatch run posts the status with GITHUB_TOKEN (O3). spike:release-pr-skips-ci/2 shows a status that a pull_request run posts on a person's pushed commit leaves the pull request CLEAN (O5). Main's live ruleset (25313903) requires exactly audit, knowledge, prek and tests from 15368, with `strict_required_status_checks_policy: false`, as the plan assumes.

Questions from the briefing, checked against the repo:

- Abuse. release.yml posts statuses only on the commit it made itself, on a branch it refuses to reuse, and a status is tied to one SHA, so a later push to the branch gets none. In O5 a pull_request run uses the PR head's own ci.yml and scripts, so anyone with write access could already make a PR post the four statuses by editing ci.yml. That hole exists today, so the shared check guards against mistakes, not attackers, and the plan adds no new hole. A fork's PR gets a read-only token and cannot post statuses. A force push or a merge from main fails the ancestry/range check and gets full CI.
- Shared check for both packages. The allowed files per package match what the bump step stages today (kmaudit: two apm.yml files, its README, docs/reference/kmaudit-commands.md; kmctl: the 15 files in the v2.1.0 merge a85df003). O1's tests also refuse an install doc edited without a version raise, so the check reads content, not just paths. Fine.
- Main push skip (O4). With strict status checks off, main can move between drafting and merging, so the merged tree of a version PR is never tested as a whole. Before this plan, CI on main ran too, but release-tag.yml tags in parallel, so it never held back a tag either. The next PR's CI runs on main plus its own change and would surface a break. The operator accepted no CI on the merge. Not a plan breaker.
- release-tag.yml keys on apm.yml path changes and the push's before commit. O4 does not touch it. knowledge-audit-pending.yml would need contents: read and a checkout to run the shared check. That is a build detail.
- O2 and the bumped tree. P2 names #54 and #95. O2 runs prek, kmctl check and pytest after `set` (and `apm install` for kmctl), which covers both breaks. The prek hooks and kmctl check do not read `.github/release-notes/`, so leaving the notes file out of O2's tree changes nothing those checks see.
- no-admin-merge stays. O6 rewrites the rule's reason (the "no checks until closed and reopened" line).

## Findings

None.

## Notes

Points for the builder (none breaks the plan):

1. ci.yml's `tests` job runs `if: always()` and fails unless kmctl, kmaudit and repo all succeeded. If O4/O5 just skip the other jobs, `tests` still runs and posts a failing `tests` check run beside the success status. Gate `tests` on the same answer too. Skipped jobs report as passing to required checks, so the other skipped check runs do no harm.
2. G1 says each status stands for a check that ran on the head commit's tree. O2 rebuilds that tree in another job, and `apm install --no-frozen` resolves from the network again. A cheap guard: the check jobs output `git write-tree` after the bump, and the bump job refuses to post when its commit's tree differs.
3. O5 needs `github.event.before` (present on synchronize) to be an ancestor of the new head, and must act only on synchronize, not opened or reopened. A notes edit after a full-CI commit (check runs, not statuses) falls back to full CI. That is safe, just slower.
4. O6's touches leave out the new draft decision record the prose promises. It is a new file and overlaps nothing.

The 2.0 facts match the prose: O1 is support and cannot ship alone, O2 to O5 can each ship alone, O3 needs O1 and O2, O4 needs O1, O5 needs O1 and O3 (its range check needs release.yml's statuses on the commit before), and each problem is one cause.
