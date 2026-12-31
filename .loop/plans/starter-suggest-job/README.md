---
type: plan
title: 'Plan: starter-suggest-job'
description: "A repository made from the copier starter gets kmctl's whole pull request flow: the suggest job, the ready_for_review trigger, kmctl's pre-commit hook and a README that walks it."
tags:
- plan
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-03T07:48:03+00:00'
slug: starter-suggest-job
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# starter-suggest-job

Relayed from: none

## Intent

The copier starter (`copier.yml`, `starter/`) gives a new repository
kmctl's CLI, APM package and a CI `knowledge` job, but not the pull request
flow kmctl has shipped since v0.18.0. Its `ci.yml` has no `suggest` job, so
a draft decision gets no Commit suggestion, an unfilled draft no comment, and
a decision number clash no renumber comment; its `pull_request` trigger has
no `ready_for_review` type, so marking a pull request ready neither reruns
the draft check (ADR 0072) nor starts `suggest`. Its `.pre-commit-config.yaml`
leaves out kmctl's own `kmctl-check` hook, so the generated indexes are fixed
only when someone runs `kmctl check --fix`. And its README says how to
bootstrap but not how the flow goes. After this ticket a rendered project's
`ci.yml` runs on `ready_for_review` and has a `suggest` job (the shape of
`docs/how-to/install-the-plugin-and-the-ci-action.md`, pinned to
`kmctl_ref`); its pre-commit config runs `kmctl-check` with `--fix` at
`kmctl_ref`; and its README walks accepting a draft, renumbering a clash,
requiring `knowledge` with branches kept up to date
(`docs/how-to/keep-decision-numbers-unique.md`), and `/audit` when the audit
is on. A rendered `ci.yml` also gets an `install` job that runs
`just check-install`, which step 4 of the CI how-to left out only while the
kmctl repository was private; it is public now, so the docs' "while the
repository is private" lines go too.

Every new pin must survive `just upgrade` (`copier update`) without a
conflict, for a project rendered before this change as well as after: the
`suggest` and `install` jobs go before the `knowledge` job, which stays last
so a project's own steps keep going at the end of the file; the kmctl hook
goes first under `repos:`, followed by a comment that says to add a
project's own hooks below it; and `starter/.pre-commit-config.yaml` becomes
`starter/.pre-commit-config.yaml.jinja` so `kmctl_ref` renders.

## Problems

- P1: A project made from the starter gets no suggest job and no ready_for_review trigger, so none of the pull request comments kmctl posts reach it.
- P2: The starter's pre-commit config leaves out kmctl's own check hook.
- P3: The starter's README does not say how kmctl's pull request flow goes.
- P4: A rendered ci.yml does not check that the committed agent files match the APM lock, and the docs still say the kmctl repository is private.

## Goals

- G1: A new repository made from the starter gets the whole kmctl experience without reading kmctl's docs first.

## Outcomes

### O1: The rendered ci.yml runs suggest and reruns on ready_for_review
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `starter/.github/workflows/ci.yml.jinja`, `packages/kmctl/tests/test_starter.py`
- checked by: starter render tests on the rendered ci.yml, an upgrade test from a project rendered before the change, and the bootstrap integration test
- seen by: operator

### O2: The rendered pre-commit config runs kmctl-check with --fix at kmctl_ref
- kind: behaviour
- goal: G1
- fixes: P2
- needs: none
- touches: `starter/.pre-commit-config.yaml`, `new:starter/.pre-commit-config.yaml.jinja`, `docs/how-to/start-a-repository-with-kmctl-starter.md`, `packages/kmctl/tests/test_starter.py`
- checked by: a render test on the hook's repo, rev and args, an upgrade test that moves the rev and keeps a project's own hook, and the bootstrap integration test running the hooks
- seen by: operator

### O3: The rendered README walks the pull request flow
- kind: behaviour
- goal: G1
- fixes: P3
- needs: O1
- touches: `starter/README.md.jinja`, `docs/how-to/start-a-repository-with-kmctl-starter.md`, `packages/kmctl/tests/test_starter.py`
- checked by: a render test that the README names Commit suggestion, kmctl accept, the renumber fix, requiring knowledge and, with pr_audit, /audit
- seen by: operator

### O4: The rendered ci.yml checks the APM install, and the docs drop the private-repository lines
- kind: behaviour
- goal: G1
- fixes: P4
- needs: none
- touches: `starter/.github/workflows/ci.yml.jinja`, `docs/how-to/install-the-plugin-and-the-ci-action.md`, `packages/kmctl/tests/test_starter.py`
- checked by: a render test on the install job running just check-install, and a grep that the how-to no longer says the repository is private
- seen by: operator

## Could invalidate this plan

- none
