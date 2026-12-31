---
type: verdict
title: 'Verdict: release-pr-skips-ci reviewer round 1'
description: 'reviewer verdict for round 1 of release-pr-skips-ci: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-02T20:44:58+00:00'
slug: release-pr-skips-ci
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks. I found no path that lets a non-release change skip CI. Every failure mode I traced fails safe: when a check is in doubt, the run gets full CI or stays blocked. Both packages pass check-range on the real tree. Running the kmctl bump twice by hand gave the same tree both times, and the bump's git add list matches what set and apm install change, with no untracked files. Dry runs post nothing. Three small findings: a test that skips itself in CI, a wrong ADR number in a comment, and one missing read permission. None blocks.

## Checked

- Gates: I ran `loopctl gate stamp` in the worktree myself. Result: lint, format, tests, integration and eval rows r1 to r6 all pass, "stamp green: 47e687a4d2cff89f17e7fbd2c3731e3ac8c8ba4421ef3133016157986082e24d".
- I read every changed file in full or across the whole diff: scripts/release.py, the three workflows, the tests, the rule, the skill, overview.md, ADR 0012 and draft ADR 0081.
- Spoofing a branch name: a new release/* branch arrives as `opened`, which gets full CI. A later notes-only push skips only when the commit before it already carries the four statuses from github-actions[bot]. Only release.yml's bump job and ci.yml's statuses job post knowledge, prek and tests as commit statuses; CI's own jobs post check runs. The worst a spoof can do is merge a tree release.yml already checked plus one markdown file.
- Fork pull requests: decide and the pending workflow both require HEAD_REPO == GITHUB_REPOSITORY, and the pending job's if excludes forks.
- Force pushes and merges from main: `merge-base --is-ancestor` refuses a rewritten range, and notes mode requires the changed set to be exactly the tag's notes file. GitHub's Update branch makes a merge commit, which gets full CI. A follow-up notes push then finds no commit statuses on the commit before it (CI posts check runs, not statuses), so that push gets full CI too.
- A failing gh call: GitHub runs `shell: bash` with -eo pipefail and the pipeline sits inside `if`, so a failed `gh api` gives skip=false. Empty stdin reads as [] and is refused (tested as "none").
- Whether tests can post a failure beside the success status: on skip=true, tests is skipped by `always() && skip != 'true'`. When decide itself fails, the statuses job does not run, prek and knowledge are skipped, and the tests aggregate runs and fails because its needs did not succeed. Its result stays failure, which keeps the merge blocked.
- kmaudit: I ran set 1.9.0 on a clone of the real tree, staged bump's kmaudit file list plus the notes, and check-range printed kmaudit-v1.9.0.
- kmctl, and the builder's live-only unknown about apm install: in a scratch clone I ran set 2.2.0, then `rm -rf .claude/hooks/claude`, then `apm install --no-frozen` (apm-cli 0.39.3), twice. Tree 939dbe6d came out both times, once from the test job's `git add -A` and once from bump's explicit list, with no untracked files left. check-range against a85df003 printed v2.2.0. Network resolution in CI may still differ, but a mismatch stops the run before the push.
- Statuses creator.login: I believe GITHUB_TOKEN statuses report github-actions[bot], which matches spike audit-required-status/1's rollup. If that is wrong, has-statuses refuses and the push gets full CI, which is safe.
- Dry runs: bump, which holds the only status posts, runs under `if: !inputs.dry_run`, and test_bumped_tree_is_what_the_status_step_waits_on asserts that only bump posts. The test job applies the bump and checks it in dry runs too.
- Commit match: the test job and the notes job both check out github.sha, so DRAFTED is the commit the test job bumped.
- Eval rows: r1's tests build real ranges and assert refusal for each fails_when case. The real v2.1.0 case runs in the gate (full history) but skips in CI (f1). r2 and r3 assert step order, the tree output and TESTED wiring, and run the bump step in bash with a wrong tree, which pushes nothing. r4 and r5 run the decide script itself against real git ranges with a stubbed gh: synchronize/opened/reopened, fork, other tag, not an ancestor, code change, and three of four statuses. Both deciders are covered. r6 scans tracked pages and pins the no-admin-merge constraint.
- The loosened ADR 0012 test: right call. kmctl's supersede tool and CLAUDE.md both write corrections as dated lines under `## Corrections`. The test still pins the skeleton and accepts only the old dated sections or that heading.
- Consistency: the rule, the skill, overview.md and ADR 0081 match the workflows. .okf/summary.md says nothing about the close-and-reopen step and needs no change.
- No checklist lines were printed for this round.

## Findings

- f1 (test-strength, not blocking): the real v2.1.0 range test skips in CI. Either make CI's repo job fetch full history, or have the test fail instead of skip when the CI env var is set. Today the bump step's check-range catches a regression, but only during a real release run.
- f2 (nit, not blocking): change "(ADR 0045)" to "(ADR 0081)" in the comment that opens the shared-check tests in tests/scripts/test_release.py.
- f3 (hardening, not blocking): add `permissions: {contents: read, statuses: read}` to ci.yml's decide job so it reads statuses with the same rights as the pending workflow, whether or not the repository is public.

## Notes

- ci.yml's decide and the pending workflow run scripts/release.py from the pull request's merge ref, and in the pending workflow that token has statuses write. Anyone who can push to the branch can already edit ci.yml, so this grants nothing new, but checking out the base sha for the script would keep it out of the PR author's hands.
- If bump's "Post the required statuses" step fails after the PR opens, the skill no longer names a recovery. Closing and reopening still starts full CI (with audit pending), and a re-run of the status step cannot repeat the bump. That case could get one line in the skill.
- Two quick notes pushes in a row: the second may arrive before the first's statuses are posted, so it gets full CI and a pending audit. That is safe, just slower.
