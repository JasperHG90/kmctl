---
type: decision
title: "ADR 0086: A change to what a user sees carries its docs page in the same change"
description: "An agent writes or updates a Diataxis docs page in the same change when it alters what a user sees; internal changes need none."
tags: [decision]
generated:
  by: process:kmctl/1.2.0
  at: 2026-12-06T16:23:56Z
status: stable
sources:
  - resource: "packages/kmctl/src/kmctl/scaffold.py"
  - resource: "packages/kmctl/src/kmctl/briefing.py"
  - resource: "packages/kmctl/apm/.apm/skills/write-docs/SKILL.md"
  - resource: "packages/kmctl/apm/claude/.apm/instructions/docs-layout.instructions.md"
related:
  - /decisions/0022-docs-pages-carry-optional-okf-front-matter-and-generated-folder-indexes.md
  - /decisions/0027-the-bundle-opens-with-a-summary-that-kmctl-keeps-in-step.md
verified:
  - by: human:JasperHG90
    at: 2026-12-06T16:42:52Z
---

# ADR 0086: A change to what a user sees carries its docs page in the same change

## Context

kmctl stated the split between `docs/` (people who use a project) and
`.okf/` (people who work on it) three times, but never gave anyone the duty
to fill `docs/`. Duty 4 of the agent-file block said a page "may carry"
front matter, the briefing named no docs verb, the write-docs skill fired
only on a request, and the docs-layout rule loaded only on docs paths. A
downstream repository built 96 `.okf/` concepts while `docs/` held no
Diataxis page, and nothing objected (issue #135).

### Who this affects

Agents working in any repository kmctl sets up, and the people who use those
projects and read their `docs/`.

## Decision

A change that alters what someone using the project sees carries its
`docs/` page in the same change, and the agent-file block, the briefing and
the write-docs skill each say so. We chose these carriers because they are
always loaded or selected by the work itself. We rejected a rule scoped to
source globs: guessed globs miss real layouts such as `packages/*/src`, and
`**` would only repeat the block. We also rejected starter pages from
`kmctl init`, since an empty tutorial describes nothing that exists.

- Duty 4 of the agent-file block **MUST** name the trigger (a command,
  option, API, config key, action input, error message or other behaviour a
  user sees), the `new` tool with kind `doc`, and that internal changes need
  no page.
- The briefing's Verbs line **MUST** name `new` kind `doc`, the four Diataxis
  types and the trigger.
- The write-docs skill's description **MUST** name the user-facing change
  before the request.
- A skill **MAY** give a hand-written `metadata.summary`, which the briefing
  shows instead of a clipped description.
- An agent **MUST NOT** write a docs page for an internal change.

## Consequences

### What becomes easier

- An agent learns the docs duty in every session, not only when it touches
  `docs/`.
- A repository's user docs grow with its interface instead of after it.

### What becomes harder

- Existing repositories get the new block only when someone runs
  `kmctl init` again; the release notes say so.
- The briefing has less room left under its 500-token budget.

### Risks we accept

- "What a user sees" is a judgement; an agent may write a page for a change
  nobody needed documented, or skip one that needed it.

## Revisit when

- Agents still leave user-facing changes without pages, which would argue
  for a check that compares a change with its docs.
- The briefing budget forces the docs clause out.
