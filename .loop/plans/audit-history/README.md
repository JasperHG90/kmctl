---
type: plan
title: 'Plan: audit-history'
description: Every reread run's artifact holds every earlier report on the pull request, and the agent gets a compact digest of them, so the latest download has the whole trail and a fixed finding that returns is seen as returning.
slug: audit-history
depends_on: [audit-required-status]
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-28T09:38:23+00:00'
---

# audit-history

Relayed from: none

## Intent

The operator, 2026-11-28: "All reports should be in CI for download. Earlier
reports should only be fed to agent in compacted form, so not the whole
report."

Today each run's `agent-report` artifact holds only that run's report, and
the agent reads only the previous report (`run --previous`). Pull request #83
has had 9 successful audit runs (7 on `pull_request`, 2 dispatched); to see
its trail a reader must open 9 runs, and the agent cannot tell that a finding
fixed two runs ago has come back.

- **The artifact holds the trail.** With `--previous`, `run` copies the
  previous artifact's `history/` folder and the previous `report.json` into
  its own `--out` folder's `history/`, named in run order with the commit
  (`003-a4410f58.json`). The action and the workflows already upload the
  whole folder, so the newest `agent-report` artifact holds every report the
  pull request has had, and the previous job already downloads the whole
  artifact.
- **The agent gets a digest, not the reports.** Besides answering the last
  report's findings by id, as today, the prompt gets a short history: per
  earlier run, its commit and each finding's severity, title and page, and
  which were fixed, capped at 60 lines (oldest runs dropped first). A new finding whose title matches an earlier fixed one is marked
  as returning in its summary. The full reports stay in the artifact.
- **The comment** says how many earlier runs the trail holds.

It worked when a run given a previous artifact with a history writes every
earlier report into its own `history/`, the prompt carries a digest of all of
them within the cap and no full report text, and the first run writes an
empty history.

## Problems

- P1: Each run's artifact holds only its own report and the agent reads only the last one, so the trail of a pull request's audits is spread over every run and a fixed finding that returns looks new.

## Goals

- G1: The newest audit artifact of a pull request holds every report it has had, and the agent sees the whole trail in compact form.

## Outcomes

### O1: run carries the history into its artifact
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `action/agent.py`, `tests/test_agent.py`
- checked by: tests that `run --previous` copies the previous artifact's `history/` and the previous report into `--out/history/` in run order named with the commit, that a run without `--previous` writes an empty `history/`, and that an earlier report that does not parse is copied but left out of the digest
- seen by: operator

### O2: The agent gets a compact digest of every earlier report
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O1
- touches: `action/agent.py`, `action/prompt.md`, `tests/test_agent.py`
- checked by: tests that the prompt carries one digest block per earlier run with its commit and each finding's severity, title and page and the fixed ones, holds no finding's summary, fix or citations, and stays within the line cap by dropping the oldest runs first; and that the comment names how many earlier runs the trail holds
- seen by: operator

### O3: The docs follow
- kind: support
- goal: G1
- fixes: P1
- needs: O1, O2
- touches: `docs/how-to/install-the-plugin-and-the-ci-action.md`, `docs/tutorials/audit-your-repository-with-the-agent.md`
- checked by: an eval row that the how-to says the artifact's `history/` holds every earlier report and the agent gets a digest, and the tutorial's artifact list names `history/`
- seen by: operator

## Could invalidate this plan

- 1. Size: a long-lived pull request's history could make the artifact or the digest too large. spike:audit-history/1 settled it: #83's 9 reports are 7 to 17 KB (106 KB in all), so 100 runs would be 1.7 MB; a digest of all 9 is 41 lines, and the cap is 60 lines, dropping the oldest runs first.
