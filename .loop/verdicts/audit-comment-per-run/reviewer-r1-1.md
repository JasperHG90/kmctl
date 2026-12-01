---
type: verdict
title: 'Verdict: audit-comment-per-run reviewer round 1'
description: 'reviewer verdict for round 1 of audit-comment-per-run: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-29T07:57:24+00:00'
slug: audit-comment-per-run
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan says: publish always posts a new comment with
render()'s compact report and then hides only the newest earlier audit
comment with minimizeComment OUTDATED, a failed hide warns and exits 0, and
previous follows the newest marker comment. The tests would catch the main
regressions. What is left is stale text on several agent- and user-facing
surfaces (f1), a spoofing path that newest-wins widens (f2), and one eval row
whose test covers half its fails_when (f3). None needs a second look.

## Checked

- Diff main...HEAD read in full; agent.py find_comment, hide_outdated,
  publish_comment, previous and render read in context.
- Gates: the briefing reports the stamp green at c30b95cf and asked not to
  rerun it whole. I ran `uv run pytest -q tests/test_agent.py -k "publish or previous"`:
  29 passed. Row r5's command run by hand: exit 0.
- r1: fake gh rejects PATCH (exit 1 would fail publish), records each
  minimize per node_id with its classifier; the test asserts
  [["OUTDATED"], ["OUTDATED"], None] after three runs (so no double hide, third
  hides only second), the first body unchanged, and exit 0 with 4 comments
  under FAKE_GH_MINIMIZE_FAILS. Asserts its fails_when.
- r2: the quoting comment is oldest; with a `mark in body` test it would be
  found and hidden, failing `comments[0] == person`. Asserts it.
- r3: follow-up asserts delta, Fixed line, Trail and no "found nothing"; the
  first-empty-run half is not in this test (f3).
- r4: comments in oldest-first order; the old `next(...)` would pick run 111,
  so the test fails on a regression.
- gh api graphql -f query=... -f id=...: gh sends fields other than query and
  operationName as GraphQL variables, so $id gets the node_id; same form as
  the spike.
- created_at ties: broken by id, which GitHub assigns increasing. Follow-up
  without previous_commit renders the head line and summary without a delta,
  which reads fine. No page in scope renders "No page in scope".
- previous job and settle step: previous only changed through find_comment;
  the status path is untouched by the diff.
- ADR 0062 is a draft, ADR 0057's last Correction links it, index and log
  updated. Workflow comment and how-to's main paragraphs updated; other
  surfaces still stale (f1).

## Findings

- f1 (docs, non-blocking): stale "one comment, replaced/updated" and "says
  the latest run found nothing" text in the module docstring, publish CLI
  help/description, --min-severity help, publish() docstring, action.yml
  min_severity, architecture overview and two spots in the how-to. The CLI
  help is what an agent reads before acting, so it should match.
- f2 (hardening, non-blocking): newest marker comment wins regardless of
  author; a forged one redirects previous to another run's artifact and gets
  itself hidden instead of the real comment. Runs are dispatch-only and fork
  PRs are refused, so the artifact is still from a trusted run, which is why
  this is hardening.
- f3 (test-strength, non-blocking): r3's test does not assert the first
  empty run posts nothing.
