---
type: plan
title: 'Plan: audit-severity-threshold'
description: The pull request reread rates a page the code contradicts as high and its comment shows findings down to low, so real mistakes reach the author; and the three mistakes its first live run found are fixed.
slug: audit-severity-threshold
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T15:01:24+00:00'
---

# audit-severity-threshold

Relayed from: none

## Intent

The first live run of the pull request reread (ADR 0060) on pull request #83,
run 46016947512, found three real mistakes, and its comment said "The latest
run found nothing at or above high", so the author saw none of them. Two
causes stack:

- The agent's severity rubric, in `SYSTEM_PROMPT` in `action/agent.py`, was
  written for the old whole-repository audits. It never says that a page
  stating something the code contradicts is high, so the agent rated "ADR
  0057's Correction names an audit and an AUDITS list the action no longer
  has" medium and a wrong reason in the tutorial low.
- Publish posts only at or above `min_severity`, which defaults to `high` in
  `action.yml` and `agent.py publish`, and this repository's workflow passes
  `--min-severity high`. That fit a weekly issue over the whole repository;
  on a pull request comment scoped to the pages the change touched, it hides
  every finding that is not high.

Measured on that run: 3 findings (1 medium, 2 low), 0 shown. With the
threshold at `low`, all 3 would have been shown.

The fix: a rubric where high is a claim the code contradicts, medium is
probably wrong or not checkable, low is wording or a minor slip, and info
needs no fix; `min_severity` defaults to `low` in the action, the script and
this repository's workflow. And the three findings get fixed: a Correction on
ADR 0057 (the shipped audits, `okf-vs-change`, `AUDITS` and `action/prompts/`
are gone), a Correction on ADR 0060 (the comment's threshold), and the
tutorial's wording on why ADR 0046 is in scope.

It worked when a report with only low findings posts a comment with them by
default, the rubric names a contradicted claim as high, the three pages
no longer say what the run found, and no page still states the old default
(`docs/how-to/install-the-plugin-and-the-ci-action.md`,
`.okf/architecture/overview.md`) or the old rubric (the tutorial). ADR
0017's mention of `high` sits in an old Correction about the issue era and
stays as history.

## Problems

- P1: The pull request comment hides every finding below high, so the first live run's 3 real findings reached nobody.
- P2: The severity rubric does not rate a page the code contradicts as high, so the agent under-rates the findings that matter most.
- P3: ADR 0057, ADR 0060 and the agent tutorial each say something the code contradicts, as the first live run found.

## Goals

- G1: The author of a pull request sees every real finding the reread makes about the pages their change touched.

## Outcomes

### O1: The comment shows findings down to low by default
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `action.yml`, `action/agent.py`, `.github/workflows/knowledge-audit.yml`, `tests/test_agent.py`, `packages/kmctl/tests/test_action.py`, `tests/scripts/test_workflows.py`, `docs/how-to/install-the-plugin-and-the-ci-action.md`, `.okf/architecture/overview.md`
- checked by: a test that `publish` with a report of only low findings and no `--min-severity` posts a comment listing them; that `action.yml`'s `min_severity` default is `low`; that this repository's workflow passes no `--min-severity high`; an eval row that no live page says the default is high or that the comment posts only when a finding is high
- seen by: operator

### O2: The rubric rates a contradicted claim high
- kind: behaviour
- goal: G1
- fixes: P2
- needs: none
- touches: `action/agent.py`, `tests/test_agent.py`, `docs/tutorials/audit-your-repository-with-the-agent.md`
- checked by: a test that the system prompt says a claim the code contradicts is high, and an eval row that the tutorial's rubric says so too; it, keeps medium for probably wrong or not checkable
- seen by: operator

### O3: The three pages the run flagged are fixed
- kind: support
- goal: G1
- fixes: P3
- needs: O1
- touches: `.okf/decisions/0057-the-audit-runs-on-a-pull-request-and-comments-on-the-decisions-it-may-have-outdated.md`, `.okf/decisions/0060-the-ci-agent-only-rereads-the-pages-a-pull-request-changed.md`, `docs/tutorials/audit-your-repository-with-the-agent.md`
- checked by: eval rows that grep ADR 0057 and ADR 0060 for a new dated Correction naming what it fixes, and the tutorial for the folder-source reason
- seen by: operator

## Could invalidate this plan

- 1. Noise: at `low`, the comment may fill with trivia on every push, and authors stop reading it. spike:audit-severity-threshold/1 settled it on what exists: over the 4 live pull request runs, a comment at `low` would hold 6, 3, 1 and 3 findings, against 1, 0, 0 and 0 at `high`. Four runs is a small sample, so the threshold stays an input (`min_severity`) a repository can raise.
