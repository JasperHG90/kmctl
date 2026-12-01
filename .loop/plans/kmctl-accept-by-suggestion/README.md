---
type: plan
title: 'Plan: kmctl-accept-by-suggestion'
description: The CI action posts a suggested change that accepts each draft decision a pull request adds or edits, and the draft check looks only at those drafts.
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T11:49:38+00:00'
slug: kmctl-accept-by-suggestion
epic: kmctl-structure-only
depends_on:
- kmctl-cut-ceremony
- kmctl-drop-summary-ack
- kmctl-briefing-ci-explainer
priority: null
schema_version: '2.0'
---

# kmctl-accept-by-suggestion

<!-- This template was registered in planning. To capture an idea as a stub
instead (intent for later, promoted by the operator), write the plan with
`status: draft` in its front matter before running loopctl ticket register.
A hand-written plan's front matter needs type: plan, title, description and
slug; loopctl ticket register fills in generated. Optional: epic, depends_on,
priority, status, strictness and blocking. -->

Relayed from: none
<!-- When this ticket carries a finding raised while building another ticket,
replace "none" with that ticket's slug and the finding, in one line (ADR 0001). -->

## Intent

Item 5 of the proposal .okf/proposals/kmctl-structure-only.md, decided by
the maintainer: a person accepts a draft decision from the pull request page
by clicking **Commit suggestion** on a review comment CI posts. The spike in
.okf/prototypes/accept-by-suggestion/ (PR #90, script post_suggestion.py;
both still untracked by git, so not backticked here) showed it works:
the commit is authored by the person, starts CI, and leaves a valid record.
It also showed the two limits this plan builds around: a suggestion can only
target lines in the PR's diff, and GitHub shows only the changed lines, so the
comment links the rendered file at the head commit.

This ticket waits on `kmctl-cut-ceremony`, which makes
`kmctl decision accept` write `status: stable` plus a `verified` entry
`{by: human:<login>, at}` through one library function in
`packages/kmctl/src/kmctl/accept.py`; on `kmctl-drop-summary-ack`, which
removes the summary freshness check, the only CI failure after an accept in
PR #90, so a committed suggestion passes CI; and on
`kmctl-briefing-ci-explainer`, which adds the docs/ explainer on when to do
what that this ticket extends.

What changes:

1. **The draft check looks only at the PR's drafts.** `check_drafts`
   (`packages/kmctl/src/kmctl/checks.py`, line 688) gets an optional base:
   `kmctl check --no-drafts --base REF` fails only on draft decisions the
   branch adds: a draft whose file REF lacks at the point the branch split
   from it (new against the base). A draft already in REF that the branch
   edits, for example when `kmctl mv` on an unrelated concept rewrites a
   link inside it, never fails the PR; that is how the operator's hard
   requirement below is kept. This reuses `branch_changes` from
   `packages/kmctl/src/kmctl/review_due.py` (the same `--base` that
   `kmctl review due` already takes). `action/knowledge-ci.sh` passes
   `--base origin/$GITHUB_BASE_REF` on a pull request, for both
   `fail-when-ready` and `fail`. On a push there is no PR, so `fail` still
   checks every draft, as today. Without `--base` the CLI behaves as today.
2. **The action posts one suggestion per draft the PR adds, and per base
   draft it edits whose status line is in the diff.** A new
   action mode, `suggest`, runs `action/agent.py suggest` in a job of its own
   on `pull_request` with `pull-requests: write`, like `pending` mode. For each
   draft decision changed between base and head, it reads the file at the head
   commit, builds the accepted text with kmctl's shared accept function (by
   `human:<PR author login>`, at the time of posting), and posts a review
   comment whose `suggestion` block replaces the lines that differ, with a link
   to the rendered file at the head commit. Above the suggestion the comment
   quotes the record's one Decision sentence ("We chose X over Y because Z",
   the shape the sibling ticket `kmctl-short-decisions` gives new records), so
   the reviewer judges one sentence and the link leads to the rest. A record
   whose `## Decision` section does not open with that one sentence, as every
   record written before that ticket, gets its front matter `description`
   quoted instead; so this ticket does not wait on `kmctl-short-decisions`. The suggested bytes are what
   `kmctl decision accept` writes, because they come from the same function
   (the script runs with kmctl from the action's own checkout added, as
   `checks` mode installs it, never from the PR). Each comment starts with a
   marker naming the file, as the audit comment does with `COMMENT_MARK` and
   `find_comment` in `action/agent.py`; a run skips a draft whose marked
   comment GitHub has not marked outdated, so pushes do not repost. A draft
   the PR adds whose lines to change are not in the PR's diff gets a file
   comment naming `kmctl decision accept N` instead. A base draft the PR
   edits gets a suggestion only when its status line is in the diff, and
   otherwise nothing: it is not the PR's to accept. A PR from a fork or from Dependabot gets
   a read-only token: the step prints a notice, posts nothing and passes, and
   the author accepts with the CLI (operator-agreed). An author login that is not a person (a
   bot) gets no suggestion. The job checks out with
   `persist-credentials: false` and runs no code from the PR.
3. **Docs and the record.** A how-to section on requiring the knowledge check
   with branch protection (the user's choice), the "click Commit suggestion"
   path in the explainer `kmctl-briefing-ci-explainer` writes
   (docs/explanation/what-you-do-and-when.md, not backticked here because
   that ticket creates it), in
   `docs/how-to/accept-or-drop-draft-decisions-before-review.md` and in
   `docs/how-to/install-the-plugin-and-the-ci-action.md` (the `suggest` job
   and its permissions), and a new decision record (written with
   `kmctl new decision`;
   `new:.okf/decisions/0072-a-pull-request-fails-only-on-the-drafts-it-adds-and-its-author-accepts-them-by-commit-suggestion.md`,
   whose number the builder picks at build time as the next free one after
   0065, since sibling tickets also add records) that changes ADR 0050
   (`.okf/decisions/0050-drafts-are-settled-before-review-and-only-a-person-accepts-one.md`):
   the check is PR-scoped, and a draft is accepted by a suggested change as
   well as by the CLI. ADR 0050 rejected PR scoping because drafts already on
   `main` stay untouched; the new record says they are accepted with the CLI
   (operator-agreed). The operator made it a hard requirement that a draft
   already on `main` never fails another person's pull request.

Measured: at HEAD, `kmctl check --no-drafts` reports 4 draft errors
(ADR 0060 to 0063, all already on `main`), so today every ready PR in this
repository fails on drafts it did not touch and could not accept by
suggestion.

Outcome: on a PR in this repository that adds one draft decision, the
`suggest` job posts exactly one suggestion; committing it gives a file
byte-identical to `kmctl decision accept N --by human:<author>` run with the
same `at`, CI on that commit passes the draft check, and the next push posts
no second comment. On a branch that touches none of ADR 0060 to 0063,
`kmctl check --no-drafts --base origin/main` reports 0 draft errors where
today it reports 4, and that holds when the branch runs `kmctl mv` on a
concept that one of those drafts links to.

## Problems

- P1: The draft check fails a ready PR on every draft in the repository (4 on `main` today), including drafts the PR did not add and cannot accept by suggestion
- P2: CI offers no way to accept a draft from the PR page; the person needs a checkout and `kmctl decision accept`
- P3: The docs do not say how to accept from the PR or how to require the check with branch protection, and ADR 0050 still says the check covers every draft and only the CLI accepts

## Goals

- G1: A ready PR fails only on the drafts it adds; a draft already on `main` never fails another person's PR
- G2: The PR author accepts each such draft by clicking Commit suggestion, which writes the same bytes as `kmctl decision accept`
- G3: People can find how to accept from the PR and how to require the check, and the decision record says why it changed

## Outcomes

### O1: `kmctl check --no-drafts --base REF` fails only on drafts the branch adds since REF, and the action passes the PR's base
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/src/kmctl/__init__.py`, `action/knowledge-ci.sh`, `action.yml`, `packages/kmctl/tests/test_check.py`, `packages/kmctl/tests/test_action.py`, `kmctl check`
- checked by: tests where a branch adds one draft over a base holding another (only the added one fails), a body edit to a base draft does not fail it, no `--base` fails both, and the action script passes `--base origin/$GITHUB_BASE_REF` on a ready pull request
- seen by: operator

### O2: The accept function exposes the accepted text without writing it
- kind: support
- goal: G2
- fixes: P2
- needs: none
- touches: `packages/kmctl/src/kmctl/accept.py`, `packages/kmctl/tests/test_decision_accept.py`
- checked by: a test that the text the function returns equals the bytes `kmctl decision accept` writes for the same record, person and time, including a CRLF record
- seen by: calling code

### O3: The action's `suggest` mode posts one Commit suggestion per draft the PR adds, or base draft whose status line is in the diff, without reposting
- kind: behaviour
- goal: G2
- fixes: P2
- needs: O2
- touches: `action/agent.py`, `action.yml`, `.github/workflows/ci.yml`, `tests/test_agent.py`, `packages/kmctl/tests/test_action.py`, `tests/scripts/test_workflows.py`
- checked by: tests with a fake gh: applying the posted suggestion to the head file gives the accept function's bytes; the comment quotes the Decision sentence of a record in the new shape and the `description` of an old one; a second run on the same head posts nothing; an outdated comment is reposted; a fork PR prints a notice and posts nothing; a draft the PR adds whose lines are outside the diff gets a file comment naming the CLI; a base draft the PR edits gets a suggestion when its status line is in the diff and no comment otherwise; plus one live PR in this repository where Commit suggestion passes CI
- seen by: operator

### O4: Docs say how to accept from the PR and require the check, and a new decision changes ADR 0050
- kind: support
- goal: G3
- fixes: P3
- needs: O1, O3
- touches: `docs/how-to/accept-or-drop-draft-decisions-before-review.md`, `docs/how-to/install-the-plugin-and-the-ci-action.md`, `docs/reference/commands.md`, `docs/explanation/*.md`, `new:.okf/decisions/0072-a-pull-request-fails-only-on-the-drafts-it-adds-and-its-author-accepts-them-by-commit-suggestion.md`, `.okf/decisions/0050-drafts-are-settled-before-review-and-only-a-person-accepts-one.md`, `.okf/decisions/index.md`
- checked by: `kmctl check` and strict OKF validation pass; the new record (number picked at build time, next free after 0065) names ADR 0050 and the spike and says the check fails only on drafts a PR adds; the explainer docs/explanation/what-you-do-and-when.md, which `kmctl-briefing-ci-explainer` creates (cited by the `docs/explanation/*.md` glob in touches because it does not exist yet), names the Commit suggestion path
- seen by: operator

### O5: A draft already on `main` never fails an unrelated pull request
- kind: support
- goal: G1
- fixes: P1
- needs: O1
- touches: `packages/kmctl/tests/test_check.py`, `packages/kmctl/tests/test_action.py`
- checked by: tests where `main` holds a draft decision and a branch changes only other files: `kmctl check --no-drafts --base origin/main` exits 0 with no draft finding, and `action/knowledge-ci.sh` with `drafts: fail-when-ready` on a ready pull_request event passes; and a test where the branch runs `kmctl mv` on an unrelated concept that the base draft links to, so the draft's link is rewritten in the diff, and the same check and action still pass
- seen by: operator

## Could invalidate this plan

- Where the suggestions are posted is the operator's call. The briefing names ADR 0060's agent comment, but since ADR 0061 that comment only runs when someone dispatches the audit, after the model, from `action/agent.py`, which installs no kmctl. This plan posts them from a separate `suggest` mode on every pull_request push, so they are there before the ready PR's draft check fails and need no model. If the operator wants them in the audit's publish job instead, O3 is rebuilt around the dispatch.
