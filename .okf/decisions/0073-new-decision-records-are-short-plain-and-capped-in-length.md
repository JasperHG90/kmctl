---
type: decision
title: "ADR 0073: New decision records are short, plain and capped in length"
description: "New decision records take a short fixed shape in plain words, and kmctl check caps the length of the records a change adds."
tags: [decision]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-30T21:05:51Z
status: stable
sources:
  - resource: "packages/kmctl/src/kmctl/kinds.py"
  - resource: "packages/kmctl/src/kmctl/checks.py"
---

# ADR 0073: New decision records are short, plain and capped in length

## Context

Users said decision records are too long to read. This repository's 65
records had a median body of 516 words, and 49 ran past 400
([decision length](../prototypes/decision-length/README.md)). Nothing told a
writer how a record should read or how long it may be.

## Decision

We chose a fixed short shape with length caps on new records over a style
guide alone because a cap that `kmctl check` enforces catches a long record
before it merges.

Also rejected: caps on every record, because nearly every existing record
would fail; a dated `## Correction` heading per fix, as
[ADR 0071](0071-a-decision-record-is-for-a-choice-that-changes-how-the-team-builds.md)
had it, because old records end in a pile of headings.

## Consequences

- `kmctl new decision` writes the shape with a comment per section, and the
  `okf-bundle` rule states the plain-language rule.
- `kmctl check` warns over 200 body words or a 25-word description and fails
  over 400 or 40, for records a change adds; the CI action passes `--base`
  on every pull request.
- A stale fact gets a dated line under one `## Corrections` section; old
  dated headings still pass.

## Corrections

- 2026-12-04: the short shape and length caps are superseded by [ADR 0083](0083-decision-records-follow-a-template-with-revisit-when-rfc-2119-key-words-and-a-related-field.md).
