---
type: proposal
title: "kmctl helps write knowledge and checks only its structure"
description: "Drop verify, the summary ack and the draft accept; the agent writes the pages and CI fails only on broken structure."
tags: [proposal]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-30T08:50:42Z
---

# kmctl helps write knowledge and checks only its structure

## Problem

On a pull request, kmctl asks for four steps besides writing the pages:
accept each draft decision, ack or update the summary, read the pages the
change made due, and verify them. CI fails on two of these steps: on a
summary behind its concepts
([ADR 0056](../decisions/0056-the-ci-action-fails-a-pull-request-whose-summary-is-behind.md)),
and on a draft decision in a pull request that is ready for review
([ADR 0050](../decisions/0050-drafts-are-settled-before-review-and-only-a-person-accepts-one.md)).

Most of these steps confirm nothing:

- In this repository, 8 of the last 10 summary acks were for changes to
  concepts the summary does not link. In a repository that uses kmctl, 3 of
  4 were. An agent runs the ack without reading the summary.
- In that repository, a pull request that only moved a version number made
  11 pages due. None of the 11 pages were wrong. Seven pages there name the
  whole `justfile` as a source.
- A page that is not verified in its pull request stays due. That
  repository has 39 pages due on its default branch. Every session briefing
  shows the number, and nobody acts on it.
- Each fix to how verify, the ack and drafts interact added a rule:
  [ADR 0052](../decisions/0052-accepting-a-draft-does-not-make-a-verified-record-due.md),
  [ADR 0054](../decisions/0054-a-verify-does-not-put-the-summary-behind.md) and
  [ADR 0058](../decisions/0058-a-draft-decision-does-not-put-the-summary-behind.md).

The person who wants to merge does these steps. The steps do not make the
pages better.

## Proposal

kmctl does two things. It gives the structure: where each kind of page
goes, when to write one, and the shape of each page. It checks that
structure. The coding agent writes the pages in the same change as the
code, and the reviewer reads them in the same diff. Nobody runs a command to
approve, ack or verify.

**Keep or add:**

- `init`, `update`, `new`, `schema`, `mv`, `handoffs`, `doctor` and
  `plugin`.
- `kmctl check`, failing only on broken structure: an index line, a link, a
  decision number, front matter. `--fix` writes every file kmctl generates.
  Today it writes only the `docs/` folder READMEs, so it must also write the
  `.okf/` indexes.
- `kmctl briefing`, with the map of the knowledge and the rule for when to
  write what. It no longer shows a due count.
- The skills `write-docs`, `handoff` and `continue`, and the writing rules.
  The rules get one more line: a change to something the summary states
  updates the summary in the same change.
- A bar for a decision record, in the rules and the `CLAUDE.md` block. Today
  they say "each choice" and "a real alternative", so an agent records small
  choices too. The new wording: write a decision when you choose between
  real alternatives and an agent reading only the code could plausibly
  choose the other way. Write it in the same change, with `--source PATH`.
  Skip it when the code or a lint already makes the choice, and say the
  choice in the commit or pull request instead. A choice that must hold
  every time also goes in `AGENTS.md`, a skill or a lint, because an agent
  does not read every record.
- A source hint when the agent stops. A page's `sources` name the code it
  describes. When the agent stops, a hook prints once the pages whose
  sources the change touched, so the agent fixes a page the change made
  wrong while it still has the change in mind. The hint records nothing and
  never blocks. kmctl gets this hook beside the briefing, which needs a
  decision that changes
  [ADR 0029](../decisions/0029-the-session-briefing-is-kmctl-s-only-hook-again.md).

**Drop:**

- `kmctl verify` and the `verified` entries
  ([ADR 0023](../decisions/0023-kmctl-verify-records-a-person-s-check.md),
  [ADR 0055](../decisions/0055-one-verify-for-the-pages-a-branch-made-due.md),
  [ADR 0059](../decisions/0059-kmctl-verify-takes-a-folder-id.md)).
- `kmctl summary ack`, the files in `.okf/.acks/` and the summary freshness
  check, both the warning and the CI failure
  ([ADR 0048](../decisions/0048-kmctl-summary-ack-writes-one-file-per-ack-so-branches-merge-without-a-conflict.md),
  [ADR 0056](../decisions/0056-the-ci-action-fails-a-pull-request-whose-summary-is-behind.md)).
- The draft status, `kmctl decision accept` and `--no-drafts`
  ([ADR 0031](../decisions/0031-a-decision-record-may-be-draft-until-it-is-accepted.md),
  [ADR 0050](../decisions/0050-drafts-are-settled-before-review-and-only-a-person-accepts-one.md)).
  A decision in an open pull request is under review. A decision on the
  default branch is accepted. The reviewer who approves the pull request
  approves the decisions in it.
- `kmctl review due` in the briefing and in the CI action.

**Park for a later audit:**

- `stale_after` in front matter, and `kmctl review due` as a
  command the audit can call.
- `/audit`, `kmctl decision candidates` and `/decision-gaps`.
- The pull request comment from #83 can stay if it only reports. Its prompt
  must stop asking for `kmctl verify`, `kmctl summary ack` and an accept.

**Upgrade:** `kmctl update` deletes `.okf/.acks/` and the `verified`
entries. A decision that is still a draft keeps that status until someone
edits it. kmctl no longer reads the status.

**Records:** the decisions under Drop are superseded. ADR 0027 changes: the
agent keeps the summary in step, and kmctl no longer checks it. The
"Judging is not trusting" line in the summary changes: a person approves
knowledge by approving the pull request, not with a command.

## Open questions

- **One flow, or a setting.** A setting would let a repository keep verify
  and accept, but kmctl would then keep both flows and the code for both.
  This proposal drops them for every repository.
