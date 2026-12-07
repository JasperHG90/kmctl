---
type: decision
title: "ADR 0006: Staleness comes from OKF's own fields; a covers field is out of scope"
description: "Superseded by ADR 0067. kmctl decides what is due for review from stale_after, verified and sources, which OKF v0.2 already defines; a field mapping concepts to code paths is deferred."
generated:
  by: claude-opus/5.5
  at: 2026-10-15
tags: [adr, decision]
status: deprecated
verified:
  - by: human:jasper
    at: 2026-11-27T09:48:51Z
  - by: human:jasper
    at: 2026-11-27T20:41:20Z
---

# ADR 0006: Staleness comes from OKF's own fields; a covers field is out of scope

> Superseded by [ADR 0067](0067-review-due-compares-each-page-with-its-own-last-commit.md) on 2026-11-30.

- Status: Accepted
- Date: 2026-10-15

## Context

To list what is due for review, kmctl needs a signal. OKF v0.2 defines
stale_after (a date), verified (who confirmed a concept and when) and
sources (what it was written from). A covers field mapping a concept to the
code it describes would give a sharper signal; the spec allows extension
fields.

## Decision

Use only the spec's fields for now: due when stale_after has passed, when a
concept has no verified entry, or when a file in its sources changed in git
after its last verified date.

Rejected for now:

- A covers extension field. It needs every concept tagged, and the operator
  wants to keep this simple. Revisit if the spec's fields prove too blunt.

## Correction, 2026-10-15

The record had no Consequences section; this adds it.

### Consequences

- `kmctl review due` needs no extra field, so it works on any OKF v0.2
  bundle as it is.
- A concept with no `verified` entry is always due, so every concept an
  agent writes is due until a person verifies it. Handoffs are the
  exception: they are due only once their `stale_after` has passed.
- The source-changed reason needs full git history; in a shallow clone or
  outside git it is skipped with a note.
- A code change to a file not listed in a concept's `sources` flags
  nothing.

## Correction, 2026-10-19

"Changed in git after its last verified date" now means after the commit
that holds the newest `verified` entry, not after its date, and a concept is
also due when its own text changed after that commit outside `verified` and
`stale_after` (`edited after verification`).
[ADR 0032](0032-kmctl-review-due-decides-by-commit-order.md) records why: a
squash or rebase merge dates its commits at merge time. The rule still uses
only OKF's own fields.

## Correction, 2026-11-30

Superseded by [ADR 0067](0067-review-due-compares-each-page-with-its-own-last-commit.md).
