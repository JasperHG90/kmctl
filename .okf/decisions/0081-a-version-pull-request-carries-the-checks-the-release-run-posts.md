---
type: decision
title: "ADR 0081: A version pull request carries the checks the release run posts"
description: "release.yml tests the bumped tree and posts the four required statuses, so a version pull request and its merge skip CI."
tags: [decision]
generated:
  by: process:kmctl/1.0.0
  at: 2026-12-02T20:08:22Z
status: stable
sources:
  - resource: ".github/workflows/release.yml"
  - resource: ".github/workflows/ci.yml"
  - resource: "scripts/release.py"
verified:
  - by: human:JasperHG90
    at: 2026-12-02T21:02:00Z
---

# ADR 0081: A version pull request carries the checks the release run posts

<!-- Write for a teammate who has 30 seconds. Use short words and the active voice. Use a plain word where one works, not jargon. Do not hedge. Put one idea in each sentence. The title is the decision as a sentence. Keep the body to 200 words and the description to 25: kmctl check warns past those, and again past 400 and 40. Put detail in a linked prototype or the pull request. -->

## Context

Every version pull request ran full CI, and 8 of 28 needed a close and
reopen first because the bot opens them. CI on main after the 28 merges
caught nothing. The two breaks CI did catch (v0.13.0, v1.0.0) came from the
bumped files, which release.yml never tested.

## Decision

We chose to have release.yml test the bumped tree and post the four required
statuses itself over running CI on the version pull request, because the
release run already holds the exact tree and only release files change.

## Consequences

- CI's run on main skips a version pull request's merge, and a notes-only
  push to the release branch keeps its statuses; any other change gets full
  CI.
- The audit check is posted, not run, on a version pull request.
- One check in `scripts/release.py` decides which ranges are release-only.

## Supersedes

- The CI run on the version pull request and on its merge of [ADR 0012](0012-releases-come-from-ci.md): release.yml tests the bumped tree and posts the required statuses itself.

## Corrections

- 2026-12-03: "full CI" means every job runs, except that each package's
  test job runs only when a path its tests read changed (ci.yml's changes
  job): a change touching only kmaudit's `src/`, `tests/` or `LICENSE` skips
  kmctl's tests, and one touching none of kmaudit's paths skips kmaudit's.
