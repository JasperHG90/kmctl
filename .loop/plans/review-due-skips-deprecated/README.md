---
type: plan
title: 'Plan: review-due-skips-deprecated'
description: kmctl's review_due skips a concept whose status is deprecated, so superseded decision records are never listed as due.
tags:
- plan
generated:
  by: process:loopctl/3.1.0
  at: '2026-12-07T12:49:45+00:00'
slug: review-due-skips-deprecated
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# review-due-skips-deprecated

Relayed from: none

## Intent

`review_due` (`packages/kmctl/src/kmctl/review_due.py`) lists a concept as due
when a source changed after its last commit or its `stale_after` passed. It
never reads `status`, so a superseded decision record, which is closed and
should never be reviewed against code that moved on, shows up like a live one.

Measured on this repository today: `review_due` lists 51 decision records as
due, 16 of them deprecated (0016, 0018, 0019, 0021, 0024, 0027, 0028, 0048,
0049, 0050, 0052, 0054, 0055, 0056, 0058, 0059), and 3 of its 6 notices are
about deprecated records (0055 and 0059 name a source that no longer exists).
The change removes all 16 entries and those notices.

After this ticket, `_page` skips any `.okf/` concept with `status:
deprecated`: no entry and no notice, with or without a base. A deprecated
concept is closed whatever its kind, so the rule is on status, not on the
decisions folder. docs/ pages carry no status and are unchanged. The
outcome that shows it worked: on this repository, `review_due` lists no
deprecated record and every live record it listed before.

## Problems

- P1: review_due lists deprecated concepts as due (16 of 51 decision records here), and notices about their sources, though a superseded record is never reviewed again.

## Goals

- G1: review_due lists only concepts someone should review: never a deprecated one.

## Outcomes

### O1: review_due skips a concept whose status is deprecated
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/review_due.py`, `packages/kmctl/tests/test_review_due.py`, `docs/reference/mcp-tools.md`, `packages/kmctl/src/kmctl/mcp_server.py`
- checked by: tests that a deprecated concept with a changed source and a passed stale_after is neither due nor noticed, with and without base, while a stable one with the same front matter is due
- seen by: operator

## Could invalidate this plan

- none
