---
type: plan
title: 'Plan: knowledge-audit-on-pull-requests'
description: This repository's knowledge-audit workflow runs the okf-vs-change audit on same-repository pull requests and comments on them.
slug: knowledge-audit-on-pull-requests
status: draft
depends_on: [okf-vs-change-drafts-in-scope]
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T10:08:51+00:00'
---

# knowledge-audit-on-pull-requests

## Intent

The action supports pull request runs (ADR 0057), but
`.github/workflows/knowledge-audit.yml` still runs only by hand and on a
schedule, and its matrix lacks `okf-vs-change`, so the feature never runs on
this repository. Wire it as `docs/how-to/install-the-plugin-and-the-ci-action.md`
describes: a `pull_request` trigger, an `okf-vs-change` job, the
`head.repo.full_name == github.repository` condition on the audit and publish
jobs, `pull-requests: write` on publish only, and the header comment updated.
Cost: one model run per push to a same-repository pull request.

It worked when a same-repository pull request gets one audit comment that the
next push replaces, and a fork pull request skips both jobs green.
