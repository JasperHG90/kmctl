---
type: plan
title: 'Plan: release-pr-skips-ci'
description: release.yml reports the four required checks on the version pull request itself, a notes-only edit to it skips CI, and CI on main skips its merge.
tags:
- plan
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T19:55:49+00:00'
slug: release-pr-skips-ci
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# release-pr-skips-ci

<!-- This template was registered in planning. To capture an idea as a stub
instead (intent for later, promoted by the operator), write the plan with
`status: draft` in its front matter before running loopctl ticket register.
A hand-written plan's front matter needs type: plan, title, description and
slug; loopctl ticket register fills in generated. Optional: epic, depends_on,
priority, status, strictness and blocking. -->

Relayed from: none
<!-- When this ticket carries a finding raised while building another ticket,
replace "none" with that ticket's slug and the finding, in one line (ADR 0001). -->

## Intent

A version pull request stops going through CI twice. Today `.github/workflows/release.yml`
opens it with `GITHUB_TOKEN`, which starts no workflow, so its four required checks
(`audit`, `knowledge`, `prek`, `tests`, from main's ruleset, each from the GitHub Actions app,
integration 15368) never report until someone closes and reopens it and CI reruns everything;
then the merge runs the whole of `.github/workflows/ci.yml` again on main.

After this change `release.yml` posts those four commit statuses itself on the version pull
request's head commit, once its own checks pass on the tree that commit holds and a shared file
check confirms the commit only raises one package's version: the files `scripts/release.py set`
writes for that package, for kmctl the files `apm install` rewrites (`.mcp.json`, `apm.lock.yaml`,
`.claude/hooks/claude/apm.yml`, `.claude/hooks/claude/kmctl-briefing.sh`), and
the new tag's notes file in `.github/release-notes/`. `ci.yml`'s push run on main runs the same check on
the pushed range and skips its jobs when it passes; `.github/workflows/release-tag.yml` still tags
and publishes. Merging still approves the version and the notes, and the no-admin-merge rule in
`.claude/rules/releases.md` stays. A branch named `release/...` that changes anything else fails
the check and gets no statuses, so it goes through CI as any pull request does.

A person's push to the release branch that only edits that tag's notes file also skips CI. CI's
pull_request run and `.github/workflows/knowledge-audit-pending.yml` ask the same shared check, in
a second mode, about the push's own range: from the commit before the push, which must already
carry the four success statuses from github-actions (posted by `release.yml` or by an earlier
skipped push), to the new head. When that range only touches `.github/release-notes/` for the tag
in the branch name, CI skips its jobs and posts the four statuses on the new head, and the pending
workflow leaves `audit` alone. A hand edit to a version file or code, a merge from main, or a force
push fails the check and gets full CI and the audit's pending status, as today.
`.github/workflows/knowledge-audit.yml` needs no change: it runs on ready_for_review, a `/audit`
comment or by hand, never on a push, so it sets nothing pending on a notes edit.

The operator's answers (2026-12-02) to the two forks the first draft raised:

- Audit: "Skip it (Recommended)". `release.yml` posts `audit` with the other three, and a release
  runs no model audit. The audit on #95 found seven gaps; the operator accepts losing that for
  version pull requests.
- Notes edit: "Skip CI there too (Recommended)", with the safe range above. prek and `kmctl check`
  then do not rerun on the edited notes file; in 28 version pull requests CI's prek and knowledge
  jobs never failed (every real failure was a test job).

The outcome that shows it worked: the next real release run opens a version pull request that is
mergeable at once (four green statuses from github-actions, no close and reopen), a notes edit
pushed to it stays mergeable without CI jobs running, and its merge starts a `Release tag` run and
no CI jobs on main.

Measured over this repository's history (`gh pr list --search head:release/`, the issue events and
the Actions runs of each, 2026-12-02): 28 version pull requests, v0.2.0 to v2.1.0.

- Close and reopen: 8 of 28 needed it (9 reopens in all; #31, #44, #49, #52, #54 twice, #55, #61,
  #106). In 11 of the 14 since #54 a person pushed a notes edit, which started CI anyway.
- Main: 28 of 28 merges ran CI again on main, and 28 of 28 passed. The push run never caught anything.
- What CI on the version pull request caught: 2 real breaks, both caused by the bumped tree itself,
  which `release.yml`'s test job cannot see because it tests main's tree before `set` runs:
  v0.13.0 (#54, `packages/kmctl/tests/test_pin.py` failed at the new version) and v1.0.0 (#95, the
  repository's APM tests failed). The knowledge audit on #95 also found seven gaps. So the saving
  only holds without a weaker check if `release.yml` runs prek, `kmctl check` and the tests on the
  bumped tree before it posts `prek`, `knowledge` and `tests` (O2).
- How often the strict file check would have passed: 11 of the 14 since the packages/ layout
  (#54 onward, judged against the files `set` wrote at the time); #54, #55 and #95 also changed
  tests, `.okf/` or `pyproject.toml` and would have gone through full CI, rightly.

This changes how the team releases, so the change carries a draft decision record (kmctl `new`,
kind decision) and a dated Correction on ADR 0012 (`.okf/decisions/0012-releases-come-from-ci.md`),
whose Consequences say the version pull request shows no checks and `release.yml` runs the lint and
the tests itself.

Fallback, only if a status posted with `GITHUB_TOKEN` stops satisfying the ruleset: a GitHub App
token opens the pull request so CI starts on it, and CI skips its heavy jobs when the shared check
passes. Spike `audit-required-status/2` shows the primary path works today for `release.yml`, and
spike `release-pr-skips-ci/2` for a pull_request run on a person's push.

## Problems

- P1: The version pull request, opened with `GITHUB_TOKEN`, starts no workflow, so its four required checks stay missing until someone closes and reopens it (8 of 28 pull requests) and CI reruns everything
- P2: `release.yml` lints and tests main's tree before `set`, not the bumped tree the version pull request commits, so a bump that breaks the tests passes it (v0.13.0, v1.0.0)
- P3: Every merge of a version pull request runs the whole CI again on main (28 of 28, none failed)
- P4: A person's notes edit on the version pull request starts the whole CI and marks `audit` pending again (11 of the 14 version pull requests since #54), though it changes one markdown file
- P5: The release skill, the releases rule, ADR 0012 and the architecture overview describe the close and reopen step and the old checks

## Goals

- G1: A version pull request is mergeable when it opens, and each required status it carries stands for a check that ran on its head commit's tree
- G2: Merging a version pull request tags and publishes without a second CI run on main
- G3: A notes edit to an open version pull request keeps it mergeable without rerunning CI, while any other change on its branch gets full CI
- G4: The docs and the decision records say how a release runs now

## Outcomes

### O1: One shared check says whether a commit range only raises a package's version, or only edits its notes
- kind: support
- goal: G1
- fixes: P1
- needs: none
- touches: `scripts/release.py`, `tests/scripts/test_release.py`
- checked by: tests where a range raises the version and touches only the allowed files (passes), adds any other file, edits an install doc without raising the version, or names another tag's notes file (each refused); and, in the notes mode, a range touching only the branch tag's notes file (passes) or anything else (refused)
- seen by: calling code

### O2: release.yml runs prek, kmctl check and the tests on the bumped tree, in dry runs too
- kind: behaviour
- goal: G1
- fixes: P2
- needs: none
- touches: `.github/workflows/release.yml`, `tests/scripts/test_workflows.py`
- checked by: workflow tests that the check jobs apply `set` (and for kmctl `apm install`) before prek, `kmctl check` and pytest
- seen by: operator

### O3: release.yml posts the four required statuses on the version pull request's head commit
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O1, O2
- touches: `.github/workflows/release.yml`, `tests/scripts/test_workflows.py`
- checked by: workflow tests that the bump job runs the shared check, then posts `audit`, `knowledge`, `prek` and `tests` with `statuses: write` only after the check jobs pass; the next real release run
- seen by: operator

### O4: CI's push run on main skips its jobs for a version pull request's merge
- kind: behaviour
- goal: G2
- fixes: P3
- needs: O1
- touches: `.github/workflows/ci.yml`, `tests/scripts/test_workflows.py`
- checked by: workflow tests that a first job runs the shared check on the push's range on main only and every other job waits on its answer, while pull request runs are unchanged
- seen by: operator

### O5: A notes-only push to a version pull request skips CI and gets the four statuses
- kind: behaviour
- goal: G3
- fixes: P4
- needs: O1, O3
- touches: `.github/workflows/ci.yml`, `.github/workflows/knowledge-audit-pending.yml`, `tests/scripts/test_workflows.py`
- checked by: workflow tests that on a pull_request push to a `release/` branch a first job runs the notes mode on the push's range, requires the four success statuses on the commit before it, then skips the other jobs and posts the four statuses on the new head, and that the pending workflow skips on the same answer; a notes edit on the next real release
- seen by: operator

### O6: The skill, the rule, ADR 0012 and a new decision describe the new release flow
- kind: support
- goal: G4
- fixes: P5
- needs: O3, O4, O5
- touches: `.claude/skills/release/SKILL.md`, `.claude/rules/releases.md`, `.okf/decisions/0012-releases-come-from-ci.md`, `.okf/architecture/overview.md`, `.okf/summary.md`
- checked by: `kmctl check`, and no page left that says to close and reopen the version pull request
- seen by: operator

## Could invalidate this plan

- A commit status that `release.yml`'s `GITHUB_TOKEN` posts might not satisfy main's ruleset, whose required contexts name integration 15368. Settled: spike:audit-required-status/2 put a temporary ruleset requiring a context from integration 15368 on a branch, and a pull request into it was blocked until a workflow_dispatch run posted that status with its `GITHUB_TOKEN`, then became mergeable. `release.yml` is also a workflow_dispatch run, and spike:audit-required-status/1 shows such a status in the pull request's rollup as github-actions[bot].
- A status that a pull_request run posts on a person's pushed commit might not satisfy the ruleset, which O5 relies on. Settled: spike:release-pr-skips-ci/2 put a temporary ruleset requiring a context from integration 15368 on a throwaway base; a person's push opened pull request #107, its pull_request run posted that status with `GITHUB_TOKEN` as github-actions[bot], and the pull request read CLEAN. spike:release-pr-skips-ci/1, a read-only pass over merged pull requests, could not answer it (they were merged with `audit` still pending).
