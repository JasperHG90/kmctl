---
type: verdict
title: 'Verdict: kmctl-drop-log-writes reviewer round 1'
description: 'reviewer verdict for round 1 of kmctl-drop-log-writes: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-30T14:45:12+00:00'
slug: kmctl-drop-log-writes
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks: `append_log` is gone, no verb (new,
handoff update, accept, supersede, mv, verify, init) writes `.okf/log.md`,
init creates none, `_write_first_decision` no longer reads or rewrites the
log, the union merge line for `.okf/log.md` stays, and the rule copies, help,
overview, summary, docs, README and handoff skill drop their log lines. ADR
0066 supersedes ADR 0049 and says ADR 0051's union merge stays. The gates and
all rows are green on my own run. Two non-blocking doc findings remain: older
records still describe log writes, and the loss of a stored record of who
accepted a draft is not stated.

## Checked

- `loopctl gate stamp` in the worktree: lint, format, tests, integration and
  eval rows r1 to r4 all pass; "stamp green:
  15c92057f64e972a9dd4e7752545ce833a09aee91e65ea490fa4b217c1154e2f".
- r1: the `*_no_log_write` tests (test_new_concept parametrized over every
  kind incl. a keyed handoff update, test_decision_accept, test_supersede,
  test_mv, test_verify, test_init over four setups) write `HAND_LOG`, which
  has no final newline so any append shows, call the library function
  (`new_concept`, `accept`, `supersede`, `mv`) or init, and assert the bytes
  are equal. They would fail on any write. test_mv also asserts the log is not
  in `updated` or `mentions` even when it links the moved record.
- r2: `test_init_writes_no_log_on_an_empty_repository` asserts no log file,
  the first decision exists, no warning, and `.gitattributes` ends with the
  union lines. Matches fails_when.
- r3: `test_help_names_no_log_line` runs every verb's `--help` against a
  regex for log-write wording; `test_json_names_no_log_line` runs init, new,
  accept, supersede, mv and verify with `--json` on a repo with a kept log and
  asserts "log" is absent; `test_okf_bundle_rule_says_kmctl_writes_no_log`
  checks all three rule copies drop the old constraint name and hold the new
  one. Matches fails_when.
- r4: ran the grep, test_docs and `kmctl check` by hand too; clean. My own
  wider grep over docs/, the shipped skills, the README, overview, summary,
  manifesto and practices found no remaining claim that kmctl writes a log
  line (handoff `evals/results.md` is a dated eval record).
- r5 (judgment): pass. ADR 0066 exists, ADR 0049 is `deprecated` with a
  Correction pointing to 0066 and its index line marked superseded, 0066's
  Decision says the 0051 union merge stays and why. The overview's verb table
  and the summary's "Prompts may, code must" line name no log line. I checked
  the 67-commit figure against `git log --first-parent` (185 vs 186 commits
  depending on the cut-off hour; 67 holds).
- Code read in full for the diff: `scaffold._link_new_pages` now handles only
  the index, still moves it from skipped to updated, and `linked` stays
  de-duplicated because the `]({name}.md)` check precedes the append.
  `_write_first_decision` drops the log from its unreadable and shared lists.
  Removed `now` parameters on `accept` and `mv` have no remaining callers
  (test_review_due updated; ruff clean). `verify_all` keeps `now` for `at`.
- Builder deviations:
  1. conftest move: justified. On main, the signed r3 command fails at
     collection (`cannot import name 'apm_install' from 'conftest'
     (tests/conftest.py)`), so the row could not run without it. The root
     conftest keeps the same `_uv_cache` fixture; kmctl's same-named fixture
     overrides it for its own tests, and the full gate run passes. The isort
     setting keeps `from conftest import` sorted as before.
  2. ADR 0066 and supersede of 0049: as the plan's O2 asks.
  3. Extra files: each one either asserted the old log behaviour
     (test_adr_audit_fixes' "every record is logged", test_schema and
     test_briefing listing `.okf/log.md` among init's files, test_review_due
     passing the removed `now`) or described it (the `log` kind text, the
     who-decides page). All in scope.
  4. Hash pin: updated and test_apm_package passes here. The merge with
     `kmctl-okf-indexes` will need it recomputed; that is a merge task, not a
     defect in this tree.
- No checklist lines were printed for this round.

## Findings

- f1 (docs, non-blocking): ADR 0050, 0023, 0031, 0011 and 0027 still state
  log writes this change removes. Either append a short Correction to each
  pointing at ADR 0066, or list them in ADR 0066's Context and Consequences.
  ADR 0066's Consequences should also say plainly that until something else
  stores it, the `--by` person of an accept is printed but not kept in the
  repository (kmctl-cut-ceremony plans to add a `verified` entry for that).
- f2 (docs, non-blocking): who-decides-a-decision-record.md line 86 replaces
  "the log line names the person" with "Git history records the change",
  which reads as if the person is still recorded. Say the commit records the
  change and kmctl no longer stores who accepted it.

## Notes

A few reflowed paragraphs in docs/reference/commands.md (around lines 74,
110 and 131) now run past 80 columns; harmless, but worth rewrapping while
editing for f2.
