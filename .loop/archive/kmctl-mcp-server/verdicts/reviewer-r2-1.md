---
type: verdict
title: 'Verdict: kmctl-mcp-server reviewer round 2'
description: 'reviewer verdict for round 2 of kmctl-mcp-server: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-30T22:41:31+00:00'
slug: kmctl-mcp-server
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

All three findings sent back are fixed, and I found no regression. I probed
`part` myself on a stable record, on an already-deprecated record, and with a
whole-record supersede before and after it. Each case did what the decided
design says, and `kmctl check` agreed with the result. The gates and every
eval row with a command pass when I re-run them. One new non-blocking docs
finding (f4): a sentence in commands.md about the index marker still names
the old `Superseded by` line, which supersede no longer writes. r8 is still
pending the operator's interactive run. That is not a finding.

## Checked

- Gate stamp, re-run by me from the worktree: lint, format, tests,
  integration and eval rows r1 to r7 and r9 all pass;
  "stamp green: bad7a7e1a6b9f575cb8a1aea12828d4a568006a262950dca8699e6eabcc2812b",
  the fingerprint this round is bound to.
- Eval rows, re-run one by one:
  - r1: 25 and 6 passed. r2: 10 passed (it now includes the f3 test).
  - r3: 7 passed. r4: 5 passed. r5: 268 passed.
  - r6: 8 passed, and the sync check exited 0.
  - r7: 5 passed, and `kmctl check` printed "all checks passed".
  - r9: 24 passed, and `kmctl check` passed.
  - `uv run kmctl check` in the worktree: "all checks passed".
- f1, code: I read supersede.py in full. The deprecated-record refusal now
  applies only when `part is None`. With a part, `_deprecate` is skipped and
  the dated line reads "the <part> is superseded by". `_SUPERSEDED` in
  checks.py only matches `- DATE: superseded by` or `Superseded by`, so a
  part line adds no index marker. In `check_supersedes`, the `_PART` regex
  waives the deprecated check only for `- The <part> of [ADR N](...)`
  bullets. The link must still resolve.
- f1, my probe (a fresh repo built with `kmctl init` and `kmctl new
  decision`, calling the library):
  - Part on a stable record: it stays stable, gets the dated part line and
    no index marker, and check passes.
  - Part on a record already deprecated by another: it stays deprecated,
    keeps its original "(superseded by ADR 0005)" marker and gets the part
    line under its existing Corrections, and check passes.
  - Whole supersede of a record that already had a part line: it is
    deprecated and the marker names the new record.
  - Refusals leave the tree byte-identical: whole on deprecated, a blank
    part, the record superseding itself, an empty reason, a missing record.
  - Hand-broken cases: a part bullet to a missing file fails check with
    "does not exist", and a whole bullet to a stable record fails with
    "whose status is stable, not deprecated".
- f1, tests: test_supersede.py's new tests assert the status kept, the exact
  line, no "superseded by ADR" marker on the stable case, and the marker kept
  on the deprecated case. test_check.py covers a part bullet with a link that
  resolves and one that does not, and ties ADR 0050's part line to ADR 0072's
  bullet. These tests would fail if the behavior regressed.
- f1, the records: ADR 0050 stays deprecated. Its last heading is
  `## Corrections` with one dated part line to 0072. 0072's Supersedes
  bullet uses the part form. The index keeps "(superseded by ADR 0068)"
  for 0050.
- f1, the docs: mcp-tools.md, decision-records.md, the schema text in
  kinds.py, the MCP tool's `part` description and the supersede docstring
  all describe the new behavior.
- f2: `git diff main -- history.py` is empty, so the clashing `stdin=` is
  gone. test_history.py calls `show` on a real repo, for a version that
  exists and one that does not.
- f3: `_identity_form` sets `json_schema_extra={"pattern": "^human:...$"}`
  from verified.py's `_PERSON`. The tool checks `_PERSON.fullmatch` again
  before writing and says "the identity must look like human:<your id> ...
  nothing was written". The test asserts the schema pattern, that the
  message has no `--by`, and that the tree is unchanged.

## Findings

- f1: resolved. supersede.py:150-180, checks.py `_PART` and
  `check_supersedes`, ADR 0050 and 0072, and the docs. Probed as above.
- f2: resolved. history.py matches main, and test_history.py exercises
  `show`.
- f3: resolved. mcp_server.py:286-303 and 377-382, tested by
  `test_accept_elicit_form_asks_for_human_id_and_refuses_another`.
- f4 (open, docs, non-blocking): commands.md:211, in the paragraph on how
  `kmctl check --fix` writes the index, says supersede writes the
  `Superseded by [ADR N](...)` line. Since this change it writes the dated
  `- YYYY-MM-DD: superseded by` line. The marker code reads both, so the
  behavior is fine and only the sentence is false. The fix commit touched
  this file, and the sentence sits on the marker behavior f1 reworked. A
  plain rewording fixes it, and the sentence could add that a part line
  adds no marker.

## Notes

A wording nit, not a finding: mcp-tools.md says a part supersede leaves the
record "with no index marker, since the rest of it still holds". For a
record that is already deprecated, its earlier marker stays and the rest no
longer holds. "Adds no index marker", as the supersede docstring puts it,
would be exact.

r8: pending the operator's interactive dialog run, not judged.
