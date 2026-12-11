---
type: decision
title: "ADR 0068: Accepting a draft decision names the person"
description: "kmctl decision accept writes status stable and a verified entry naming the person through one library function, with --by defaulting to the gh login, and writes no log line."
tags: [decision]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-30T15:27:16Z
status: stable
sources:
  - resource: "packages/kmctl/src/kmctl/accept.py"
  - resource: "packages/kmctl/src/kmctl/verified.py"
---

# ADR 0068: Accepting a draft decision names the person

## Context

`kmctl decision accept` set a draft's `status` to `stable` and, until
[ADR 0066](0066-kmctl-writes-nothing-to-the-log.md), appended a log line, so
once the log writes went no page said who accepted a decision. With
`kmctl verify` gone ([ADR 0067](0067-review-due-compares-each-page-with-its-own-last-commit.md)),
accepting a decision is the one point where a person says yes to a page.

## Decision

We chose to have `kmctl decision accept` write `status: stable` and one
`verified` entry `{by: human:<id>, at}` through one library function,
`kmctl.accept.accept`, with `--by` defaulting to `human:` and the
`gh api user` login, over a log line or the git author, because the record
itself then names the person and every way to accept a decision writes the
same entry.

## Consequences

- **Every accepted decision names who accepted it and when,** in its own
  front matter, and no log line is written; the CLI refuses with the `--by`
  fix when `gh` gives no login.
- **What stays of ADR 0050:** only a person accepts a draft, CI never does,
  and drafts are settled before review through `kmctl check --no-drafts` and
  the action's `drafts` input, until `kmctl-accept-by-suggestion` changes it.
- **A record accepted after a source changed leaves `review due`,** because
  accepting edits the record; ADR 0052's special case for the `status` line
  is no longer needed.

## Supersedes

- [ADR 0050](0050-drafts-are-settled-before-review-and-only-a-person-accepts-one.md): accept names the person in a `verified` entry instead of a log line.
- [ADR 0052](0052-accepting-a-draft-does-not-make-a-verified-record-due.md): accepting edits the record, so it leaves review due without a special case for the `status` line.

## Corrections

- 2026-11-30: The draft check fails a pull request only on the drafts it adds, and a draft is also accepted by Commit suggestion; see [ADR 0072](0072-a-pull-request-fails-only-on-the-drafts-it-adds-and-its-author-accepts-them-by-commit-suggestion.md).
- 2026-12-04: accept also takes a record that is not a draft but whose `verified` names no person: it adds the `verified` entry and keeps the status; only a draft's status becomes `stable`. See [ADR 0084](0084-an-agent-runs-kmctl-accept-when-no-dialog-can-ask-and-ci-catches-a-record-nobody-accepted.md).
- 2026-12-07: the verb is `kmctl accept N`; there is no `kmctl decision accept`. Accept also removes every HTML comment outside code from the body, such as the writing tips `new` leaves, and `kmctl check` fails a written record a change adds that still holds one (check `decision-comment`).
