---
type: plan
title: 'Plan: starter-pr-audit'
description: The copier template asks whether to add the pull request audit workflow, and writes it pinned to kmctl_ref when the answer is yes.
slug: starter-pr-audit
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T12:53:57+00:00'
---

# starter-pr-audit

Relayed from: none

## Intent

Operator's ask, 2026-11-27: the CI agent (ADR 0060) is opt-in, and a project
made from the copier template (`copier.yml`, files in `starter/`) gets only
`.github/workflows/ci.yml`, the free checks. To get the pull request audit a
maintainer copies the workflow from
`docs/how-to/install-the-plugin-and-the-ci-action.md` by hand. The template
asks no question about it.

Add a yes/no question, `pr_audit` (default no). On yes the template writes
`.github/workflows/knowledge-audit.yml`: the audit and publish jobs from the
how-to, both pinned to `kmctl_ref`, with an anchor comment below each pin so
`just upgrade` moves them without a conflict (ADR 0053). Two more questions,
asked only on yes, set the model and the OpenAI-compatible endpoint, with
this repository's defaults. The key comes from the `AUDIT_API_KEY` secret,
which copier cannot set, so the audit job skips the agent with a notice until
the secret exists instead of failing.

The starter how-to lists the new questions and the secret, and the install
how-to's pull request section gains one sentence pointing to `pr_audit` for
projects made from the template. It gains no `uses: JasperHG90/kmctl@` line:
`tests/scripts/test_release.py` expects exactly the 6 pinned install lines it
has. `scripts/release.py` never reads `starter/`, so a second starter
workflow needs no release change.

There is no history to measure: no generated project runs the audit today,
and the template is how new projects start. The operator asked for the
question directly.

It worked when `copier copy` with `pr_audit=true` writes a workflow that the
action's own tests would accept (same-repository condition on both jobs,
`pull-requests: write` on publish only, `persist-credentials: false` and
`fetch-depth: 0` on the audit checkout, both pins at `kmctl_ref`), the
default writes no such file, and `copier update` to a new `kmctl_ref` moves
both pins and keeps content a project added below them.

## Problems

- P1: A project made from the template cannot opt into the pull request audit when it is created; its maintainer has to find the how-to and copy the workflow by hand, and keep its pins in step with `kmctl_ref` themselves.

## Goals

- G1: A maintainer starting a project can add the pull request audit by answering one question, and `just upgrade` keeps it pinned.

## Outcomes

### O1: pr_audit=true writes the audit workflow pinned to kmctl_ref
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `copier.yml`, `new:starter/.github/workflows/{% if pr_audit %}knowledge-audit.yml{% endif %}.jinja`, `packages/kmctl/tests/test_starter.py`
- checked by: tests that render with `pr_audit=true` and check the workflow's triggers, job conditions, permissions, checkout options, both `uses:` lines at the release, the model, base URL and key wiring, and the key check that skips the agent with a notice when the secret is empty; that the default and `pr_audit=false` write no such file and ask no model question; and that `copier update` to a new `kmctl_ref` moves both pins and keeps a project's own step below each
- seen by: operator

### O2: The starter how-to names the questions, and the install how-to points to them
- kind: support
- goal: G1
- fixes: P1
- needs: O1
- touches: `docs/how-to/start-a-repository-with-kmctl-starter.md`, `docs/how-to/install-the-plugin-and-the-ci-action.md`
- checked by: a test that the starter how-to names `pr_audit`, `audit_model`, `audit_base_url` and `AUDIT_API_KEY`, and that the install how-to names `pr_audit`; `tests/scripts/test_release.py` still passes with its 6 pinned install lines
- seen by: operator

## Could invalidate this plan

- 1. Copier: a file whose name renders empty may not be skipped, or `copier update` may not move a pin inside a conditional file without a conflict. If either fails, the workflow cannot be optional in the template this way. spike:starter-pr-audit/3 settled it: on a scratch template the default copy writes no file, `pr_audit=true` writes it, and `copier update` to a new ref moves the pin and keeps a step added below the anchor, with no conflict.
