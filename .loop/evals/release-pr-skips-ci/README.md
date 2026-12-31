---
type: eval
title: 'Eval: release-pr-skips-ci'
description: 'Definition of done for release-pr-skips-ci: 6 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T20:07:56+00:00'
slug: release-pr-skips-ci
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 3893aabff9d88681d1389d231f174f29d936a092f7f0da34f5c5c4ad6da64798
  at: '2026-12-02T20:07:56+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: The shared check in scripts/release.py passes a commit range that raises one package's version and touches only the files the bump writes plus that tag's notes file, and in notes mode passes a range touching only the branch tag's notes file.
  Fails when: it passes a range that adds any other file, edits an install doc without raising the version, names another tag's notes file, or (notes mode) touches anything but that notes file; or it refuses a real bump range such as the v2.1.0 version PR's
- r2: release.yml runs prek, kmctl check and pytest on the bumped tree (after scripts/release.py set, and apm install for kmctl), in dry runs too, before it posts any status.
  Fails when: a check job runs before the bump is applied, the dry run skips them, or a status step does not depend on all of them passing
- r3: release.yml posts success statuses audit, knowledge, prek and tests on the version pull request's head commit, with statuses: write, only after the shared check and the check jobs pass, and only on a tree whose git write-tree hash matches the one the check jobs tested.
  Fails when: any of the four is missing, a status is posted before the checks pass or without the shared check, or the tree hash is not compared
- r4: CI's push run on main skips every job, the tests aggregate included, when the shared check passes for the pushed range; pull request runs on other branches are unchanged.
  Fails when: a job other than the deciding one runs, or the tests aggregate posts a failure, on a passing range; or a pull request run on a non-release branch skips anything
- r5: On a synchronize push to a release/ branch whose range (an ancestor commit carrying the four success statuses, to the new head) touches only that tag's notes file, CI skips its jobs and posts the four statuses on the new head, and knowledge-audit-pending.yml does not set audit pending.
  Fails when: it skips without the four statuses on the commit before, without the ancestor check, on an event other than synchronize, or when the range touches another file; or the pending workflow still runs
- r6: The release skill, .claude/rules/releases.md, ADR 0012 (dated Correction) and a new draft decision record describe the new flow; no page still says to close and reopen the version pull request, and the no-admin-merge rule stays.
  Fails when: kmctl check fails, any tracked page outside .loop/ and accepted record bodies says to close and reopen the version pull request, or the no-admin-merge constraint is gone
