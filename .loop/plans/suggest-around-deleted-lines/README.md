---
type: plan
title: 'Plan: suggest-around-deleted-lines'
description: The accept suggestion stays committable when the pull request deletes lines inside its range (issue 134).
tags:
- plan
generated:
  by: process:loopctl/3.1.0
  at: '2026-12-06T16:08:59+00:00'
slug: suggest-around-deleted-lines
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# suggest-around-deleted-lines

<!-- This template was registered in planning. To capture an idea as a stub
instead (intent for later, promoted by the operator), write the plan with
`status: draft` in its front matter before the ticket_register tool runs.
A hand-written plan's front matter needs type: plan, title, description and
slug; the ticket_register tool fills in generated. Optional: epic, depends_on,
priority, status, strictness and blocking. -->

Relayed from: none
<!-- When this ticket carries a finding raised while building another ticket,
replace "none" with that ticket's slug and the finding, in one line (ADR 0001). -->

## Intent

Issue #134. When a pull request rewrites an accepted decision and sets it back
to draft, the `suggest` job in `action/agent.py` posts one multi-line
suggestion from the `status:` line to the end of the front matter. The rewrite
deletes lines inside that range (the old `verified:` block), and GitHub refuses
"Commit suggestion" on a range that holds deleted rows: "Applying suggestions
on deleted lines is currently not supported." Seen on JasperHG90/Leo#7: range
9 to 14 on the RIGHT side, with `-verified:` and its entry between head lines
13 and 14.

The fix: when the one range would hold a deleted row, `suggest` posts one
suggestion per edit instead (the `status:` line, and the `verified` entry at
the end of the front matter), each a range with no deleted row inside. Each
split suggestion's body tells the author to add both to a batch and commit them
together, because committing one alone leaves a half-accepted record. When an
edit cannot be placed that way (its lines are outside the diff), it posts a
comment on the file that says to run `kmctl accept N`, with wording that fits a
record the pull request returned to draft, not only one it adds.

Which records this touches does not change: a record the pull request adds,
or one whose `status:` line the diff shows. A record that was a draft on the
base and whose status line the diff does not show still gets nothing, as
`test_suggest_base_draft_gets_a_suggestion_only_when_its_status_line_is_in_the_diff`
pins. A later run treats the split pair as current only when every comment in
it is current; otherwise it removes the stale ones and posts the pair again.

The how-to `docs/how-to/accept-or-drop-draft-decisions-before-review.md` says
to click Commit suggestion on one suggestion; it gains the batch case.

The cause is shown by the real comment on Leo#7, whose diff_hunk puts
`-verified:` inside the posted range, and the `kmctl accept` fallback covers
any edit GitHub would still refuse. The outcome:
a test that replays the Leo#7 shape gets suggestions whose ranges hold no
deleted row and that, applied together, give `accepted_text`'s bytes.

## Problems

- P1: The accept suggestion spans deleted rows when a pull request returns an accepted record to draft, so GitHub refuses to commit it.

## Goals

- G1: The author of such a pull request can accept the record from GitHub, or is told how to accept it from a checkout.

## Outcomes

### O1: Suggest splits the accept into suggestions whose ranges hold no deleted row, or falls back to a kmctl accept comment
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `action/agent.py`, `tests/test_agent.py`, `docs/how-to/accept-or-drop-draft-decisions-before-review.md`
- checked by: tests in tests/test_agent.py that replay the Leo#7 diff (split suggestions apply to accepted_text's bytes, no range holds a deleted row) an edit outside the diff on a record whose status line is in the diff (file comment naming kmctl accept N), and a stale half of a pair (both reposted)
- seen by: operator

## Could invalidate this plan

- none
