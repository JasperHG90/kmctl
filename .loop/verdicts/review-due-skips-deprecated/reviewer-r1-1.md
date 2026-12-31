---
type: verdict
title: 'Verdict: review-due-skips-deprecated reviewer round 1'
description: 'reviewer verdict for round 1 of review-due-skips-deprecated: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-07T13:15:17+00:00'
slug: review-due-skips-deprecated
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks. `_page` returns None, with no notice, for a page whose `status` is `deprecated`. The check runs after the front matter parses and before any stale_after or source work, so neither a due entry nor a "source not resolved" notice can come from a deprecated concept, with or without a base. The new test catches a revert, and the docs and the tool description agree with the code. I found nothing to fix.

## Checked

- Gates: I ran gate_stamp on the worktree myself. It came back green, fingerprint d7c413a7…: lint, format, tests and integration all passed, r1 passed (2 tests) and r2 passed (91 tests, plus the live-repo assertion and `kmctl check`).
- Code: I read `_page` and how `review_due` calls it (lines 305-308) in packages/kmctl/src/kmctl/review_due.py. A deprecated page never gets into `entries` or `checks`, so `_check_history` and the base filter never see it. `field(meta, "status")` is compared with `kinds.DEPRECATED` ("deprecated"), so the value is not retyped by hand.
- Row r1: test_deprecated_concept_is_never_due runs with base None and with base "main". The deprecated concept has a stale_after that has passed, a source that changed on the branch and a source that is missing. Without the change it would be due and noticed, so the test fails on a revert. The live control is asserted both due and noticed, which covers the "stable one is not due" half of fails_when.
- Row r2: green in the stamp. Its one-liner checks that no listed id on this repository is deprecated.
- Row r3 (judgment): docs/reference/mcp-tools.md (the review_due section) and the `review_due` tool docstring in mcp_server.py both say a deprecated concept is never listed. The module docstring and `_page`'s docstring were updated to match.
- Consistency: I grepped the docs, .okf and the kmctl sources for other claims about review_due (kinds.py field details, architecture/overview.md, briefing.py). None of them becomes false. The kinds.py text is about docs pages, which carry no status.
- checklist test-output-colour: no. The new test matches no CLI help or error text (looked at the test in packages/kmctl/tests/test_review_due.py), so nothing needed.
- checklist cleanup-outside-tmp: no. The test creates its git repo and files only under tmp_path, through the existing `_repo`, `_write` and `_commit` helpers.

## Findings

None.

## Notes

Docs pages go through `_page` too, so a docs page that carried `status: deprecated` would also be skipped. Docs pages have no status field, so this changes nothing in practice. The doc text, "A concept with status: deprecated", fits.
