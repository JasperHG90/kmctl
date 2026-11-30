---
type: decision
title: "ADR 0062: Each audit run posts a new comment and hides the old"
description: "Each reread run posts its report as a new pull request comment and hides the previous audit comment as outdated, instead of editing one comment in place."
tags: [decision]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-29T07:49:22Z
status: stable
sources:
  - resource: "action/agent.py"
verified:
  - by: human:jasper
    at: 2026-11-29T10:15:20Z
  - by: human:jasper
    at: 2026-11-30T06:42:35Z
---

# ADR 0062: Each audit run posts a new comment and hides the old

## Context

[ADR 0057](0057-the-audit-runs-on-a-pull-request-and-comments-on-the-decisions-it-may-have-outdated.md)
had publish post one comment and replace it on each push, to keep a pull
request free of a comment per run. On pull request #83 that comment was
edited on each of its runs: GitHub sends no notification for an edit, and
the current report stayed at the comment's first place, far up the thread,
while each new report overwrote the one before.

## Decision

Each run posts its report as a new comment, at the bottom of the thread,
and hides the previous audit comment with GitHub's `minimizeComment`,
reason outdated. Each run hides only its predecessor, the one the run
before left visible, so no comment is hidden twice. A hide that fails warns
and leaves publish green, since the new comment is already up. A run with
nothing at the threshold posts only when an earlier comment exists, and
then shows the counts and what was fixed. A person's comment that quotes
the marker is never followed or hidden, and only a bot's comment counts
as an audit comment, so a person who pastes the marker cannot redirect the
next run or get their comment hidden in place of the real one. The
`previous` job follows the newest audit comment.

Rejected:

- **Edit one comment in place** (ADR 0057): no notification, the current
  report buried far up the thread, the earlier reports overwritten.
- **Delete the previous comment and post a new one**: the trail is lost on
  the pull request, and replies to the deleted comment lose their context.

## Consequences

- A pull request shows one visible audit comment, the newest, with the
  earlier ones folded under "This comment was marked as outdated".
- Each run notifies the people following the pull request.
- ADR 0057 gets a Correction that points here.
