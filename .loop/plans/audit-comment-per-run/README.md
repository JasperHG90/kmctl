---
type: plan
title: 'Plan: audit-comment-per-run'
description: Each reread run posts a new pull request comment and hides the previous audit comments as outdated, instead of editing one comment in place.
slug: audit-comment-per-run
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-28T17:44:21+00:00'
---

# audit-comment-per-run

Relayed from: none

## Intent

The operator, 2026-11-28, chose to post a new comment per run and hide the
old ones as outdated, over editing one comment in place (ADR 0057) or
deleting and reposting. Editing in place cost the pull request #83 thread
this: the audit comment was edited on each of its runs, GitHub sends no
notification for an edit, and the current report sat at the comment's
first position, far up the thread. Deleting would lose the trail and
orphan replies.

- **A new comment per run.** Publish posts the report as a new comment
  whenever it would have written one: a finding at or above `min_severity`,
  or an earlier audit comment to follow up. Then it hides every earlier
  audit comment it finds by the marker with GitHub's GraphQL
  `minimizeComment`, reason `OUTDATED`. The publish job's
  `pull-requests: write` token can do that. A person's comment that quotes
  the marker is never hidden, since only a body that starts with the marker
  is ours.
- **The empty run says what changed.** A run with nothing at the threshold
  but an earlier comment posts the compact report too (counts, the
  fixed/still open/new line, the trail), not the one-line "found nothing".
- **Previous follows the newest.** The `previous` job follows the run link
  of the newest audit comment, by creation time, hidden or not.

ADR 0057's "one comment, replaced on each push" changes, so a draft ADR
records it and ADR 0057 gets a Correction.

It worked when two runs on one pull request leave two audit comments, the
first hidden as outdated, the second visible with the report, and the
previous job follows the second.

## Problems

- P1: Editing one audit comment in place notifies nobody on a re-run and leaves the current report far up the thread, as on pull request #83.

## Goals

- G1: Each audit run's report appears at the bottom of the pull request thread and notifies, with earlier reports folded but kept.

## Outcomes

### O1: Publish posts a new comment and hides the earlier ones
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `action/agent.py`, `tests/test_agent.py`
- checked by: tests with a stateful fake gh that a second publish adds a comment and minimizes the first with reason OUTDATED, never one that only quotes the marker; that a run with nothing at the threshold and an earlier comment posts the compact report with its delta and trail; and that a first run with nothing at the threshold posts nothing
- seen by: operator

### O2: Previous follows the newest audit comment
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O1
- touches: `action/agent.py`, `tests/test_agent.py`
- checked by: a test that with two audit comments the previous command downloads the newer one's run
- seen by: operator

### O3: The records and docs follow
- kind: support
- goal: G1
- fixes: P1
- needs: O1, O2
- touches: `new:.okf/decisions/0062-each-audit-run-posts-a-new-comment-and-hides-the-old.md`, `.okf/decisions/0057-the-audit-runs-on-a-pull-request-and-comments-on-the-decisions-it-may-have-outdated.md`, `docs/how-to/install-the-plugin-and-the-ci-action.md`, `action.yml`
- checked by: an eval row that ADR 0062 is a draft, ADR 0057's last Correction links it, and the how-to says each run posts a new comment and hides the old as outdated
- seen by: operator

## Could invalidate this plan

- 1. Permission: `minimizeComment` might need more than the publish job's `pull-requests: write` token, or not take an issue comment's node id. spike:audit-comment-per-run/1 settled it: a workflow token with `pull-requests: write` hid its own pull request comment as outdated with `minimizeComment`, using the comment's REST `node_id`.
