---
description: "What you do at each step, from the start of a session to merge and after, once kmctl is set up."
stale_after: 2027-02-28
sources:
  - resource: "packages/kmctl/src/kmctl/briefing.py"
  - resource: "packages/kmctl/src/kmctl/accept.py"
  - resource: "packages/kmctl/src/kmctl/mcp_server.py"
  - resource: "action/knowledge-ci.sh"
  - resource: "action/agent.py"
---

# What you do and when

kmctl keeps two kinds of notes in your repository. `docs/` holds pages for
people who use your project. `.okf/` holds notes for people and agents who
work on it, such as the decisions you made and why.

Your coding agent does most of the work. This page lists the few things you
do, in the order they come up. It assumes kmctl is already set up in the
repository.

## 1. A session starts

You do nothing. When you start a session, kmctl tells your agent where the
notes live and how to work with them. You do not need to read it.

## 2. Your agent writes pages and draft decisions

You do nothing yet. As your agent works, it writes or updates pages in
`docs/` and `.okf/` when the change calls for it. A change to what someone
using the project sees, such as a new command, option or config key, gets
its `docs/` page in the same change; an internal change gets none.

When it makes a choice worth keeping, it writes a decision record: a short
note that says what was chosen, what was turned down, and why. It marks the
record as a draft, because only you can say the choice is yours. It can
push drafts; nothing fails until you mark the pull request ready.

## 3. You accept each draft once

Read each draft decision your agent wrote. If you agree with it, tell your
agent so. The agent asks you in a dialog: Claude Code shows the decision and
your name, and only your click on **Accept** marks the record as accepted
and adds your name to it. The agent cannot answer the dialog for you. In a
terminal, `kmctl accept N` does the same, where `N` is the
record's number.

> [!NOTE]
> Some clients show no dialog: Claude Code in VS Code declares none, and
> Antigravity cancels it at once. There, once you say accept in chat, the
> agent runs `kmctl accept N` itself, which names you by your `gh` login.
> Or commit the suggestion on the pull request, as below.

Or accept it on the pull request, once you mark it ready for review: the
`suggest` job posts nothing while the pull request is a draft. Then each
filled-in draft your pull request adds gets a review comment that quotes
the decision and links the whole record; a draft with an empty section
gets a comment listing what is missing instead, and a draft whose lines the
diff does not show gets a file comment naming `kmctl accept N`. Read it, and if you agree, click
**Commit suggestion**. GitHub commits the accepted record under your name,
the same change `kmctl accept` makes.

You accept each draft once. If you do not agree, ask your agent to change
the record or to delete it. Nobody sets a record's `status` by hand: a
record your pull request adds as `stable` with no `verified` entry naming a
person counts as unaccepted, and you accept it the same way.

## 4. The pull request checks run

You open a pull request as usual. kmctl's check runs with the other checks
GitHub runs on each pull request. It checks the structure of the notes:
that each folder's index lists its pages and that links work. It costs
nothing and calls no AI model.

It also checks for draft decisions, but only once you mark the pull request
ready for review, and only the drafts your pull request adds. A draft or
unaccepted record it adds that is still left fails the check; if that
happens, go back to step 3. A
draft that was already on `main` never fails your pull request
([ADR 0072](../../.okf/decisions/0072-a-pull-request-fails-only-on-the-drafts-it-adds-and-its-author-accepts-them-by-commit-suggestion.md)).
Whether a failed check blocks the merge is up to your repository's branch
protection.

## 5. You merge

You merge the pull request as usual. Nothing else is needed.

## 6. Any time later, ask what is due for review

Code changes, and a note about that code can fall behind. When you want to
know which notes may be out of date, ask your agent what is due for review.
It answers with its `review_due` tool, which lists each current note whose
code changed since the note was last edited, or whose review date has passed;
a superseded record is never listed. Ask it to bring each one up to date.

Nothing reminds you of this step. Do it when it suits you, for example
before a release.

## Why it is this way

Each step asks you only for what a person must give. Your agent can write a
decision, but only you can say it is yours. A script can check structure,
so the pull request check does that. No script can tell whether a note is
still true, so the list of notes due for review comes when you ask for it,
not at every session or on every pull request
([ADR 0070](../../.okf/decisions/0070-review-due-runs-on-demand-not-in-the-briefing-or-ci.md)).
[Who decides a decision record](who-decides-a-decision-record.md) explains
the accept step in more detail.
