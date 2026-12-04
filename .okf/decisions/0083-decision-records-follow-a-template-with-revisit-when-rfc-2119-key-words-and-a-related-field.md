---
type: decision
title: "ADR 0083: Decision records follow a template with Revisit when, RFC 2119 key words and a related field"
description: "New decision records follow a fixed template with RFC 2119 key words, Revisit when and a related field, aiming for 500 words."
tags: [decision]
generated:
  by: process:kmctl/1.0.0
  at: 2026-12-04T08:17:22Z
status: stable
sources:
  - resource: "packages/kmctl/src/kmctl/kinds.py"
  - resource: "packages/kmctl/src/kmctl/accept.py"
  - resource: "packages/kmctl/src/kmctl/checks.py"
  - resource: "packages/kmctl/src/kmctl/mv.py"
related:
  - /decisions/0073-new-decision-records-are-short-plain-and-capped-in-length.md
  - /decisions/0071-a-decision-record-is-for-a-choice-that-changes-how-the-team-builds.md
  - /decisions/0027-the-bundle-opens-with-a-summary-that-kmctl-keeps-in-step.md
  - /prototypes/decision-length/README.md
verified:
  - by: human:JasperHG90
    at: 2026-12-04T10:06:16Z
---

# ADR 0083: Decision records follow a template with Revisit when, RFC 2119 key words and a related field

## Context

ADR 0073 cut new decision records to three short sections and warned past
200 words. People read them, but they lost what a later reader needs: what
a choice costs and when to look at it again. Requirements read like
suggestions, and links to related records sat in prose that nothing checked.

### Who this affects

Everyone who writes or reviews a decision record with kmctl, and the agents
that draft records for them.

## Decision

We decided that new records follow a fixed template: Context with Who this
affects, Decision, Consequences in three subsections, and Revisit when.
Related ADRs, proposals and prototypes go in a new front matter field,
`related`, which this record names as a kmctl extension, as invariant I4
requires.

We made this choice because the short shape dropped context and costs, and
nothing checked the links between records.

We prefer it over ADR 0073's shape because three sentences cannot carry a
choice's costs. We prefer a field over a body section because `kmctl check`
can resolve each entry and `mv` can rewrite it; OKF's `sources` would make
`review_due` flag a record whenever a related page changed.

- A record **MUST** write each requirement with an RFC 2119 key word in bold
  capitals, read as RFC 8174 reads them.
- A record **SHOULD** stay under 500 words; `kmctl check` warns when a
  record a change adds goes past 500 and again past 700.
- Each `related` entry **MUST** be a path from `.okf/` with a leading `/`.

## Consequences

### What becomes easier

- A reader gets a choice's context, costs and risks from the record alone.
- **MUST** and **SHOULD** show how hard a rule is.
- `kmctl check` fails a `related` entry that names nothing, and `mv` keeps
  entries current when a concept moves.

### What becomes harder

- A record takes longer to write than a 200-word one.
- Older records keep three sections, so the bundle holds two shapes.
- okf's graph tools draw edges from body links and `sources` only, so they
  do not show `related`.

### Risks we accept

- Writers may pad toward 500 words; only the template comments push back.
- `related` is outside OKF v0.2, so other OKF tools ignore it.

## Revisit when

- Readers say records are too long again, or many reach the 700-word
  warning.
- OKF adds its own field for related concepts.

## Supersedes

- The short shape and length caps of [ADR 0073](0073-new-decision-records-are-short-plain-and-capped-in-length.md): new records follow a fuller template with Revisit when, RFC 2119 key words, a related field and a 500-word target.
