---
description: "Have your agent list the draft decision records on your branch, say yes or no to each, and mark the pull request ready once none is left."
stale_after: 2027-02-23
sources:
  - resource: "packages/kmctl/src/kmctl/accept.py"
  - resource: "packages/kmctl/src/kmctl/checks.py"
  - resource: "action/knowledge-ci.sh"
  - resource: "action/agent.py"
  - resource: "packages/kmctl/src/kmctl/mcp_server.py"
verified:
  - by: human:jasper
    at: 2026-11-27T20:44:03Z
---

# Accept or drop draft decisions before review

Your coding agent writes each decision record as a draft (the `new` tool of
kmctl's MCP server does so by default) when it records a choice for you. You
can push drafts: CI does not fail them while the pull request is a draft
too. Before review, you say yes or no to each one: the agent asks you to
accept it in a dialog, or, once you mark the pull request ready, you accept
it there with **Commit suggestion**. kmctl's CI action fails a pull request
that is ready for review while a draft it adds is left. A draft already on
the base branch never fails it (ADR 0072).

A record your pull request adds with another status, such as `stable`, but
no `verified` entry that names a person, counts as a draft: nobody has
accepted it, so CI fails it too (check `unaccepted`) and posts the same
suggestion. Never set `status` by hand; accept the record instead.

## Before you start

- kmctl's APM package is installed, so your agent has the knowledge rules
  that tell it to list drafts before review
  ([Install kmctl with APM](install-kmctl-with-apm.md)).
- The repository's CI runs kmctl's action in `checks` mode, with
  `ready_for_review` in its `pull_request` types
  ([Install the plugin and the CI action](install-the-plugin-and-the-ci-action.md)).

## Steps

1. Before you mark the pull request ready, ask your agent, in your own
   words. For example:

   > Which draft decisions are on this branch?

   It lists them with kmctl's `decisions` tool (or
   `kmctl check --no-drafts`) and explains each draft in a sentence or two:
   the choice and the option it turned down.

2. Answer for each draft: accept, change or drop.

   - **Accept.** The agent calls kmctl's `accept` tool, and Claude Code
     shows you a dialog with the decision and your name, filled in from
     your `gh api user` login. Press **Accept**. The record's `status`
     becomes `stable`, a `verified` entry names you and the time, and every
     HTML comment outside code goes, such as the writing tips the `new`
     tool left. The agent cannot answer the dialog for you. In a terminal,
     `kmctl accept 12` does the same. A record with another status keeps
     it; accepting adds the `verified` entry and removes the comments.
   - **Change.** Tell the agent what to change. It edits the record, and
     you answer again.
   - **Drop.** The agent deletes the record's file and its line in
     `.okf/decisions/index.md`.

   The agent never accepts a draft you did not say yes to.

   > [!NOTE]
   > Some clients show no dialog: Claude Code in VS Code declares none,
   > and Antigravity cancels it at once. The `accept` tool then writes
   > nothing. Once you say accept in chat, the agent runs `kmctl accept 12`
   > itself, which names you by your `gh` login. Or push, and commit the
   > suggestion on the pull request, below.

3. Push, then mark the pull request ready for review.

## Accept from the pull request instead

When the repository's CI runs the action's `suggest` job
([Install the plugin and the CI action](install-the-plugin-and-the-ci-action.md)),
each draft or unaccepted decision your pull request adds gets a review comment from
`github-actions` once you mark the pull request ready for review; the job
posts nothing while it is a draft. You need no checkout.

1. Read the comment. It quotes the record's Decision sentence, the choice
   and the option it turned down, and links the whole record at the pull
   request's latest commit. Open the link and read the record.
2. If you stand behind it, click **Commit suggestion**. Only the pull
   request's author should: the suggestion names them as the person who
   accepted it, so a reviewer who commits it puts the author's name on a yes
   they never gave. GitHub commits the
   accepted record under your name: a `verified` entry that names you as
   `human:<your GitHub login>`, and `status: stable` for a draft. CI runs
   again on that commit.
3. If you do not, leave the suggestion and tell your agent to change or drop
   the record. A change that touches the suggested lines makes GitHub mark
   the comment outdated, and the next push posts a new one.

When your pull request returns an accepted record to draft and deletes lines
between the lines that accept it, such as an old `verified` entry, you get two
suggestions, part 1 and part 2, because GitHub cannot apply one suggestion
over deleted lines. Click **Add suggestion to batch** on both, then **Commit
suggestions**. Committing one alone leaves the record half accepted.

When the comment is a file comment with no suggestion, the diff does not show
the lines that accept the draft. Accept it with the command the comment
names, as in step 2 above.

When the comment says the draft is not filled in, it lists each empty
section and each line with a `TODO`, `TBD` or `FIXME`. Fill those in and
push: the next run deletes that comment. For a draft your pull request
adds, it also posts the Commit suggestion. A draft that was already on
`main` gets one only when the diff shows its status line; otherwise accept
it with `kmctl accept N`.

## Check it worked

- `kmctl check --no-drafts` prints `all checks passed`.
- On the pull request, the knowledge job passes. Its summary, under the
  `kmctl check` heading, says `Draft decisions fail (drafts: fail-when-ready).`,
  which means it checked for drafts.

If the job fails with `error  draft` or `error  unaccepted`, a record the
pull request adds is not accepted yet:
go back to step 1, or commit the suggestion on the pull request. Drafts that
were on the base branch before do not fail a pull request; list them with
`kmctl check --no-drafts` on `main`, and accept or drop each once with the
commands above.
