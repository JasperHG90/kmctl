---
type: plan
title: 'Plan: audit-keeps-state'
description: The pull request reread runs when someone starts it on a ready pull request, reads its previous report from the run its comment links, and reports what is fixed, still open and new, so a fix no longer brings a fresh set of findings on pages that already passed.
slug: audit-keeps-state
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T18:55:35+00:00'
---

# audit-keeps-state

Relayed from: none

## Intent

The operator: "The CI raises a single issue, we fix it, and then comes up
with three more." Each run of the pull request reread (ADR 0060) reads every
page in scope from scratch and never sees its last report, so a model reading
the same pages again notices different things. Measured over the 6 runs on
pull request #83 (spike:audit-keeps-state/1): 5 findings landed on pages the
run before had checked and passed, and in the last run all 3 findings did.
The workflow also runs on every push, drafts included, so each push rerolls
the same pages.

Two changes, as the operator decided:

1. The reread keeps state. The comment already links the run that made it,
   and that run's `agent-report` artifact holds `report.json`; the link is
   enough (the operator: "If the comment holds the link that's good enough").
   A new `previous` step reads the comment, takes the run id from its link
   and downloads that report; the audit job gets it as a same-run artifact,
   so it still holds no token. With `--previous`, the agent sees the earlier
   findings and the commit they were made at: it says for each whether it
   still stands (keeping its title) or is fixed, and raises a new finding
   only on lines changed since that commit. `report.json` records its commit
   and the titles of earlier findings now fixed, and the comment opens with
   what is fixed, still open and new. The first run on a pull request has no
   previous report and works as today.
2. The reread runs on demand. The workflow triggers on `workflow_dispatch`
   with a `pr` input, from the Actions tab or
   `gh workflow run "knowledge audit" -f pr=N`, and refuses a pull request
   that is a draft, closed, or from a fork. It runs on the pull request's
   head commit, so its check shows on the pull request; the operator makes
   it mandatory by marking it a required check. A push after a run leaves
   the new commit without the check, so the pull request waits for another
   run. The action's audit mode takes `workflow_dispatch` as well as
   `pull_request`.

The starter template's workflow follows, the docs follow, and a draft ADR
records the change for the operator, with a Correction on ADR 0060.

It worked when a run given a previous report keeps a still-open finding's
title, lists the fixed ones, and puts no new finding on a page unchanged
since the previous commit; and a dispatch on a ready same-repository pull
request runs the audit on its head commit and posts the comment, while a
draft is refused.

## Problems

- P1: Each run forgets the last, so a fix brings new findings on pages that had passed: 5 such findings over 6 runs on pull request #83.
- P2: The reread runs on every push, drafts included, so a pull request in progress rerolls the same pages on each push.

## Goals

- G1: A pull request's audit converges: a fix clears its finding, and a later run raises new findings only on what changed since the last report.

## Outcomes

### O1: The agent reads its previous report and reports a delta
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `action/agent.py`, `action/prompt.md`, `tests/test_agent.py`
- checked by: tests that `run --previous` puts the earlier findings, their commit and the files changed since it into the prompt; that `report.json` records the commit and the fixed titles; that the comment opens with fixed, still open and new counts; that a run with no previous report renders as today; and that `agent.py previous --pr N` reads the comment's run link and downloads that run's report with a fake gh, and writes nothing when there is no comment or link
- seen by: operator

### O2: The workflow runs on demand on a ready pull request
- kind: behaviour
- goal: G1
- fixes: P2
- needs: O1
- touches: `action.yml`, `.github/workflows/knowledge-audit.yml`, `packages/kmctl/tests/test_action.py`, `tests/scripts/test_workflows.py`
- checked by: tests that the workflow triggers on `workflow_dispatch` only, with a required `pr` input; that a resolve job with a read token refuses a draft, closed or fork pull request and passes the head commit and base branch on; that the audit job checks out that commit, holds no token, and downloads the previous report artifact; that audit mode accepts `workflow_dispatch`; and that every agent command the action and workflow build parses with the real parser
- seen by: operator

### O3: The starter, docs and records follow
- kind: support
- goal: G1
- fixes: P2
- needs: O1, O2
- touches: `starter/.github/workflows/{% if pr_audit %}knowledge-audit.yml{% endif %}.jinja`, `packages/kmctl/tests/test_starter.py`, `docs/how-to/install-the-plugin-and-the-ci-action.md`, `docs/how-to/start-a-repository-with-kmctl-starter.md`, `docs/tutorials/audit-your-repository-with-the-agent.md`, `.okf/decisions/0060-the-ci-agent-only-rereads-the-pages-a-pull-request-changed.md`, `new:.okf/decisions/0061-the-reread-runs-on-demand-and-starts-from-its-last-report.md`
- checked by: starter tests that the rendered workflow triggers on dispatch with a `pr` input and has the resolve, audit and publish jobs; an eval row that the docs name `workflow_dispatch`, the `pr` input and the required check, and that ADR 0061 is a draft and ADR 0060's last Correction links it
- seen by: operator

## Could invalidate this plan

- 1. Dispatch: a `workflow_dispatch` run's check may not show on the pull request, or the workflow file may have to be on the default branch to be dispatched, so the trigger cannot be tried before it merges. spike:audit-keeps-state/2 settled it: the newest workflow_dispatch run in the repository left 5 check runs on its head commit, and knowledge-audit.yml is on main, so it can be dispatched by name.
