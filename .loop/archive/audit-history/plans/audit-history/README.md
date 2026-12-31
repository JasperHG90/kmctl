---
type: plan
title: 'Plan: audit-history'
description: Every reread run's artifact holds every earlier report on the pull request since its first audit comment, and the agent gets a compact digest of them, so the latest download has the whole trail.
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

- **The artifact holds the trail.** Both callers pass
  `--previous runner.temp/previous-report/report.json`, the downloaded
  artifact, so `run` reads the previous `history/` from the folder beside
  that file. It copies that `history/` and the previous `report.json` into
  its own `--out/history/` on every path that writes a report (the empty
  report when nothing is in scope too), whether or not the previous report
  loads: one that does not parse, records no commit, or whose commit a force
  push removed is still kept in the trail, though not answered. New files
  are numbered from the highest number already there plus one, with the
  report's commit, or `nocommit` when it records none (`003-a4410f58.json`).
  The action and the workflows already upload the whole folder, and the
  previous job downloads the whole artifact.
- **Since the first comment.** The previous job follows the audit comment's
  run link, so the trail starts at the first run that left a comment; a run
  before it, or one whose publish failed, is still its own artifact in CI.
  That meets the ask: every report stays downloadable, and the newest
  artifact holds the trail since the first comment.
- **The agent gets a digest, not the reports.** Besides answering the last
  report's findings by id, as today, the prompt gets a short history: per
  earlier run, its commit and each finding's severity, title and page, and
  which were fixed, capped at 60 lines in code (oldest runs dropped first, and the newest
  run's own lines cut at the cap if it alone runs over). The model judges
  whether a finding has come back from the fixed titles the digest gives;
  code does no title matching. The full reports stay in the artifact.
- **The comment** says how many earlier runs the trail holds, from a
  `history_count` field `run` sets on the report.

It worked when a run given a previous artifact with a history writes every
earlier report into its own `history/`, the prompt carries a digest of all of
them within the cap and no full report text, and the first run writes an
empty history.

## Problems

- P1: Each run's artifact holds only its own report and the agent reads only the last one, so the trail of a pull request's audits is spread over every run and a fixed finding that returns looks new.

## Goals

- G1: The newest audit artifact of a pull request holds every report since its first audit comment, and the agent sees the whole trail in compact form.

## Outcomes

### O1: run carries the history into its artifact
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `action/agent.py`, `tests/test_agent.py`
- checked by: tests that `run --previous` copies the history beside the previous report and the report itself into `--out/history/`, numbered from the highest existing number with the commit or `nocommit`; that it does so on the empty-scope path and when the previous report is ignored (no commit, or a commit gone); that a run without `--previous` writes an empty `history/`; and that an earlier report that does not parse is copied but left out of the digest
- seen by: operator

### O2: The agent gets a compact digest of every earlier report
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O1
- touches: `action/agent.py`, `action/prompt.md`, `tests/test_agent.py`
- checked by: tests that the prompt carries one digest block per earlier run with its commit and each finding's severity, title and page and the fixed ones, holds no finding's summary, fix or citations, and stays within the 60-line cap by dropping the oldest runs first and cutting the newest run's lines when it alone runs over; and that the comment names how many earlier runs the trail holds from `history_count`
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
