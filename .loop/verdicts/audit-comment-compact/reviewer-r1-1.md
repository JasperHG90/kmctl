---
type: verdict
title: 'Verdict: audit-comment-compact reviewer round 1'
description: 'reviewer verdict for round 1 of audit-comment-compact: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-27T16:13:31+00:00'
slug: audit-comment-compact
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan says. On the live fixture the visible part is 2,635 bytes, opens with `**4 of 9 pages need a look** · 3 medium · 3 low`, has six bullets with `ADR 0060:33-34`-style claims and one holds line. Every fix and citation sits inside `<details>`, with a blank line after `<summary>` so GitHub renders its Markdown. Under `medium` it shows three bullets, says "3 finding(s) below medium left out", and keeps ADR 0046 (low finding only) off the holds line. The two Corrections are accurate. Three small rendering edges remain, none blocking, so the label is fix.

## Checked

- Diff against main read in full: action/agent.py (render, first_sentence, page_path, is_page, short_name, publish_comment, write_report), action/prompt.md, both ADR Corrections, the install how-to, the tutorial, the tests and the fixture.
- I rendered the fixture myself at info and at medium (output above). The old-style subjects with "(added: ...)" notes come out as bare paths. The folded block reads cleanly.
- Gates: the briefing asked me not to rerun the whole stamp (green at da44db3f). I ran `uv run pytest -q tests/test_agent.py`, which covers rows r1-r4 (45 passed), and row r5's grep command, which matched every phrase. I did not run r6 (prek) separately.
- r1: test_render_is_compact_on_a_live_report checks size < 3000, the exact counts line, bullet count = findings, the short claim, a single holds line, no `##`, and every fix and citation folded and absent from the visible part. test_render_empty_and_all_hold_reports pins the exact empty output and the all-hold verify command. Both assert the row's fails_when.
- r2: test_render_names_pages_short checks ADR/file-name short forms, that a note is dropped, and that a non-page subject stays out of the holds line.
- r3: the prompt test checks the new phrases and that the old "End the summary with the pages that still hold" is gone. The tutorial test renders the empty report and requires it verbatim after a fence. The tutorial's quoted block matches, since the "agent: wrote" line goes to stderr after report.md on stdout.
- r4: the publish test asserts the low title and fix are absent, the counts line is `1 of 3 ... · 1 medium`, the left-out note is there, ADR 0003 holds and ADR 0002 is absent, and the replacement comment wording is right.
- Corrections: every decision with status stable in .okf/decisions has a `verified` front matter entry; only the draft 0060 lacks one. packages/kmctl/src/kmctl/review_due.py (module docstring and _check_history) confirms that `--base` lists pages the branch added or edited, and that a docs page without `verified` compares its sources against its own last commit. Both claims in the 0060 Correction hold.
- Consistency: the install how-to and tutorial step 6 describe the new layout. The Checked.subject and against field descriptions match the prompt.
- No checklist lines were printed for this round.

## Findings

- f1 (bug, not blocking): `pages` is every distinct checked subject, including non-pages such as `README.md` or `src/app.py`, and it ignores finding pages missing from checked. I rendered a report with a README.md subject plus two docs pages: it says "All 3 pages hold" and names two. A report with one finding and no checked entry says "1 of 0 pages need a look". Live reports so far list every page in checked, so this has not shown up yet. The plain fix is to count the union of is_page checked paths and finding paths, plus a test.
- f2 (hardening, not blocking): SENTENCE_END splits after any `.` followed by whitespace and a capital, backtick or bracket. A summary "e.g. `x` ..." renders as "e.g." alone in the bullet or under the counts line. Paths with dots are safe, because their dots are not followed by whitespace. Skipping a short list of abbreviations (e.g., i.e., etc.) would do.
- f3 (design, not blocking): two pages with the same file name in different folders get the same short name on the holds line. Adding the parent folder when names collide would fix it. The verify command keeps full paths, so this only affects readability.

## Notes

The step summary loses its old `## Agent report` heading and now opens with the bold counts line. That fits the plan (publish adds the comment's own heading) and reads fine in a step summary.
