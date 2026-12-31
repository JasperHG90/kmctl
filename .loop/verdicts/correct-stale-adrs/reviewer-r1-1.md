---
type: verdict
title: 'Verdict: correct-stale-adrs reviewer round 1'
description: 'reviewer verdict for round 1 of correct-stale-adrs: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-07T15:50:22+00:00'
slug: correct-stale-adrs
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change only adds lines: one dated 2026-12-07 correction to each of the eight records (it adds the heading to 0025, 0051 and 0069), takes three deleted files out of 0035's front matter `sources`, and widens two hook comments. I checked every correction against the code and each one holds. No existing body line of an accepted record changed. Pass.

## Checked

- gate_stamp correct-stale-adrs: green. lint, format, tests, integration and row r1 all exit 0.
- r2 (judgment), checked one correction at a time:
  - 0025: `packages/kmctl/tests/test_starter.py` exists and `tests/test_starter.py` does not. The old path at body line 64 is left as it was.
  - 0035: `git show --stat c0e3fc13` deletes both hermes workflows and `scripts/hermes_triage.py`, and none of the three is in the tree any more.
  - 0047: `.gitignore` lists `.loop/` (6b6644e4 keeps loop state local). `candidates._plan` reads plans only from `.loop/` in the working tree. `hide.py`'s `_loop_snapshot` reads the last commit that still tracked `.loop/plans`.
  - 0051: `__init__.py` has no `update` verb. `scaffold._write_gitattributes` adds the missing union lines to a `.gitattributes` the repo already has.
  - 0068 and 0072: the CLI has `accept` and no `decision` group. `accept.without_comments` exists, and `checks.py` defines the `decision-comment` check. In `action/agent.py`, `suggest` and `suggestion_body` split an accept into parts that the author commits as a batch when the diff deletes lines.
  - 0069 and 0070: there is no `review` verb. In `briefing.setup_line`, `DOCS_NOTE` is added when `docs_unstarted`, which is true when the bundle has grown past what init writes and no Diataxis folder holds a page.
- Hook comments: `check --fix` runs `fix_folder_indexes`, `fix_superseded` and `fix_okf_indexes`, so "docs/ and .okf/ indexes and marks superseded decision records" is right. Renumbering happens only with `--base`, which the hook does not pass.
- The diff has no `-` lines in any record body. The only removed lines are 0035's three `sources` entries.

## Findings

None.
