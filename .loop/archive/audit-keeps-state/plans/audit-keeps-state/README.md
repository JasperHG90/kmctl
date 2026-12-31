---
type: plan
title: 'Plan: audit-keeps-state'
description: The pull request reread reads its previous report from the run its comment links and reports what is fixed, still open and new, and code drops a new finding on a page unchanged since that report, so a fix no longer brings fresh findings on pages that already passed.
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

The reread keeps state. The comment already links the run that made it, and
that run's `agent-report` artifact holds `report.json`; the operator: "If the
comment holds the link that's good enough." The manual trigger the operator
also asked for is the next ticket, `audit-on-demand`; this one works on the
current `pull_request` trigger.

- **Fetching it.** A new action mode, `previous`, runs in a job of its own
  with `pull-requests: read` and `actions: read`: `agent.py previous --pr N`
  reads the audit comment, takes the run id from its link, downloads that
  run's `agent-report`, and the step uploads it as the `previous-report`
  artifact. No comment or no link: it writes nothing and passes. The audit
  job downloads `previous-report` as a same-run artifact, so it still holds
  no token, and passes `--previous` when it got one.
- **Each earlier finding is answered by id.** The prompt lists the earlier
  findings as `e1`, `e2`, ... with the commit they were made at. A finding
  that is still open carries its earlier id (`Finding.earlier`), and the
  ids the run judges fixed go in `Report.fixed`. The output validator sends
  the report back until every earlier id is either carried by a finding or
  listed as fixed, so a reworded title cannot turn an open finding into a
  false "fixed" plus a new one.
- **Code, not the prompt, stops findings on unchanged pages.** A finding with
  no earlier id is new. The output validator sends it back when neither its
  page nor any of the page's `sources` changed since the previous report's
  commit (`git diff PREV..HEAD`): the agent must drop it or tie it to an
  earlier finding. That is the churn the spike measured, and it is checked in
  code.
- **Which commit.** On a `pull_request` run the checkout is a merge commit
  GitHub builds for that run and never fetches again, so `report.json`
  records the pull request's head commit, which `run --head SHA` takes (the
  action passes `github.event.pull_request.head.sha`; without it, `HEAD`).
  The next run diffs from that head to its own, so commits merged in from
  the base branch open no page to new findings. A full-history checkout
  fetches every branch, so the previous head is there
  (spike:audit-keeps-state/4). A report made before this change has no
  commit and counts as no previous report.
- **Which page a finding is on.** The unchanged-page rule reads the page
  from the finding's claim, which is the page's line; a claim outside `.okf/`
  and `docs/` is not held to the rule.
- **History rewritten.** When the previous report's commit is not in the
  checkout's history (a rebase or force push), the run ignores the previous
  report, says so on stderr and in the summary, and works as today.
- **The comment.** `report.json` records its commit. The comment opens with
  what is fixed, still open and new, lists the fixed findings' titles, and
  marks each still-open finding.

This repository's workflow and the starter template's add the `previous` job.
ADR 0060 gets a Correction.

It worked when a run given a previous report answers every earlier finding
by id, a new finding on a page unchanged since the previous commit is sent
back, the comment shows the delta, and a run with no previous report, or one
whose commit is gone or missing, works as today, and the commit recorded is
the pull request's head, which the next run's checkout has.

## Problems

- P1: Each run forgets the last, so a fix brings new findings on pages that had passed: 5 such findings over 6 runs on pull request #83.

## Goals

- G1: A pull request's audit converges: a fix clears its finding, and a later run raises new findings only on pages that changed since the last report.

## Outcomes

### O1: The agent answers its previous report and is held to it
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `action/agent.py`, `action/prompt.md`, `tests/test_agent.py`
- checked by: tests that `run --previous` lists the earlier findings by id with their commit in the prompt; that the validator sends back a report leaving an earlier id unanswered, and a new finding on a page whose page and sources did not change since that commit, and accepts one on a changed page; that a previous commit missing from history makes the run ignore the report and say so; that `report.json` records the head given by `--head` (or `HEAD`) and the fixed ids; that a previous report with no commit counts as none; that the comment opens with the fixed, still open and new counts and lists the fixed titles; and that a run with no previous report renders as today
- seen by: operator

### O2: The action and workflows fetch the previous report without a token in the audit job
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O1
- touches: `action.yml`, `.github/workflows/knowledge-audit.yml`, `starter/.github/workflows/{% if pr_audit %}knowledge-audit.yml{% endif %}.jinja`, `packages/kmctl/tests/test_action.py`, `tests/scripts/test_workflows.py`, `packages/kmctl/tests/test_starter.py`
- checked by: tests that `agent.py previous --pr N` downloads the linked run's report with a fake gh and writes nothing without a comment or link; that the action's `previous` mode runs it and uploads `previous-report`; that audit mode passes `--previous` only when the artifact arrived, and `--head` with the pull request's head commit; that this repository's workflow and the rendered starter workflow have a `previous` job with `pull-requests: read` and `actions: read`, an audit job that needs it and holds no token; and that every agent command they build parses with the real parser
- seen by: operator

### O3: The docs and ADR 0060 follow
- kind: support
- goal: G1
- fixes: P1
- needs: O1, O2
- touches: `docs/how-to/install-the-plugin-and-the-ci-action.md`, `.okf/decisions/0060-the-ci-agent-only-rereads-the-pages-a-pull-request-changed.md`
- checked by: an eval row that the how-to names the `previous` mode, `actions: read` and the fixed, still open and new delta, and that ADR 0060's last Correction says the reread starts from its previous report
- seen by: operator

## Could invalidate this plan

- 1. Retries: holding the agent to its previous report sends reports back, and a model that cannot meet both rules may exhaust its retries and fail runs that pass today. On the live reports, the findings a previous-aware run would have sent back are the 5 on passed pages (spike:audit-keeps-state/1), one or three per run; each is answered by dropping it or naming an earlier id, which needs no new reading, so the retry budget (5) is not at risk.
