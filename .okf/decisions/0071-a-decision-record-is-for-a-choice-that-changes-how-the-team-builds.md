---
type: decision
title: "ADR 0071: A decision record is for a choice that changes how the team builds"
description: "Record a team-level choice about process, architecture, conventions or the toolchain, not a detail inside one, unless a test or lint enforces it."
tags: [decision]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-30T18:41:45Z
status: stable
sources:
  - resource: "packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md"
  - resource: "packages/kmctl/src/kmctl/scaffold.py"
  - resource: "packages/kmctl/src/kmctl/checks.py"
verified:
  - by: human:JasperHG90
    at: 2026-12-01T11:38:01Z
---

# ADR 0071: A decision record is for a choice that changes how the team builds

## Context

[ADR 0011](0011-kmctl-init-writes-knowledge-rules-and-a-claude-md-block-for-claude-code.md)'s
CLAUDE.md block told agents to record each choice as a decision, so product
features and code-level detail became records: 15 of the 30 records in
[the decision-gaps sample](../prototypes/decision-gaps/README.md) are
features or a lint. Accepted records were also rewritten or grew long
Correction sections: 97 across 35 of 61 records here, most for a moved path,
a count or a pinned SHA. A first bar exempted any choice that code already
enforced. After the epic's rules, that bar among them, bar recall in
[the decision-quality measurement](../prototypes/decision-quality/README.md)
fell from 0.96 to 0.64 for reasons not yet known; one untested reading is
that a writer takes a file that only holds a choice for that code.

## Decision

We chose to record a choice that changes how the team builds software, at
the level of the choice ("we use prek", not "we add a pytest hook to prek"),
even when a file holds it, unless a check (a test or a lint that fails when
someone breaks it) enforces it, over recording each choice, because a
feature is described by its code, tests and docs, a record nobody needs
hides the ones that matter, and a file that holds a choice does not say why.

Also rejected: letting a record be edited to fit a pull request, because it
then no longer says what was decided at the time.

## Consequences

- The bar is stated word for word in the okf-bundle rule, the
  CLAUDE.md block, the decision-gaps judge and the how-to; procedure goes
  into a skill and a code-level rule into a lint.
- An accepted record keeps its text: a stale fact gets a dated
  `## Correction, YYYY-MM-DD` section with one line per stale fact, and a
  changed decision a superseding record. `kmctl check --base` warns, without
  failing, when a branch changes an accepted record's existing lines.
- Fewer records get written. Its old answers, rescored under the first bar (the
  judge was not rerun), find 14 of 15 real decisions but only 36% precision,
  so the decision-gaps skill needs the bar in its judge before it is worth
  running again.

## Corrections

- 2026-12-04: a stale fact gets a dated line under one `## Corrections` section, not a `## Correction, YYYY-MM-DD` section; old dated headings still pass.
