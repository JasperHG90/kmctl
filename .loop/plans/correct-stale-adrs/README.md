---
type: plan
title: 'Plan: correct-stale-adrs'
description: Give each decision record that review_due listed and that states a false fact a dated Corrections line, drop ADR 0035's deleted sources, and fix the hook comments about --fix.
tags:
- plan
generated:
  by: process:loopctl/3.1.0
  at: '2026-12-07T15:34:04+00:00'
slug: correct-stale-adrs
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# correct-stale-adrs

Relayed from: none

## Intent

A review of the 42 pages `review_due` listed on main after v1.4.0 (three
read-only agents, each claim checked against the code) found 33 that hold and
7 accepted decision records that state something now false: ADR 0035, 0047,
0051, 0068, 0069, 0070 and 0072. ADR 0025 names an old test path. None needs
a superseding record: no decision changed, only facts (verbs renamed, a file
moved or deleted, a behaviour that grew). ADR 0085 already supersedes the
parts of 0035 it replaced; the release-notes part of 0035 still holds.

Accepted records keep their text (okf-bundle rule), so each gets a dated
`- 2026-12-07: ...` line under `## Corrections` (added when missing). 0035
also names three deleted files in `sources`, which makes `review_due` notice it
on every run; they come out of its front matter, which `check_rewrites` does
not compare. The `--fix` comments in `.pre-commit-hooks.yaml` and
`starter/.pre-commit-config.yaml.jinja` leave out that `--fix` now writes the
`.okf/` indexes and marks superseded records.

The outcome that shows it worked: each of the 8 records carries a 2026-12-07
correction, `review_due` gives no notice for 0035, and `kmctl check` and
strict OKF validation pass with no rewrite reported.

## Problems

- P1: Seven accepted decision records (0035, 0047, 0051, 0068, 0069, 0070, 0072) and 0025's test path state facts the code no longer bears out, and 0035 names three deleted files as sources.
- P2: The pre-commit hook comments describe less than kmctl check --fix now writes.

## Goals

- G1: Every decision record review_due listed either holds or says, in a dated correction, what changed.

## Outcomes

### O1: The eight records carry dated corrections and 0035 names only live sources
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `.okf/decisions/0025-the-starter-template-lives-in-kmctl-and-shares-its-release-tags.md`, `.okf/decisions/0035-kmctl-s-repository-answers-and-triages-with-hermes.md`, `.okf/decisions/0047-unrecorded-decisions-are-listed-by-kmctl-and-judged-by-a-skill-that-only-reports.md`, `.okf/decisions/0051-kmctl-init-sets-a-union-merge-for-the-log-and-the-indexes.md`, `.okf/decisions/0068-accepting-a-draft-decision-names-the-person.md`, `.okf/decisions/0069-the-summary-is-best-effort-with-no-ack-and-no-freshness-check.md`, `.okf/decisions/0070-review-due-runs-on-demand-not-in-the-briefing-or-ci.md`, `.okf/decisions/0072-a-pull-request-fails-only-on-the-drafts-it-adds-and-its-author-accepts-them-by-commit-suggestion.md`
- checked by: a grep for a 2026-12-07 correction in each, review_due giving no notice for 0035, and kmctl check --base origin/main reporting no rewrite
- seen by: operator

### O2: The hook comments say what --fix writes
- kind: support
- goal: G1
- fixes: P2
- needs: none
- touches: `.pre-commit-hooks.yaml`, `starter/.pre-commit-config.yaml.jinja`
- checked by: the starter tests and kmctl check passing
- seen by: operator

## Could invalidate this plan

- none
