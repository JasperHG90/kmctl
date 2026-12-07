---
type: decision
title: "ADR 0067: Review due compares each page with its own last commit"
description: "kmctl verify is gone and kmctl review due ignores verified entries: a page is due when a source changed after the page's own last commit or its stale_after passed."
tags: [decision]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-30T15:27:15Z
status: stable
sources:
  - resource: "packages/kmctl/src/kmctl/review_due.py"
  - resource: "packages/kmctl/src/kmctl/briefing.py"
---

# ADR 0067: Review due compares each page with its own last commit

## Context

`kmctl review due` listed a concept with no `verified` entry as `unverified`
and compared one that had an entry with its verification commit, so only a
person running `kmctl verify` could clear a page, and nobody did: on this
repository it listed 12 entries, 4 of them `unverified` and 2 `edited after
verification`. The summary was also listed as `concepts changed`, which only
`kmctl summary ack` cleared. The maintainer chose to drop the stamp as items 3
and 4 of the [kmctl structure-only proposal](../proposals/kmctl-structure-only.md).

## Decision

We chose to remove `kmctl verify` and have `kmctl review due` compare every
page, concept or `docs/` page, with its own last commit and ignore `verified`
entries, over keeping a per-page stamp, because a stamp nobody writes leaves
pages on the list for good, while an edit is something the author already makes.

## Consequences

- **A page is due only when a source changed after its last commit or its
  `stale_after` passed;** a committed edit clears it, the `unverified` and
  `edited after verification` reasons are gone, and the summary is never
  listed as `concepts changed` (`kmctl check` still says when it is behind).
- **Trust in a page now comes from `review due`,** so the briefing's lead
  rule became `due-is-a-lead`: a page the list names is a lead to check, and
  a missing `verified` entry no longer is.
- **A page that still holds after its source changed needs an edit to leave
  the list,** which costs more than a stamp did for a page that needs no change.

## Supersedes

- [ADR 0006](0006-staleness-from-okf-fields.md): review due no longer reads `verified` entries, so a page is due only when a source changed after its own last commit or its `stale_after` passed.
- [ADR 0023](0023-kmctl-verify-records-a-person-s-check.md): `kmctl verify` is gone, so no `verified` entry clears a page.
- [ADR 0055](0055-one-verify-for-the-pages-a-branch-made-due.md): its `kmctl verify` of several ids is gone with the verb, while `kmctl review due --base` stays.
- [ADR 0059](0059-kmctl-verify-takes-a-folder-id.md): `kmctl verify` is gone, so it takes no folder id.

## Corrections

- 2026-12-07: review due skips a concept with `status: deprecated`, such as a superseded decision record: it is never listed and gets no notice.
