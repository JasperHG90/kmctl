---
type: verdict
title: 'Verdict: kmctl-thin-cli reviewer round 3'
description: 'reviewer verdict for round 3 of kmctl-thin-cli: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-01T00:35:20+00:00'
slug: kmctl-thin-cli
pass: reviewer
round: 3
body_schema: verdict/1
---

## Summary

Both findings sent back are fixed. f2: every `stale_after` refusal and the `stale_after_time` docstring now say `stale_after`, and `test_new_stale_after_refused` pins the new wording. f5: the known-range row now reads "2 of 2, plus one unlabelled (the release rule, `64137973`)", which agrees with the prose under the table. Gates and rows r1 to r6 are green. The src sweep the briefing asked for found no refusal that names a removed flag. It did find two docstrings of the same kind that still name removed CLI verbs, one of them two lines below a line the f2 fix rewrote (f6). That is a plain text fix and does not need another review, so the label is fix.

## Checked

- `loopctl gate stamp` from the worktree: lint, format, tests, integration and eval rows r1 to r6 pass. It printed "stamp green: a215678c0ef44025b7806eac34c6d67cdb88f42ecc5edc4da99edbda62d0d8bf", which matches this round's fingerprint.
- `uv run pytest -q packages/kmctl/tests/test_new_concept.py`: 33 passed.
- `uv run kmctl check`: "all checks passed", exit 0.
- f2: read the concepts.py diff. The three `stale_after_time` refusals (lines 149, 155, 161), its docstring, the `description`, `key`, `draft` and `sources` refusals, and the `_check_sources` refusal now name tool arguments, not flags. `test_new_stale_after_refused` asserts `f"stale_after {value!r}" in result.error` for eight bad values on two kinds, so the old `--stale-after` text would fail it. `test_stale_after_refused_odd_counts` asserts "stale_after" too.
- Src sweep: grepped `packages/kmctl/src` for quoted `--flag` text. The rest are git and apm arguments, the kept verbs' own options (`check --fix/--base/--no-drafts`, `briefing --format`, `accept --by`, `doctor`), and `doctor.py`'s `apm install --target` hint, all real. No refusal names a removed flag. A grep for removed verb names found f6.
- f5: read `decision-gaps/evals/results.md` lines 120 to 145. The row and the bullet under it agree: the licence and the collecting `tests` job are the two labelled gaps, the release rule is unlabelled, and SHA pinning is a weaker lead under the bar.
- No checklist lines were printed for this round.

## Findings

- f1 resolved in round 2; not sent back.
- f2 resolved: concepts.py lines 115, 149, 155 and 161 say `stale_after`, and `test_new_concept.py:326` pins it.
- f3 resolved in round 2; not sent back.
- f4 resolved in round 2; not sent back.
- f5 resolved: `results.md:131` reads "2 of 2, plus one unlabelled (the release rule, `64137973`)".
- f6 open (docs, non-blocking): `concepts.py:322-323` says sources are "found the way kmctl review due finds sources"; the f2 fix changed the same docstring's `stale_after` entry to "the review_due tool" and missed this one. `mcp_server.py:4-5` says each tool wraps "the library function its CLI verb calls" and returns "the JSON the verb's ``--json`` prints"; after this change only accept and check keep a CLI verb. Reword both to name the review_due tool and to drop the CLI-verb claim.

## Notes

The worktree holds the ticket's change as staged edits on top of `d34f0174`, so I read it with `git diff --cached`.
