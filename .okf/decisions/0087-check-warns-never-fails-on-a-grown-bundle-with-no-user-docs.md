---
type: decision
title: "ADR 0087: Check warns, never fails, on a grown bundle with no user docs"
description: "kmctl check warns when .okf/ holds concepts beyond what init writes and no Diataxis folder holds a page, and exits 0 unless --strict."
tags: [decision]
generated:
  by: process:kmctl/1.2.0
  at: 2026-12-06T16:23:56Z
status: stable
sources:
  - resource: "packages/kmctl/src/kmctl/checks.py"
  - resource: "packages/kmctl/src/kmctl/docs_index.py"
related:
  - /decisions/0022-docs-pages-carry-optional-okf-front-matter-and-generated-folder-indexes.md
  - /decisions/0086-a-change-to-what-a-user-sees-carries-its-docs-page-in-the-same-change.md
verified:
  - by: human:JasperHG90
    at: 2026-12-06T16:42:53Z
---

# ADR 0087: Check warns, never fails, on a grown bundle with no user docs

## Context

`kmctl check` passed a repository whose `.okf/` held 96 concepts and whose
`docs/` held no page in a Diataxis folder. Nothing in check looks at whether
`docs/` has content: Diataxis folders arrive with their first page, so zero
folders is a valid state (issue #135). The block and briefing now give the
docs duty (ADR 0086), but nothing shows when a repository never started.

### Who this affects

People and agents who run `kmctl check` or read its output in CI, and
repositories that run it with `--strict`.

## Decision

`kmctl check` warns, under the check name `docs-empty`, when `.okf/` holds a
concept beyond what `kmctl init` writes and no Diataxis folder under `docs/`
holds a page. It never fails for it. Not every project has users who need
pages, so a failure would push teams to write pages nobody reads. We
rejected requiring the four folders, which fights the rule that a folder
arrives with its first page, and the issue's first idea of warning only when
loose pages exist, which stays silent on a `docs/` with nothing in it.

- `check` **MUST** report `docs-empty` as a warning and exit 0 for it without
  `--strict`.
- `check` **MUST NOT** warn on a repository holding only what `kmctl init`
  writes, or once one Diataxis page exists.
- The briefing's setup line and `check` **MUST** read the same function,
  `docs_unstarted`, so they agree.

## Consequences

### What becomes easier

- A repository whose docs side never started shows up in every check run and
  in the session briefing.

### What becomes harder

- A repository that runs `kmctl check --strict` fails on the warning until it
  writes a page, as `--strict` does for every warning.
- A project with no users sees the warning on every run.

### Risks we accept

- The warning is the first one about how much content a folder holds; teams
  may read it as a demand to write pages they do not need.

## Revisit when

- Teams with no user-facing surface ask to turn the warning off.
- A check that compares a change with its docs page replaces this signal.
