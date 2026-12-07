---
type: decision
title: "ADR 0072: A pull request fails only on the drafts it adds, and its author accepts them by Commit suggestion"
description: "kmctl check --no-drafts --base fails only on draft decisions whose file the branch adds, and the CI action's suggest mode posts a Commit suggestion that accepts each one as the pull request's author."
tags: [decision]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-30T19:54:16Z
status: stable
sources:
  - resource: "packages/kmctl/src/kmctl/checks.py"
  - resource: "packages/kmctl/src/kmctl/accept.py"
  - resource: "action/agent.py"
  - resource: "action/knowledge-ci.sh"
---

# ADR 0072: A pull request fails only on the drafts it adds, and its author accepts them by Commit suggestion

## Context

`kmctl check --no-drafts` failed a ready pull request on every draft in the
repository, four of them already on `main` when this was written, so a pull
request failed on drafts it never touched. [The accept-by-suggestion
spike](../prototypes/accept-by-suggestion/README.md) showed that a person can
accept a draft by clicking **Commit suggestion** on a review comment CI posts:
the commit is theirs and starts CI, but GitHub allows a suggestion only on
lines in the pull request's diff.

## Decision

We chose to fail a pull request only on the draft decisions it adds (a draft
whose file is not in `.okf/decisions/` at `git merge-base HEAD BASE`), and to
have the CI action post a Commit suggestion that accepts each one as the pull
request's author, over failing on every draft and accepting only with the CLI,
because a pull request should fail only on what its author can accept from
the pull request page.

Also rejected: failing on a base draft the branch edits, because `kmctl mv`
rewrites links inside drafts it did not add, and a draft already on `main`
must never fail another person's pull request.

## Consequences

- `kmctl check --no-drafts --base REF` fails only on added drafts and, when
  git finds no merge base, refuses with the fetch that fixes it instead of
  checking every draft; the action passes `--base origin/<base branch>` on a
  pull request.
- The action's `suggest` mode builds each suggestion with
  `kmctl.accept.accepted_text`, so committing it writes the bytes
  `kmctl decision accept` writes, and is addressed to the pull request's
  author alone, since it names them; a fork or a bot gets a notice and nothing.
- Drafts already on `main` are accepted or dropped with the CLI.

## Supersedes

- The draft check of [ADR 0050](0050-drafts-are-settled-before-review-and-only-a-person-accepts-one.md): ADR 0050 rejected checking only a branch's drafts, and [ADR 0068](0068-accepting-a-draft-decision-names-the-person.md) kept that check.

## Corrections

- 2026-12-02: the CLI verb is `kmctl accept N`; there is no `kmctl decision accept`.
- 2026-12-03: a draft already on the base also gets a Commit suggestion when the pull request's diff shows its status line; otherwise accept or drop it with the CLI.
- 2026-12-04: the ready check also fails a record the pull request adds whose `verified` names no person, whatever its status says, and the CI action posts the accept suggestion for it too; see [ADR 0084](0084-an-agent-runs-kmctl-accept-when-no-dialog-can-ask-and-ci-catches-a-record-nobody-accepted.md).
- 2026-12-07: when the pull request's diff deletes rows inside the lines an accept changes, which GitHub will not apply one suggestion over, the action splits the accept into one suggestion per edit, which the author commits together as a batch.
