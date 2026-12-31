---
type: eval
title: 'Eval: starter-suggest-job'
description: 'Definition of done for starter-suggest-job: 6 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-03T07:54:53+00:00'
slug: starter-suggest-job
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 6fee758cfbb4eadc2e3d3e540d9a6cc6c3ad1a0246764be37e44f2b5abecd113
  at: '2026-12-03T07:54:53+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: A rendered project's ci.yml runs on pull_request types opened, synchronize, reopened and ready_for_review, and has a suggest job on pull requests only, with contents: read and pull-requests: write, a full-history checkout without stored credentials, and the kmctl action at kmctl_ref with mode: suggest. The suggest job comes before the knowledge job, which stays the last job.
  Fails when: ready_for_review is missing, the suggest job is missing, its permissions or checkout differ, or it does not run the action at kmctl_ref in suggest mode
- r2: starter/.pre-commit-config.yaml.jinja renders a config that lists kmctl's repository first under repos:, at rev kmctl_ref with the kmctl-check hook and args [--fix], followed by a comment saying to add the project's own hooks below it; the starter how-to no longer says the config has generic hooks only.
  Fails when: the hook is missing or not first, its rev is not kmctl_ref, --fix is missing, the anchor comment is missing, or the how-to still says generic hooks only
- r3: A rendered project's README walks the pull request flow: Commit suggestion and kmctl accept for a draft, kmctl check --fix --base or asking the agent to renumber a clash, requiring the knowledge check with branches kept up to date, and /audit only when pr_audit is on.
  Fails when: the README leaves out any of these, or names /audit when pr_audit is off
- r5: copier update to another kmctl_ref moves the pre-commit rev and the suggest job's pin and keeps a project's own hook and job without a conflict, and a project rendered from the template before this change updates to it without a conflict, gaining the suggest job, the install job and the kmctl hook.
  Fails when: the update leaves a conflict or an old ref, drops the project's own hook or job, or the pre-change project does not gain the new job and hook
- r6: A rendered ci.yml has an install job, before knowledge, that runs just check-install on a clean checkout, and the CI how-to no longer says the kmctl repository is private.
  Fails when: the job is missing or does not run just check-install, or the how-to still says private
- r4: The bootstrap integration test still renders a project and runs just bootstrap, and the rendered project's hooks pass, kmctl-check included.
  Fails when: the bootstrap or the rendered project's hooks fail
