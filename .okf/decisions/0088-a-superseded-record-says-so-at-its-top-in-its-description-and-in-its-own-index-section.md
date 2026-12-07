---
type: decision
title: "ADR 0088: A superseded record says so at its top, in its description and in its own index section"
description: "A superseded decision carries a superseded-by line under its title and a description that starts with it, and the decisions index lists it under Superseded."
tags: [decision]
generated:
  by: process:kmctl/1.3.0
  at: 2026-12-07T11:37:46Z
status: stable
sources:
  - resource: "packages/kmctl/src/kmctl/supersede.py"
  - resource: "packages/kmctl/src/kmctl/checks.py"
related:
  - /decisions/0071-a-decision-record-is-for-a-choice-that-changes-how-the-team-builds.md
verified:
  - by: human:JasperHG90
    at: 2026-12-07T11:53:35Z
---

# ADR 0088: A superseded record says so at its top, in its description and in its own index section

## Context

Agents keep acting on superseded decision records. 25 of this repository's
85 records are deprecated, and each said so only in a line at its end, after
a body that 8 of them open with `- Status: Accepted`. The index listed them
among the live ones. okf's `search_concepts`, which kmctl does not own, often lists a
superseded record above its replacement; its card shows the title, the
description and `status`, and kmctl writes the description.

### Who this affects

Agents and people who read decision records, search results or the
decisions index, and anyone who runs `kmctl check --fix` or `supersede`.

## Decision

A superseded record says so where a reader starts: in a line directly under
its title, at the start of its description, and in its own section of the
decisions index. We chose this because readers and search cards stop early,
and the end of a record is the last place they look. We prefer it over a
line at the end alone, which readers miss, over a new front matter field,
which okf's search card and `read_concept` do not show, and over hiding
deprecated records in search, which is okf-skills' code, not kmctl's.

- The `supersede` tool **MUST** write
  `> Superseded by [ADR N](file) on YYYY-MM-DD.` directly under the old
  record's `#` title, or for a part
  `> The <part> is superseded by [ADR N](file) on YYYY-MM-DD.`.
- The `supersede` tool **MUST** start a wholly superseded record's
  `description` with "Superseded by ADR N.", once.
- `kmctl check --fix` **MUST** add the top line and the description prefix to
  a deprecated record that names its replacement only at its end, keep that
  old line, and change nothing on a second run.
- kmctl's tools **MAY** add these marks to an accepted record; adding a line
  or editing front matter is not a rewrite of its text.
- `kmctl check --fix` **MUST** list deprecated records under `## Superseded`,
  after the live ones, in each decisions index; `kmctl check` **MUST NOT**
  fail an index for its order.

## Consequences

### What becomes easier

- A reader who opens a superseded record learns it before reading its body.
- A search card says "Superseded by ADR N." even while okf ranks it first.
- The index shows the live decisions apart from the replaced ones.

### What becomes harder

- An accepted record now gains lines from tools, so "keeps its text" means
  no existing line changes, not that the file never changes.

### Risks we accept

- Search order stays wrong until okf-skills ranks deprecated concepts after
  live ones.

## Revisit when

- okf-skills ranks or hides deprecated concepts itself, so the description
  prefix adds nothing.
- The supersession link moves into front matter that okf's search card shows.
